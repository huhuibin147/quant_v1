#!/usr/bin/env python3
"""K线数据采集脚本

用法:
    # 采集单只股票(增量)
    python scripts/fetch_data.py --code 000001

    # 采集单只股票(指定范围)
    python scripts/fetch_data.py --code 000001 --start 2024-01-01 --end 2024-12-31

    # 采集多只股票
    python scripts/fetch_data.py --codes 000001,600519,300750 --start 2024-01-01

    # 采集全市场最新数据
    python scripts/fetch_data.py --all

    # 检查数据完整性
    python scripts/fetch_data.py --check --code 000001 --start 2024-01-01 --end 2024-12-31

    # 修复缺失数据
    python scripts/fetch_data.py --repair --code 000001 --start 2024-01-01 --end 2024-12-31

    # 查看数据库统计
    python scripts/fetch_data.py --stats
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data_acquisition.kline_fetcher import (
    batch_fetch,
    check_completeness,
    fetch_all_latest,
    fetch_and_save,
    repair_missing,
)
from src.data_acquisition.baostock_client import logout as bs_logout
from src.data_storage.db_manager import get_data_stats, init_db
from src.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    parser = argparse.ArgumentParser(description="A股K线数据采集工具")
    parser.add_argument("--code", type=str, help="单只股票代码，如 000001")
    parser.add_argument("--codes", type=str, help="多只股票代码，逗号分隔，如 000001,600519")
    parser.add_argument("--all", action="store_true", help="采集全市场最新数据")
    parser.add_argument("--start", type=str, help="起始日期 YYYY-MM-DD")
    parser.add_argument("--end", type=str, help="结束日期 YYYY-MM-DD")
    parser.add_argument("--check", action="store_true", help="检查数据完整性")
    parser.add_argument("--repair", action="store_true", help="修复缺失数据")
    parser.add_argument("--stats", action="store_true", help="查看数据库统计")
    args = parser.parse_args()

    init_db()

    try:
        if args.stats:
            _show_stats()
        elif args.check:
            _check_data(args)
        elif args.repair:
            _repair_data(args)
        elif args.all:
            _fetch_all(args)
        elif args.code:
            _fetch_single(args)
        elif args.codes:
            _fetch_multi(args)
        else:
            parser.print_help()
    finally:
        try:
            bs_logout()
        except Exception:
            pass


def _show_stats():
    """显示数据库统计"""
    df = get_data_stats()
    if df.empty:
        print("数据库暂无数据")
        return
    print(f"\n数据库中共有 {len(df)} 只股票:")
    print(f"  总记录数: {df['record_count'].sum()}")
    print(f"  日期范围: {df['min_date'].min()} ~ {df['max_date'].max()}")
    print(f"\n前20条:")
    print(df.head(20).to_string(index=False))


def _check_data(args):
    """检查数据完整性"""
    if not args.code or not args.start or not args.end:
        print("错误: --check 需要 --code, --start, --end")
        return
    result = check_completeness(args.code, args.start, args.end)
    print(f"\n{args.code} 数据完整性:")
    print(f"  期望交易日: {result['expected_days']}天")
    print(f"  实际数据: {result['actual_days']}天")
    print(f"  完整率: {result['completeness'] * 100:.1f}%")
    if result["missing_dates"]:
        print(f"  缺失日期({len(result['missing_dates'])}天):")
        for d in result["missing_dates"][:10]:
            print(f"    {d}")
        if len(result["missing_dates"]) > 10:
            print(f"    ... 还有{len(result['missing_dates']) - 10}天")


def _repair_data(args):
    """修复缺失数据"""
    if not args.code or not args.start or not args.end:
        print("错误: --repair 需要 --code, --start, --end")
        return
    print(f"修复 {args.code} 缺失数据...")
    result = repair_missing(args.code, args.start, args.end)
    print(f"  修复前缺失: {result['before_missing']}天")
    print(f"  修复后缺失: {result['after_missing']}天")
    print(f"  成功修复: {result['repaired']}条")
    if result["still_missing"]:
        print(f"  仍缺失: {result['still_missing'][:5]}")


def _fetch_all(args):
    """采集全市场"""
    date = args.end or datetime.now().strftime("%Y-%m-%d")
    print(f"全市场采集目标日期: {date}")
    result = fetch_all_latest(date)
    success = (result["status"] == "success").sum()
    failed = (result["status"] == "failed").sum()
    print(f"\n采集完成: 成功{success}, 失败{failed}")


def _fetch_single(args):
    """采集单只股票"""
    start = args.start or "2020-01-01"
    end = args.end or datetime.now().strftime("%Y-%m-%d")
    print(f"采集 {args.code}: {start} ~ {end}")
    result = fetch_and_save(args.code, start, end)
    print(f"  状态: {result['status']}")
    print(f"  新增: {result['new_rows']}行")
    if result["missing_dates"]:
        print(f"  缺失: {len(result['missing_dates'])}天")


def _fetch_multi(args):
    """采集多只股票"""
    codes = [c.strip() for c in args.codes.split(",")]
    start = args.start or "2020-01-01"
    end = args.end or datetime.now().strftime("%Y-%m-%d")
    print(f"批量采集 {len(codes)} 只股票: {start} ~ {end}")
    batch_fetch(codes, start, end)


if __name__ == "__main__":
    main()
