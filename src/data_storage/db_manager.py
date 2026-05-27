"""SQLite数据库管理"""

import sqlite3
from pathlib import Path

import pandas as pd

from src.data_storage.schema import ALL_INDEXES, ALL_TABLES
from src.utils.config import get

_db_path = None
_conn = None


def _get_db_path() -> str:
    global _db_path
    if _db_path is None:
        _db_path = get("database.path", "data/quant.db")
    return _db_path


def get_connection(db_path: str = None) -> sqlite3.Connection:
    """获取数据库连接(单例)

    Args:
        db_path: 数据库路径，默认从配置读取

    Returns:
        sqlite3.Connection
    """
    global _conn, _db_path
    path = db_path or _get_db_path()
    if _conn is not None and _db_path == path:
        return _conn
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    _conn = sqlite3.connect(path)
    _conn.execute("PRAGMA journal_mode=WAL")
    _conn.execute("PRAGMA synchronous=NORMAL")
    _db_path = path
    return _conn


def close_connection() -> None:
    """关闭数据库连接"""
    global _conn
    if _conn is not None:
        _conn.close()
        _conn = None


def init_db(db_path: str = None) -> None:
    """初始化数据库，创建所有表和索引

    Args:
        db_path: 数据库路径，默认从配置读取
    """
    conn = get_connection(db_path)
    for ddl in ALL_TABLES:
        conn.execute(ddl)
    for idx in ALL_INDEXES:
        conn.execute(idx)
    conn.commit()


def save_daily_bars(df: pd.DataFrame) -> int:
    """保存日K线数据到数据库，按(code, date)去重

    Args:
        df: 标准K线DataFrame，必须包含 [code, date, open, high, low, close]

    Returns:
        int: 实际写入的行数
    """
    if df.empty:
        return 0
    required = {"code", "date", "open", "high", "low", "close"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"缺少必要字段: {missing}")

    conn = get_connection()
    cols = ["code", "date", "open", "high", "low", "close", "volume", "amount", "turnover", "source"]
    insert_cols = [c for c in cols if c in df.columns]
    placeholders = ", ".join(["?"] * len(insert_cols))
    col_str = ", ".join(insert_cols)
    sql = f"INSERT OR REPLACE INTO daily_bars ({col_str}) VALUES ({placeholders})"

    rows = df[insert_cols].values.tolist()
    conn.executemany(sql, rows)
    conn.commit()
    return len(rows)


def load_daily_bars(code: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """从数据库加载日K线数据

    Args:
        code: 股票代码
        start_date: 起始日期，默认最早
        end_date: 结束日期，默认最新

    Returns:
        DataFrame: 标准K线格式，按日期升序
    """
    conn = get_connection()
    sql = "SELECT * FROM daily_bars WHERE code = ?"
    params: list = [code]
    if start_date:
        sql += " AND date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND date <= ?"
        params.append(end_date)
    sql += " ORDER BY date ASC"
    return pd.read_sql_query(sql, conn, params=params)


def get_latest_date(code: str) -> str | None:
    """获取某只股票在数据库中的最新日期

    Args:
        code: 股票代码

    Returns:
        str: 最新日期 "YYYY-MM-DD"，无数据返回None
    """
    conn = get_connection()
    cur = conn.execute(
        "SELECT MAX(date) FROM daily_bars WHERE code = ?",
        (code,),
    )
    row = cur.fetchone()
    return row[0] if row and row[0] else None


def get_earliest_date(code: str) -> str | None:
    """获取某只股票在数据库中的最早日期

    Args:
        code: 股票代码

    Returns:
        str: 最早日期 "YYYY-MM-DD"，无数据返回None
    """
    conn = get_connection()
    cur = conn.execute(
        "SELECT MIN(date) FROM daily_bars WHERE code = ?",
        (code,),
    )
    row = cur.fetchone()
    return row[0] if row and row[0] else None


def get_missing_dates(code: str, start_date: str, end_date: str) -> list[str]:
    """获取指定区间内缺失的交易日列表

    Args:
        code: 股票代码
        start_date: 起始日期
        end_date: 结束日期

    Returns:
        list: 缺失的交易日列表
    """
    from src.utils.date_utils import get_trading_days

    expected = set(get_trading_days(start_date, end_date))
    conn = get_connection()
    cur = conn.execute(
        "SELECT date FROM daily_bars WHERE code = ? AND date >= ? AND date <= ?",
        (code, start_date, end_date),
    )
    actual = {row[0] for row in cur.fetchall()}
    return sorted(expected - actual)


def get_record_count(code: str) -> int:
    """获取某只股票的记录数

    Args:
        code: 股票代码

    Returns:
        int: 记录数
    """
    conn = get_connection()
    cur = conn.execute("SELECT COUNT(*) FROM daily_bars WHERE code = ?", (code,))
    return cur.fetchone()[0]


def get_data_stats() -> pd.DataFrame:
    """获取数据库中所有股票的数据统计

    Returns:
        DataFrame: columns=[code, record_count, min_date, max_date]
    """
    conn = get_connection()
    sql = """
        SELECT code, COUNT(*) as record_count,
               MIN(date) as min_date, MAX(date) as max_date
        FROM daily_bars
        GROUP BY code
        ORDER BY code
    """
    return pd.read_sql_query(sql, conn)


def save_fetch_log(code: str, source: str, start_date: str, end_date: str,
                   row_count: int, status: str, error_msg: str = None) -> None:
    """记录采集日志

    Args:
        code: 股票代码，全市场采集时传 "_ALL_"
        source: 数据源
        start_date: 采集起始日期
        end_date: 采集结束日期
        row_count: 采集行数
        status: "success" | "partial" | "failed"
        error_msg: 错误信息
    """
    conn = get_connection()
    conn.execute(
        "INSERT INTO fetch_log (code, source, start_date, end_date, row_count, status, error_msg) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (code, source, start_date, end_date, row_count, status, error_msg),
    )
    conn.commit()
