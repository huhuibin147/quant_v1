"""K线数据校验"""

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)


def validate_kline(df: pd.DataFrame) -> dict:
    """K线数据基础校验

    检查项:
    - open/high/low/close 非空、正数
    - high >= max(open, close)
    - low <= min(open, close)
    - volume >= 0
    - amount >= 0

    Args:
        df: 标准K线DataFrame

    Returns:
        dict: {
            "valid": bool,
            "total_rows": int,
            "invalid_rows": int,
            "issues": list[str],
        }
    """
    if df.empty:
        return {"valid": True, "total_rows": 0, "invalid_rows": 0, "issues": []}

    issues = []
    total = len(df)

    # 非空检查
    for col in ["open", "high", "low", "close"]:
        if col in df.columns:
            null_count = df[col].isna().sum()
            if null_count > 0:
                issues.append(f"{col}有{null_count}个空值")

    # 正数检查
    for col in ["open", "high", "low", "close"]:
        if col in df.columns:
            invalid = (df[col] <= 0).sum()
            if invalid > 0:
                issues.append(f"{col}有{invalid}个非正数")

    # high/low逻辑检查
    if all(c in df.columns for c in ["open", "high", "low", "close"]):
        high_invalid = (df["high"] < df[["open", "close"]].max(axis=1)).sum()
        if high_invalid > 0:
            issues.append(f"最高价低于开/收盘价: {high_invalid}行")

        low_invalid = (df["low"] > df[["open", "close"]].min(axis=1)).sum()
        if low_invalid > 0:
            issues.append(f"最低价高于开/收盘价: {low_invalid}行")

    # volume检查
    if "volume" in df.columns:
        vol_invalid = (df["volume"] < 0).sum()
        if vol_invalid > 0:
            issues.append(f"成交量为负数: {vol_invalid}行")

    # amount检查
    if "amount" in df.columns:
        amt_invalid = (df["amount"] < 0).sum()
        if amt_invalid > 0:
            issues.append(f"成交额为负数: {amt_invalid}行")

    invalid_rows = total if issues else 0
    return {
        "valid": len(issues) == 0,
        "total_rows": total,
        "invalid_rows": invalid_rows,
        "issues": issues,
    }


def cross_validate(source_a: pd.DataFrame, source_b: pd.DataFrame, tolerance: float = 0.01) -> dict:
    """多源数据交叉校验

    Args:
        source_a: 数据源A的DataFrame
        source_b: 数据源B的DataFrame
        tolerance: 价格差异容忍度，默认1%

    Returns:
        dict: {
            "match_rate": float,
            "price_diff_count": int,
            "volume_diff_count": int,
            "only_in_a": list[str],
            "only_in_b": list[str],
            "diff_details": DataFrame,
        }
    """
    if source_a.empty or source_b.empty:
        return {
            "match_rate": 0.0,
            "price_diff_count": 0,
            "volume_diff_count": 0,
            "only_in_a": [],
            "only_in_b": [],
            "diff_details": pd.DataFrame(),
        }

    a = source_a[["date", "close", "volume"]].rename(columns={"close": "close_a", "volume": "volume_a"})
    b = source_b[["date", "close", "volume"]].rename(columns={"close": "close_b", "volume": "volume_b"})

    merged = pd.merge(a, b, on="date", how="outer", indicator=True)

    only_in_a = merged.loc[merged["_merge"] == "left_only", "date"].tolist()
    only_in_b = merged.loc[merged["_merge"] == "right_only", "date"].tolist()

    both = merged[merged["_merge"] == "both"].copy()
    if both.empty:
        return {
            "match_rate": 0.0,
            "price_diff_count": 0,
            "volume_diff_count": 0,
            "only_in_a": only_in_a,
            "only_in_b": only_in_b,
            "diff_details": pd.DataFrame(),
        }

    both["price_diff_pct"] = abs(both["close_a"] - both["close_b"]) / both["close_a"]
    price_diff = both[both["price_diff_pct"] > tolerance]
    volume_diff = both[abs(both["volume_a"] - both["volume_b"]) / both["volume_a"].replace(0, 1) > tolerance]

    match_count = len(both) - len(price_diff)
    match_rate = match_count / len(both) if len(both) > 0 else 0.0

    return {
        "match_rate": round(match_rate, 4),
        "price_diff_count": len(price_diff),
        "volume_diff_count": len(volume_diff),
        "only_in_a": only_in_a,
        "only_in_b": only_in_b,
        "diff_details": price_diff[["date", "close_a", "close_b", "price_diff_pct"]],
    }
