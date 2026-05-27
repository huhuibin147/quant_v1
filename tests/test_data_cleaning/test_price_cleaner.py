"""price_cleaner 单元测试"""

import pandas as pd
import pytest

from src.data_cleaning.price_cleaner import cross_validate, validate_kline


def _make_df(dates=None, close=10.0):
    """创建正常K线数据"""
    if dates is None:
        dates = ["2024-01-02", "2024-01-03", "2024-01-04"]
    return pd.DataFrame({
        "code": "000001",
        "date": dates,
        "open": [close - 0.2] * len(dates),
        "high": [close + 0.5] * len(dates),
        "low": [close - 0.5] * len(dates),
        "close": [close] * len(dates),
        "volume": [1000000] * len(dates),
        "amount": [10000000.0] * len(dates),
    })


class TestValidateKline:
    def test_valid_data(self):
        """正常数据校验通过"""
        df = _make_df()
        result = validate_kline(df)
        assert result["valid"] is True
        assert result["total_rows"] == 3
        assert result["invalid_rows"] == 0

    def test_empty_df(self):
        """空DataFrame校验通过"""
        result = validate_kline(pd.DataFrame())
        assert result["valid"] is True

    def test_null_close(self):
        """close有空值"""
        df = _make_df()
        df.loc[0, "close"] = None
        result = validate_kline(df)
        assert result["valid"] is False
        assert any("空值" in i for i in result["issues"])

    def test_zero_price(self):
        """价格为0"""
        df = _make_df()
        df.loc[0, "open"] = 0
        result = validate_kline(df)
        assert result["valid"] is False

    def test_negative_price(self):
        """价格为负"""
        df = _make_df()
        df.loc[0, "close"] = -1.0
        result = validate_kline(df)
        assert result["valid"] is False

    def test_high_lower_than_close(self):
        """最高价低于收盘价"""
        df = _make_df(close=10.0)
        df.loc[0, "high"] = 9.0
        result = validate_kline(df)
        assert result["valid"] is False
        assert any("最高价" in i for i in result["issues"])

    def test_low_higher_than_close(self):
        """最低价高于收盘价"""
        df = _make_df(close=10.0)
        df.loc[0, "low"] = 11.0
        result = validate_kline(df)
        assert result["valid"] is False
        assert any("最低价" in i for i in result["issues"])

    def test_negative_volume(self):
        """成交量为负"""
        df = _make_df()
        df.loc[0, "volume"] = -100
        result = validate_kline(df)
        assert result["valid"] is False


class TestCrossValidate:
    def test_identical_data(self):
        """两个相同数据源匹配率100%"""
        df = _make_df()
        result = cross_validate(df, df)
        assert result["match_rate"] == 1.0
        assert result["price_diff_count"] == 0

    def test_small_diff_within_tolerance(self):
        """差异在容忍范围内"""
        df_a = _make_df(close=10.0)
        df_b = _make_df(close=10.005)  # 0.05%差异
        result = cross_validate(df_a, df_b, tolerance=0.01)
        assert result["match_rate"] == 1.0

    def test_large_diff(self):
        """差异超过容忍度"""
        df_a = _make_df(close=10.0)
        df_b = _make_df(close=10.5)  # 5%差异
        result = cross_validate(df_a, df_b, tolerance=0.01)
        assert result["match_rate"] == 0.0
        assert result["price_diff_count"] == 3

    def test_missing_dates(self):
        """不同日期范围"""
        df_a = _make_df(dates=["2024-01-02", "2024-01-03", "2024-01-04"])
        df_b = _make_df(dates=["2024-01-03", "2024-01-04", "2024-01-05"])
        result = cross_validate(df_a, df_b)
        assert "2024-01-02" in result["only_in_a"]
        assert "2024-01-05" in result["only_in_b"]

    def test_empty_data(self):
        """空数据"""
        result = cross_validate(pd.DataFrame(), pd.DataFrame())
        assert result["match_rate"] == 0.0
