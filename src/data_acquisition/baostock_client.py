"""baostock数据源客户端"""

import baostock as bs
import pandas as pd

from src.utils.date_utils import code_to_baostock
from src.utils.logger import get_logger

logger = get_logger(__name__)

_logged_in = False


def login() -> None:
    """登录baostock会话"""
    global _logged_in
    if _logged_in:
        return
    result = bs.login()
    if result.error_code != "0":
        raise ConnectionError(f"baostock登录失败: {result.error_msg}")
    _logged_in = True
    logger.info("baostock登录成功")


def logout() -> None:
    """登出baostock会话"""
    global _logged_in
    if not _logged_in:
        return
    bs.logout()
    _logged_in = False
    logger.info("baostock已登出")


def fetch_daily_bars(code: str, start_date: str, end_date: str, adjust: str = "2") -> pd.DataFrame:
    """从baostock获取日K线数据

    Args:
        code: 股票代码，6位纯数字
        start_date: 开始日期 "YYYY-MM-DD"
        end_date: 结束日期 "YYYY-MM-DD"
        adjust: 复权类型 "1"(后复权) | "2"(前复权) | "3"(不复权)

    Returns:
        DataFrame: columns=[code, date, open, high, low, close, volume, amount]

    Raises:
        ConnectionError: baostock请求失败
    """
    login()

    bs_code = code_to_baostock(code)
    fields = "date,open,high,low,close,volume,amount"

    rs = bs.query_history_k_data_plus(
        bs_code,
        fields,
        start_date=start_date,
        end_date=end_date,
        frequency="d",
        adjustflag=adjust,
    )

    if rs.error_code != "0":
        logger.error(f"baostock获取{code}失败: {rs.error_msg}")
        raise ConnectionError(f"baostock请求失败: {rs.error_msg}")

    rows = []
    while rs.next():
        rows.append(rs.get_row_data())

    if not rows:
        logger.warning(f"baostock获取{code}返回空数据")
        return pd.DataFrame()

    df = pd.DataFrame(rows, columns=rs.fields)
    df = _standardize(df, code)
    logger.info(f"baostock获取{code}: {len(df)}条数据")
    return df


def _standardize(df: pd.DataFrame, code: str) -> pd.DataFrame:
    """将baostock返回的DataFrame标准化

    Args:
        df: baostock原始DataFrame
        code: 股票代码

    Returns:
        DataFrame: 标准格式
    """
    df["code"] = code

    for col in ["open", "high", "low", "close", "amount"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "volume" in df.columns:
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce").astype("Int64")

    standard_cols = ["code", "date", "open", "high", "low", "close", "volume", "amount"]
    cols = [c for c in standard_cols if c in df.columns]
    df = df[cols]

    return df.reset_index(drop=True)
