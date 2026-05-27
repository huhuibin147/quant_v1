"""db_manager 单元测试"""

import os
import tempfile

import pandas as pd
import pytest

from src.data_storage.db_manager import (
    get_connection,
    get_data_stats,
    get_latest_date,
    get_missing_dates,
    get_record_count,
    init_db,
    load_daily_bars,
    save_daily_bars,
    save_fetch_log,
)


@pytest.fixture
def db_path(tmp_path):
    """每个测试使用独立的临时数据库"""
    path = str(tmp_path / "test.db")
    init_db(path)
    yield path


def _make_df(code="000001", dates=None, close=10.0):
    """创建测试用DataFrame"""
    if dates is None:
        dates = ["2024-01-02", "2024-01-03", "2024-01-04"]
    return pd.DataFrame({
        "code": code,
        "date": dates,
        "open": close - 0.5,
        "high": close + 0.5,
        "low": close - 1.0,
        "close": close,
        "volume": 1000000,
        "amount": 10000000.0,
    })


class TestInitDB:
    def test_creates_tables(self, db_path):
        """初始化创建所有表"""
        conn = get_connection(db_path)
        cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cur.fetchall()}
        assert "daily_bars" in tables
        assert "stock_info" in tables
        assert "fetch_log" in tables

    def test_idempotent(self, db_path):
        """重复初始化不会报错"""
        init_db(db_path)
        init_db(db_path)


class TestSaveDailyBars:
    def test_save_basic(self, db_path):
        """基本保存功能"""
        df = _make_df()
        count = save_daily_bars(df)
        assert count == 3

    def test_save_empty(self, db_path):
        """空DataFrame返回0"""
        count = save_daily_bars(pd.DataFrame())
        assert count == 0

    def test_save_dedup(self, db_path):
        """重复数据去重"""
        df = _make_df()
        save_daily_bars(df)
        count = save_daily_bars(df)
        assert count == 3  # REPLACE模式，行数不变

    def test_missing_required_field(self, db_path):
        """缺少必要字段抛异常"""
        df = pd.DataFrame({"code": ["000001"], "date": ["2024-01-02"]})
        with pytest.raises(ValueError, match="缺少必要字段"):
            save_daily_bars(df)


class TestLoadDailyBars:
    def test_load_basic(self, db_path):
        """基本加载功能"""
        df = _make_df()
        save_daily_bars(df)
        loaded = load_daily_bars("000001")
        assert len(loaded) == 3
        assert loaded["date"].is_monotonic_increasing

    def test_load_with_date_range(self, db_path):
        """按日期范围加载"""
        df = _make_df(dates=["2024-01-02", "2024-01-03", "2024-01-04"])
        save_daily_bars(df)
        loaded = load_daily_bars("000001", start_date="2024-01-03")
        assert len(loaded) == 2

    def test_load_nonexistent(self, db_path):
        """不存在的代码返回空"""
        loaded = load_daily_bars("999999")
        assert loaded.empty


class TestGetLatestDate:
    def test_with_data(self, db_path):
        """有数据时返回最新日期"""
        df = _make_df(dates=["2024-01-02", "2024-01-03", "2024-01-04"])
        save_daily_bars(df)
        assert get_latest_date("000001") == "2024-01-04"

    def test_no_data(self, db_path):
        """无数据返回None"""
        assert get_latest_date("999999") is None


class TestGetRecordCount:
    def test_with_data(self, db_path):
        df = _make_df()
        save_daily_bars(df)
        assert get_record_count("000001") == 3

    def test_no_data(self, db_path):
        assert get_record_count("999999") == 0


class TestGetDataStats:
    def test_multiple_stocks(self, db_path):
        """多只股票统计"""
        save_daily_bars(_make_df(code="000001"))
        save_daily_bars(_make_df(code="600519"))
        stats = get_data_stats()
        assert len(stats) == 2

    def test_empty(self, db_path):
        """空数据库"""
        stats = get_data_stats()
        assert stats.empty


class TestSaveFetchLog:
    def test_save_log(self, db_path):
        """保存采集日志"""
        save_fetch_log("000001", "akshare", "2024-01-01", "2024-01-31", 20, "success")
        conn = get_connection(db_path)
        cur = conn.execute("SELECT COUNT(*) FROM fetch_log")
        assert cur.fetchone()[0] == 1
