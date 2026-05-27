"""date_utils 单元测试"""

import pytest

from src.utils.date_utils import (
    code_to_baostock,
    date_to_int,
    get_latest_trading_day,
    get_trading_days,
    int_to_date,
    is_trading_day,
)


class TestGetTradingDays:
    def test_normal_range(self):
        """正常日期范围返回交易日列表"""
        days = get_trading_days("2024-01-01", "2024-01-10")
        assert len(days) > 0
        assert all(d.startswith("2024-") for d in days)

    def test_single_day_trading(self):
        """单个交易日"""
        days = get_trading_days("2024-01-02", "2024-01-02")
        assert len(days) == 1

    def test_single_day_holiday(self):
        """单个非交易日"""
        days = get_trading_days("2024-01-01", "2024-01-01")
        assert len(days) == 0

    def test_weekend(self):
        """周末无交易日"""
        days = get_trading_days("2024-01-06", "2024-01-07")
        assert len(days) == 0


class TestIsTradingDay:
    def test_weekday_trading(self):
        """普通交易日"""
        assert is_trading_day("2024-01-02") is True

    def test_weekend(self):
        """周末非交易日"""
        assert is_trading_day("2024-01-06") is False

    def test_holiday(self):
        """节假日非交易日"""
        assert is_trading_day("2024-01-01") is False


class TestGetLatestTradingDay:
    def test_trading_day(self):
        """交易日返回自身"""
        result = get_latest_trading_day("2024-01-02")
        assert result == "2024-01-02"

    def test_weekend(self):
        """周末往前找"""
        result = get_latest_trading_day("2024-01-06")
        assert result == "2024-01-05"

    def test_holiday(self):
        """节假日往前找"""
        result = get_latest_trading_day("2024-01-01")
        assert result <= "2024-01-01"


class TestCodeConversion:
    def test_sh_stock(self):
        """沪市股票"""
        assert code_to_baostock("600519") == "sh.600519"
        assert code_to_baostock("688256") == "sh.688256"

    def test_sz_stock(self):
        """深市股票"""
        assert code_to_baostock("000001") == "sz.000001"
        assert code_to_baostock("300750") == "sz.300750"

    def test_bj_stock(self):
        """北交所股票"""
        assert code_to_baostock("430047") == "bj.430047"
        assert code_to_baostock("830799") == "bj.830799"


class TestDateConversion:
    def test_date_to_int(self):
        assert date_to_int("2024-01-01") == 20240101

    def test_int_to_date(self):
        assert int_to_date(20240101) == "2024-01-01"

    def test_roundtrip(self):
        assert int_to_date(date_to_int("2024-12-31")) == "2024-12-31"
