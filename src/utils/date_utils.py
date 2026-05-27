"""日期与交易日工具函数"""

from datetime import datetime, timedelta

import pandas as pd
import pandas_market_calendars as mcal


def get_trading_days(start_date: str, end_date: str) -> list[str]:
    """获取指定区间的A股交易日列表

    Args:
        start_date: 起始日期 "YYYY-MM-DD"
        end_date: 结束日期 "YYYY-MM-DD"

    Returns:
        list: 交易日列表，格式 ["YYYY-MM-DD", ...]
    """
    cal = mcal.get_calendar("XSHG")
    schedule = cal.schedule(start_date=start_date, end_date=end_date)
    return [d.strftime("%Y-%m-%d") for d in schedule.index]


def is_trading_day(date: str) -> bool:
    """判断是否为A股交易日

    Args:
        date: 日期字符串 "YYYY-MM-DD"

    Returns:
        bool: True=交易日
    """
    cal = mcal.get_calendar("XSHG")
    schedule = cal.schedule(start_date=date, end_date=date)
    return len(schedule) > 0


def get_latest_trading_day(date: str = None) -> str:
    """获取最近的交易日(含当天，若非交易日则往前找)

    Args:
        date: 日期字符串，默认今天

    Returns:
        str: 最近的交易日 "YYYY-MM-DD"
    """
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    dt = datetime.strptime(date, "%Y-%m-%d")
    for i in range(10):
        check = (dt - timedelta(days=i)).strftime("%Y-%m-%d")
        if is_trading_day(check):
            return check
    return date


def code_to_baostock(code: str) -> str:
    """股票代码转baostock格式

    转换规则:
    - 60/68开头 -> "sh.600519"
    - 00/30/001/002/003开头 -> "sz.000001"
    - 4/8开头 -> "bj.430047"

    Args:
        code: 6位纯数字股票代码

    Returns:
        str: baostock格式代码
    """
    code = code.strip()
    if code.startswith(("60", "68")):
        return f"sh.{code}"
    elif code.startswith(("00", "30", "001", "002", "003")):
        return f"sz.{code}"
    elif code.startswith(("4", "8")):
        return f"bj.{code}"
    else:
        return f"sz.{code}"


def code_to_akshare(code: str) -> str:
    """股票代码转akshare格式

    akshare支持纯数字，直接返回。

    Args:
        code: 6位纯数字股票代码

    Returns:
        str: 原样返回
    """
    return code.strip()


def date_to_int(date: str) -> int:
    """日期字符串转整数，用于比较

    Args:
        date: "YYYY-MM-DD"

    Returns:
        int: 如 20240101
    """
    return int(date.replace("-", ""))


def int_to_date(date_int: int) -> str:
    """整数转日期字符串

    Args:
        date_int: 如 20240101

    Returns:
        str: "YYYY-MM-DD"
    """
    s = str(date_int)
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
