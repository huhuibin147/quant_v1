"""股票列表管理"""

import akshare as ak
import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)


def fetch_stock_list() -> pd.DataFrame:
    """获取全部A股股票列表

    Returns:
        DataFrame: columns=[code, name, market, list_date]
    """
    try:
        df = ak.stock_info_a_code_name()
    except Exception as e:
        logger.error(f"获取股票列表失败: {e}")
        raise ConnectionError(f"获取股票列表失败: {e}") from e

    df = df.rename(columns={"code": "code", "name": "name"})
    df["code"] = df["code"].astype(str).str.strip()

    def _detect_market(code: str) -> str:
        if code.startswith(("60", "68")):
            return "sh"
        elif code.startswith(("00", "30", "001", "002", "003")):
            return "sz"
        elif code.startswith(("4", "8")):
            return "bj"
        return "unknown"

    df["market"] = df["code"].apply(_detect_market)
    df["list_date"] = ""

    df = df[["code", "name", "market", "list_date"]]
    logger.info(f"获取股票列表: {len(df)}只")
    return df


def get_active_stocks(date: str = None) -> list[str]:
    """获取活跃股票代码列表(排除ST、退市)

    Args:
        date: 日期，默认今天(暂未使用，预留接口)

    Returns:
        list: 股票代码列表
    """
    try:
        df = ak.stock_zh_a_spot_em()
    except Exception as e:
        logger.error(f"获取活跃股票失败: {e}")
        raise ConnectionError(f"获取活跃股票失败: {e}") from e

    df = df.rename(columns={"代码": "code", "名称": "name"})
    df["code"] = df["code"].astype(str).str.strip()

    # 排除ST和退市
    mask = ~df["name"].str.contains("ST|退市|退", na=False)
    codes = df.loc[mask, "code"].tolist()

    logger.info(f"获取活跃股票: {len(codes)}只(已排除ST/退市)")
    return codes
