"""K线采集编排层 - 多源采集、校验、补全"""

import time

import pandas as pd
from tqdm import tqdm

from src.data_acquisition import akshare_client, baostock_client
from src.data_cleaning.price_cleaner import cross_validate, validate_kline
from src.data_storage.db_manager import (
    get_latest_date,
    get_missing_dates,
    save_daily_bars,
    save_fetch_log,
)
from src.utils.config import get
from src.utils.logger import get_logger

logger = get_logger(__name__)


def fetch_and_save(code: str, start_date: str, end_date: str, sources: list[str] = None) -> dict:
    """采集单只股票K线数据并保存到数据库

    流程:
    1. 从主数据源(akshare)采集
    2. 检查数据完整性(是否有缺失交易日)
    3. 如有缺失，从备用数据源(baostock)补采
    4. 保存到数据库
    5. 记录采集日志

    Args:
        code: 股票代码
        start_date: 期望起始日期
        end_date: 期望结束日期
        sources: 数据源列表，默认 ["akshare", "baostock"]

    Returns:
        dict: {
            "code": str,
            "total_rows": int,
            "new_rows": int,
            "missing_dates": list,
            "sources_used": list,
            "status": str,  # "success" | "partial" | "failed"
        }
    """
    if sources is None:
        sources = ["akshare", "baostock"]

    result = {
        "code": code,
        "total_rows": 0,
        "new_rows": 0,
        "missing_dates": [],
        "sources_used": [],
        "status": "failed",
    }

    # 增量: 查询DB最新日期
    latest = get_latest_date(code)
    actual_start = start_date
    if latest and latest >= start_date:
        # 从最新日期的下一天开始
        from datetime import datetime, timedelta
        next_day = (datetime.strptime(latest, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
        if next_day > end_date:
            logger.info(f"{code}: 数据已是最新({latest})，无需采集")
            result["status"] = "success"
            return result
        actual_start = next_day

    # 从主数据源采集
    main_source = sources[0]
    df_main = _fetch_from_source(main_source, code, actual_start, end_date)
    result["sources_used"].append(main_source)

    if df_main.empty:
        logger.warning(f"{code}: {main_source}返回空数据")
        save_fetch_log(code, main_source, actual_start, end_date, 0, "failed", "空数据")
        result["status"] = "failed"
        return result

    # 校验数据
    validation = validate_kline(df_main)
    if not validation["valid"]:
        logger.warning(f"{code}: 数据校验有问题 - {validation['issues']}")

    # 检查完整性
    missing = []
    if len(df_main) > 0:
        df_start = df_main["date"].min()
        df_end = df_main["date"].max()
        missing = get_missing_dates(code, df_start, df_end)

    # 用备用数据源补全缺失
    if missing and len(sources) > 1:
        logger.info(f"{code}: 缺失{len(missing)}天，尝试从{sources[1]}补采")
        result["sources_used"].append(sources[1])
        df_backup = _fetch_from_source(sources[1], code, actual_start, end_date)

        if not df_backup.empty:
            # 只取缺失日期的数据
            df_backup_missing = df_backup[df_backup["date"].isin(missing)]
            if not df_backup_missing.empty:
                df_main = pd.concat([df_main, df_backup_missing], ignore_index=True)
                df_main = df_main.drop_duplicates(subset=["date"], keep="first")
                df_main = df_main.sort_values("date").reset_index(drop=True)
                logger.info(f"{code}: 补采成功{len(df_backup_missing)}条")

    # 最终完整性检查
    if len(df_main) > 0:
        final_missing = get_missing_dates(code, df_main["date"].min(), df_main["date"].max())
        result["missing_dates"] = final_missing

    # 保存到数据库
    df_main["source"] = ",".join(result["sources_used"])
    new_rows = save_daily_bars(df_main)
    result["total_rows"] = len(df_main)
    result["new_rows"] = new_rows

    # 记录日志
    status = "success" if not result["missing_dates"] else "partial"
    result["status"] = status
    save_fetch_log(code, ",".join(result["sources_used"]), actual_start, end_date, new_rows, status)

    logger.info(f"{code}: 采集完成 - {status}, {new_rows}行, 缺失{len(result['missing_dates'])}天")
    return result


def batch_fetch(codes: list[str], start_date: str, end_date: str,
                batch_size: int = 50, interval: float = 1.0) -> pd.DataFrame:
    """批量采集多只股票K线数据

    Args:
        codes: 股票代码列表
        start_date: 起始日期
        end_date: 结束日期
        batch_size: 每批数量(控制内存)
        interval: 每只股票间隔秒数

    Returns:
        DataFrame: 汇总结果
    """
    results = []
    for i, code in enumerate(tqdm(codes, desc="采集进度")):
        try:
            result = fetch_and_save(code, start_date, end_date)
            results.append(result)
        except Exception as e:
            logger.error(f"{code}采集失败: {e}")
            results.append({"code": code, "status": "failed", "total_rows": 0,
                            "new_rows": 0, "missing_dates": [], "sources_used": []})

        if i < len(codes) - 1:
            time.sleep(interval)

    df = pd.DataFrame(results)
    success = (df["status"] == "success").sum()
    partial = (df["status"] == "partial").sum()
    failed = (df["status"] == "failed").sum()
    logger.info(f"批量采集完成: 成功{success}, 部分成功{partial}, 失败{failed}")
    return df


def fetch_all_latest(date: str = None) -> pd.DataFrame:
    """采集全市场最新K线数据

    Args:
        date: 目标日期，默认今天

    Returns:
        DataFrame: 汇总统计
    """
    from src.data_acquisition.stock_list import get_active_stocks
    from src.utils.date_utils import get_latest_trading_day

    if date is None:
        from datetime import datetime
        date = datetime.now().strftime("%Y-%m-%d")

    target_date = get_latest_trading_day(date)
    logger.info(f"全市场采集目标日期: {target_date}")

    codes = get_active_stocks()
    logger.info(f"活跃股票数量: {len(codes)}")

    return batch_fetch(codes, target_date, target_date, interval=get("crawler.request_interval", 1.0))


def check_completeness(code: str, start_date: str, end_date: str) -> dict:
    """检查指定股票数据完整性

    Returns:
        dict: {
            "code": str,
            "expected_days": int,
            "actual_days": int,
            "missing_dates": list,
            "completeness": float,
        }
    """
    from src.data_storage.db_manager import load_daily_bars
    from src.utils.date_utils import get_trading_days

    expected = get_trading_days(start_date, end_date)
    df = load_daily_bars(code, start_date, end_date)
    actual_dates = set(df["date"].tolist()) if not df.empty else set()
    missing = sorted(set(expected) - actual_dates)

    completeness = len(actual_dates) / len(expected) if expected else 1.0

    return {
        "code": code,
        "expected_days": len(expected),
        "actual_days": len(actual_dates),
        "missing_dates": missing,
        "completeness": round(completeness, 4),
    }


def repair_missing(code: str, start_date: str, end_date: str) -> dict:
    """修复缺失数据

    Returns:
        dict: {
            "code": str,
            "before_missing": int,
            "after_missing": int,
            "repaired": int,
            "still_missing": list,
        }
    """
    before = check_completeness(code, start_date, end_date)
    before_missing = len(before["missing_dates"])

    if before_missing == 0:
        return {
            "code": code,
            "before_missing": 0,
            "after_missing": 0,
            "repaired": 0,
            "still_missing": [],
        }

    # 用baostock补采(通常更稳定)
    repaired = 0
    for missing_date in before["missing_dates"]:
        try:
            df = baostock_client.fetch_daily_bars(code, missing_date, missing_date)
            if not df.empty:
                df["source"] = "baostock"
                save_daily_bars(df)
                repaired += 1
        except Exception as e:
            logger.warning(f"补采{code} {missing_date}失败: {e}")

    after = check_completeness(code, start_date, end_date)

    return {
        "code": code,
        "before_missing": before_missing,
        "after_missing": len(after["missing_dates"]),
        "repaired": repaired,
        "still_missing": after["missing_dates"],
    }


def _fetch_from_source(source: str, code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """从指定数据源采集数据

    Args:
        source: 数据源名称 "akshare" | "baostock"
        code: 股票代码
        start_date: 起始日期
        end_date: 结束日期

    Returns:
        DataFrame: 标准K线格式
    """
    try:
        if source == "akshare":
            return akshare_client.fetch_daily_bars(code, start_date, end_date)
        elif source == "baostock":
            return baostock_client.fetch_daily_bars(code, start_date, end_date)
        else:
            logger.error(f"未知数据源: {source}")
            return pd.DataFrame()
    except Exception as e:
        logger.error(f"{source}获取{code}失败: {e}")
        return pd.DataFrame()
