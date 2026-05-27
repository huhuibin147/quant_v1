# K线数据采集模块 - 设计文档

## 1. 模块职责

负责从多个数据源(akshare、baostock)采集A股K线数据，确保数据完整性和一致性，存储到本地SQLite数据库。

**本模块做**:
- 采集日K线数据(开高低收、成交量、成交额)
- 多数据源互相校验、自动补全
- 增量更新(只采集缺失日期)
- 数据完整性检查与修复

**本模块不做**:
- 分钟级K线(后续扩展)
- 技术指标计算(交给indicators模块)
- 数据清洗(交给data_cleaning模块)

---

## 2. 数据源对比

| 特性 | akshare | baostock |
|------|---------|----------|
| 是否免费 | 是 | 是 |
| 是否需要登录 | 否 | 需要login/logout |
| 数据延迟 | 接近实时 | T+1(收盘后更新) |
| 历史数据深度 | 上市至今 | 上市至今 |
| 接口稳定性 | 中等(偶尔接口变更) | 高(接口稳定) |
| 请求频率限制 | 有(需控制间隔) | 宽松 |
| 复权数据 | 支持前/后复权 | 支持前/后复权 |

**策略**: akshare为主(数据更新快)，baostock为辅(校验和补全)。

---

## 3. 统一数据格式

所有数据源返回的DataFrame必须统一为以下格式:

```python
KLINE_COLUMNS = {
    "code": str,        # 股票代码，统一6位纯数字，如 "000001"
    "date": str,        # 交易日期，格式 "YYYY-MM-DD"
    "open": float,      # 开盘价
    "high": float,      # 最高价
    "low": float,       # 最低价
    "close": float,     # 收盘价
    "volume": int,      # 成交量(股)
    "amount": float,    # 成交额(元)
    "turnover": float,  # 换手率(可选，部分数据源无此字段)
}
```

**代码统一规则**:
- 存储统一用6位纯数字: "000001", "600519"
- akshare接口自动适配(其内部支持纯数字)
- baostock接口需要加市场前缀: "sh.600519", "sz.000001"
- 转换函数: `code_to_baostock(code: str) -> str`

---

## 4. 核心函数

### 4.1 数据源层(src/data_acquisition/)

#### akshare_client.py

```python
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
```

#### baostock_client.py

```python
def login() -> None:
    """登录baostock会话"""

def logout() -> None:
    """登出baostock会话"""

def fetch_daily_bars(code: str, start_date: str, end_date: str, adjust: str = "2") -> pd.DataFrame:
    """从baostock获取日K线数据

    Args:
        code: 股票代码，6位纯数字
        start_date: 开始日期 "YYYY-MM-DD"
        end_date: 结束日期 "YYYY-MM-DD"
        adjust: 复权类型 "1"(后复权) | "2"(前复权) | "3"(不复权)

    Returns:
        DataFrame: columns=[code, date, open, high, low, close, volume, amount]
    """
```

#### stock_list.py

```python
def fetch_stock_list() -> pd.DataFrame:
    """获取全部A股股票列表

    Returns:
        DataFrame: columns=[code, name, market, list_date]
        market: "sh" | "sz" | "bj"
    """

def get_active_stocks(date: str = None) -> list[str]:
    """获取指定日期的活跃股票代码列表(排除ST、退市)

    Args:
        date: 日期，默认今天

    Returns:
        list: 股票代码列表
    """
```

### 4.2 存储层(src/data_storage/)

#### db_manager.py

```python
def init_db(db_path: str = None) -> None:
    """初始化数据库，创建表和索引"""

def save_daily_bars(df: pd.DataFrame) -> int:
    """保存日K线数据到数据库，按(code, date)去重

    Args:
        df: 标准K线DataFrame

    Returns:
        int: 实际插入/更新的行数
    """

def load_daily_bars(code: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """从数据库加载日K线数据

    Args:
        code: 股票代码
        start_date: 起始日期，默认最早
        end_date: 结束日期，默认最新

    Returns:
        DataFrame: 标准K线格式
    """

def get_latest_date(code: str) -> str | None:
    """获取某只股票在数据库中的最新日期

    Returns:
        str: 最新日期 "YYYY-MM-DD"，无数据返回None
    """

def get_missing_dates(code: str, start_date: str, end_date: str) -> list[str]:
    """获取指定区间内缺失的交易日列表

    Returns:
        list: 缺失日期列表，格式 ["YYYY-MM-DD", ...]
    """

def get_data_stats() -> pd.DataFrame:
    """获取数据库中所有股票的数据统计

    Returns:
        DataFrame: columns=[code, record_count, min_date, max_date, last_updated]
    """
```

#### schema.py

```python
# 表结构定义，集中管理
DAILY_BARS_TABLE = """
CREATE TABLE IF NOT EXISTS daily_bars (
    code TEXT NOT NULL,
    date TEXT NOT NULL,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume INTEGER,
    amount REAL,
    turnover REAL,
    source TEXT,
    updated_at TEXT DEFAULT (datetime('now', 'localtime')),
    PRIMARY KEY (code, date)
)
"""

DAILY_BARS_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_daily_bars_code ON daily_bars(code)",
    "CREATE INDEX IF NOT EXISTS idx_daily_bars_date ON daily_bars(date)",
    "CREATE INDEX IF NOT EXISTS idx_daily_bars_code_date ON daily_bars(code, date)",
]

STOCK_INFO_TABLE = """
CREATE TABLE IF NOT EXISTS stock_info (
    code TEXT PRIMARY KEY,
    name TEXT,
    market TEXT,
    industry TEXT,
    list_date TEXT,
    is_active INTEGER DEFAULT 1,
    updated_at TEXT DEFAULT (datetime('now', 'localtime'))
)
"""

FETCH_LOG_TABLE = """
CREATE TABLE IF NOT EXISTS fetch_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT,
    source TEXT,
    start_date TEXT,
    end_date TEXT,
    row_count INTEGER,
    status TEXT,
    error_msg TEXT,
    created_at TEXT DEFAULT (datetime('now', 'localtime'))
)
"""
```

**fetch_log表说明**: 记录每次采集行为，用于问题追踪和去重判断。

### 4.3 编排层(src/data_acquisition/kline_fetcher.py)

```python
def fetch_and_save(code: str, start_date: str, end_date: str, sources: list[str] = None) -> dict:
    """采集单只股票K线数据并保存到数据库

    流程:
    1. 查询数据库获取该股票最新日期
    2. 计算实际需要采集的日期范围(增量)
    3. 从主数据源(akshare)采集
    4. 检查数据完整性(是否有缺失交易日)
    5. 如有缺失，从备用数据源(baostock)补采
    6. 校验数据一致性(两个源的数据对比)
    7. 保存到数据库
    8. 记录采集日志

    Args:
        code: 股票代码
        start_date: 期望起始日期
        end_date: 期望结束日期
        sources: 数据源列表，默认 ["akshare", "baostock"]

    Returns:
        dict: {
            "code": str,
            "total_rows": int,        # 本次采集总行数
            "new_rows": int,          # 新增行数
            "updated_rows": int,      # 更新行数
            "missing_dates": list,    # 仍缺失的日期(如有)
            "sources_used": list,     # 实际使用的数据源
            "status": str,            # "success" | "partial" | "failed"
        }
    """

def batch_fetch(codes: list[str], start_date: str, end_date: str,
                batch_size: int = 50, interval: float = 1.0) -> pd.DataFrame:
    """批量采集多只股票K线数据

    Args:
        codes: 股票代码列表
        start_date: 起始日期
        end_date: 结束日期
        batch_size: 每批数量(控制内存)
        interval: 每只股票间隔秒数(防封IP)

    Returns:
        DataFrame: 汇总结果 columns=[code, status, new_rows, missing_count]
    """

def fetch_all_latest(date: str = None) -> pd.DataFrame:
    """采集全市场最新K线数据

    流程:
    1. 获取活跃股票列表
    2. 对每只股票，查询数据库最新日期
    3. 增量采集最新数据
    4. 返回汇总统计

    Args:
        date: 目标日期，默认今天

    Returns:
        DataFrame: 汇总统计
    """

def check_completeness(code: str, start_date: str, end_date: str) -> dict:
    """检查指定股票数据完整性

    Returns:
        dict: {
            "code": str,
            "expected_days": int,     # 期望交易日数
            "actual_days": int,       # 实际数据天数
            "missing_dates": list,    # 缺失日期列表
            "extra_dates": list,      # 多余日期列表(非交易日有数据)
            "completeness": float,    # 完整率 actual/expected
        }
    """

def repair_missing(code: str, start_date: str, end_date: str) -> dict:
    """修复缺失数据

    流程:
    1. 调用check_completeness获取缺失列表
    2. 按缺失日期范围分段
    3. 从备用数据源逐段补采
    4. 再次检查完整性
    5. 返回修复结果

    Returns:
        dict: {
            "code": str,
            "before_missing": int,    # 修复前缺失数
            "after_missing": int,     # 修复后缺失数
            "repaired": int,          # 修复行数
            "still_missing": list,    # 仍缺失的日期
        }
    """
```

### 4.4 工具层(src/utils/)

#### date_utils.py

```python
def get_trading_days(start_date: str, end_date: str) -> list[str]:
    """获取指定区间的A股交易日列表

    Returns:
        list: 交易日列表，格式 ["YYYY-MM-DD", ...]
    """

def is_trading_day(date: str) -> bool:
    """判断是否为A股交易日"""

def get_latest_trading_day(date: str = None) -> str:
    """获取最近的交易日(含当天，若非交易日则往前找)"""

def code_to_baostock(code: str) -> str:
    """股票代码转baostock格式: "600519" -> "sh.600519"

    规则:
    - 60/68开头 -> sh.
    - 00/30/001/002/003开头 -> sz.
    - 4/8开头 -> bj.(北交所)
    """

def code_to_akshare(code: str) -> str:
    """股票代码转akshare格式(akshare支持纯数字，直接返回)"""
```

---

## 5. 数据完整性保障机制

### 5.1 三级校验

```
采集完成
    │
    ▼
[第一级] 字段非空校验 ──→ open/high/low/close/volume 不能为NaN或0
    │
    ▼
[第二级] 交易日连续性校验 ──→ 对比交易日历，检查是否有缺失日期
    │
    ▼
[第三级] 多源交叉校验 ──→ akshare与baostock数据对比，差异>1%告警
```

### 5.2 校验函数

```python
# src/data_cleaning/price_cleaner.py

def validate_kline(df: pd.DataFrame) -> dict:
    """K线数据基础校验

    检查项:
    - open/high/low/close 非空、非0、正数
    - high >= max(open, close)
    - low <= min(open, close)
    - volume >= 0
    - amount >= 0
    - date 格式正确

    Returns:
        dict: {
            "valid": bool,
            "total_rows": int,
            "invalid_rows": int,
            "issues": list[str],  # 问题描述列表
        }
    """

def cross_validate(source_a: pd.DataFrame, source_b: pd.DataFrame, tolerance: float = 0.01) -> dict:
    """多源数据交叉校验

    Args:
        source_a: 数据源A的DataFrame
        source_b: 数据源B的DataFrame
        tolerance: 价格差异容忍度，默认1%

    Returns:
        dict: {
            "match_rate": float,          # 匹配率
            "price_diff_count": int,      # 价格差异行数
            "volume_diff_count": int,     # 成交量差异行数
            "only_in_a": list[str],       # 仅在A中的日期
            "only_in_b": list[str],       # 仅在B中的日期
            "diff_details": DataFrame,    # 差异明细
        }
    """
```

### 5.3 缺失数据自动补全流程

```
fetch_and_save("000001", "2024-01-01", "2024-12-31")
    │
    ├─ 1. 查DB最新日期 → "2024-10-01"
    │
    ├─ 2. 增量范围: "2024-10-02" ~ "2024-12-31"
    │
    ├─ 3. akshare采集 → 得到60天数据
    │
    ├─ 4. 交易日历比对 → 期望62天，缺失2天
    │     missing: ["2024-11-15", "2024-12-03"]
    │
    ├─ 5. baostock补采这2天
    │     ├─ 成功: 2024-11-15
    │     └─ 失败: 2024-12-31(可能是最新数据未更新)
    │
    ├─ 6. 保存到DB
    │
    └─ 7. 返回结果: status="partial", missing=["2024-12-03"]
```

---

## 6. 表结构与索引策略

### 6.1 daily_bars表

```sql
CREATE TABLE IF NOT EXISTS daily_bars (
    code TEXT NOT NULL,          -- 6位纯数字
    date TEXT NOT NULL,          -- YYYY-MM-DD
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume INTEGER,              -- 成交量(股)
    amount REAL,                 -- 成交额(元)
    turnover REAL,               -- 换手率(%)
    source TEXT,                 -- 数据来源: "akshare" | "baostock" | "merged"
    updated_at TEXT DEFAULT (datetime('now', 'localtime')),
    PRIMARY KEY (code, date)
);

-- 查询优化索引
CREATE INDEX IF NOT EXISTS idx_daily_bars_code ON daily_bars(code);
CREATE INDEX IF NOT EXISTS idx_daily_bars_date ON daily_bars(date);
```

### 6.2 stock_info表

```sql
CREATE TABLE IF NOT EXISTS stock_info (
    code TEXT PRIMARY KEY,
    name TEXT,
    market TEXT,                 -- "sh" | "sz" | "bj"
    industry TEXT,
    list_date TEXT,
    is_active INTEGER DEFAULT 1, -- 0=退市/ST
    updated_at TEXT DEFAULT (datetime('now', 'localtime'))
);
```

### 6.3 fetch_log表

```sql
CREATE TABLE IF NOT EXISTS fetch_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT,                   -- 股票代码，全市场采集时为"_ALL_"
    source TEXT,                 -- 数据源
    start_date TEXT,
    end_date TEXT,
    row_count INTEGER,           -- 采集行数
    status TEXT,                 -- "success" | "partial" | "failed"
    error_msg TEXT,
    created_at TEXT DEFAULT (datetime('now', 'localtime'))
);
```

---

## 7. 采集脚本(scripts/fetch_data.py)

### 7.1 命令行接口

```bash
# 采集单只股票(全量)
python scripts/fetch_data.py --code 000001 --start 2020-01-01 --end 2024-12-31

# 采集单只股票(增量，自动从DB最新日期开始)
python scripts/fetch_data.py --code 000001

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
```

### 7.2 输出示例

```
[2024-12-31 18:00:01] 开始采集 000001 (平安银行)
[2024-12-31 18:00:01]   数据库最新日期: 2024-10-01
[2024-12-31 18:00:01]   增量采集范围: 2024-10-02 ~ 2024-12-31
[2024-12-31 18:00:03]   akshare: 获取 60 条数据
[2024-12-31 18:00:03]   完整性检查: 期望62天, 实际60天, 缺失2天
[2024-12-31 18:00:05]   baostock补采: 成功1条, 失败1条
[2024-12-31 18:00:05]   保存完成: 新增58条, 更新2条
[2024-12-31 18:00:05]   结果: partial (仍缺失1天: 2024-12-31)
```

---

## 8. 定时任务(暂不启用)

### 8.1 设计方案

```bash
# crontab配置(当前注释，后续稳定后启用)

# 每日18:00采集当日全市场数据
# 0 18 * * 1-5 cd /path/to/quant_v1 && python scripts/fetch_data.py --all >> logs/fetch.log 2>&1

# 每日18:30检查并修复缺失
# 30 18 * * 1-5 cd /path/to/quant_v1 && python scripts/fetch_data.py --repair-all >> logs/repair.log 2>&1

# 每周日21:00全量数据完整性检查
# 0 21 * * 0 cd /path/to/quant_v1 && python scripts/fetch_data.py --check-all >> logs/check.log 2>&1
```

### 8.2 启用条件

定时任务在满足以下条件后才打开:
- [ ] 单只股票采集稳定运行1周无报错
- [ ] 全市场采集耗时在30分钟以内
- [ ] 数据完整率达到99%以上
- [ ] 错误重试机制验证通过

---

## 9. 异常处理策略

| 异常场景 | 处理方式 |
|---------|---------|
| 网络超时 | 重试3次，间隔2^n秒 |
| 数据源接口变更 | 记录错误日志，切换备用源 |
| 股票代码不存在 | 跳过，记录warning |
| 数据格式异常 | 跳过该条记录，记录error |
| 数据库写入失败 | 回滚事务，记录error，不中断批量 |
| baostock未登录 | 自动login，完成后logout |
| 全市场采集中途失败 | 已采集的正常保存，记录失败列表 |

---

## 10. 测试要点

### 单元测试
- [ ] akshare单股采集返回正确格式
- [ ] baostock单股采集返回正确格式
- [ ] 代码格式转换(sh/sz/bj)
- [ ] 交易日计算正确性
- [ ] 数据校验(正常/异常数据)
- [ ] 交叉校验(两个源对比)

### 集成测试
- [ ] 采集→存储→读取完整流程
- [ ] 增量采集(已有部分数据)
- [ ] 缺失数据自动补全
- [ ] fetch_log正确记录

### 端到端测试
- [ ] 单只股票全量采集
- [ ] 多只股票批量采集
- [ ] 全市场采集(小规模验证)

---

## 11. 文件清单

```
src/
├── data_acquisition/
│   ├── __init__.py
│   ├── akshare_client.py      # akshare数据源
│   ├── baostock_client.py     # baostock数据源
│   ├── stock_list.py          # 股票列表管理
│   └── kline_fetcher.py       # 编排层(多源采集、校验、补全)
├── data_cleaning/
│   ├── __init__.py
│   └── price_cleaner.py       # K线校验函数
├── data_storage/
│   ├── __init__.py
│   ├── db_manager.py          # 数据库读写
│   └── schema.py              # 表结构定义
└── utils/
    ├── __init__.py
    └── date_utils.py          # 日期/交易日工具

scripts/
└── fetch_data.py              # 采集脚本入口

tests/
├── test_data_acquisition/
│   ├── test_akshare_client.py
│   ├── test_baostock_client.py
│   ├── test_stock_list.py
│   └── test_kline_fetcher.py
├── test_data_cleaning/
│   └── test_price_cleaner.py
├── test_data_storage/
│   └── test_db_manager.py
└── test_utils/
    └── test_date_utils.py
```
