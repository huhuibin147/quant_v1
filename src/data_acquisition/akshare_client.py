"""akshare数据源客户端"""

import time

import akshare as ak
import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)

# 字段映射: akshare列名 -> 标准列名
_FIELD_MAP = {
    "日期": "date",
    "开盘": "open",
    "收盘": "close",
    "最高": "high",
    "最低": "low",
    "成交量": "volume",
    "成交额": "amount",
    "换手率": "turnover",
}


def fetch_daily_bars(code: str, start_date: str, end_date: str, adjust: str = "qfq") -> pd.DataFrame:
    """从akshare获取日K线数据

    Args:
        code: 股票代码，6位纯数字，如 "000001"
        start_date: 开始日期 "YYYY-MM-DD"
        end_date: 结束日期 "YYYY-MM-DD"
        adjust: 复权类型 "qfq"(前复权) | "hfq"(后复权) | ""(不复权)

    Returns:
        DataFrame: columns=[code, date, open, high, low, close, volume, amount]

    Raises:
        ValueError: 代码格式错误
        ConnectionError: 网络请求失败
    """
    code = code.strip()
    if not code.isdigit() or len(code) != 6:
        raise ValueError(f"无效的股票代码: {code}，需要6位纯数字")

    symbol = _to_akshare_symbol(code)
    adjust_map = {"qfq": "qfq", "hfq": "hfq", "": ""}
    ak_adjust = adjust_map.get(adjust, "qfq")

    try:
        df = ak.stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date=start_date.replace("-", ""),
            end_date=end_date.replace("-", ""),
            adjust=ak_adjust,
        )
    except Exception as e:
        logger.error(f"akshare获取{code}失败: {e}")
        raise ConnectionError(f"akshare请求失败: {e}") from e

    if df is None or df.empty:
        logger.warning(f"akshare获取{code}返回空数据")
        return pd.DataFrame()

    df = _standardize(df, code)
    logger.info(f"akshare获取{code}: {len(df)}条数据")
    return df


def _to_akshare_symbol(code: str) -> str:
    """转换为akshare的symbol格式(纯数字)"""
    return code


def _standardize(df: pd.DataFrame, code: str) -> pd.DataFrame:
    """将akshare返回的DataFrame标准化

    Args:
        df: akshare原始DataFrame
        code: 股票代码

    Returns:
        DataFrame: 标准格式
    """
    df = df.rename(columns=_FIELD_MAP)
    df["code"] = code
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")

    standard_cols = ["code", "date", "open", "high", "low", "close", "volume", "amount"]
    extra_cols = ["turnover"]
    cols = [c for c in standard_cols + extra_cols if c in df.columns]
    df = df[cols]

    for col in ["open", "high", "low", "close", "amount"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "volume" in df.columns:
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce").astype("Int64")
    if "turnover" in df.columns:
        df["turnover"] = pd.to_numeric(df["turnover"], errors="coerce")

    return df.reset_index(drop=True)
