# A股量化交易系统 - 项目设计文档

## 1. 项目概述

**项目名称**: quant_v1

**项目目标**: 构建一套完整的A股量化交易辅助系统，涵盖资讯抓取、行情数据采集、技术指标计算、策略回测等核心功能。系统以本地运行为主，数据存储在SQLite中，支持通过命令行或脚本驱动各模块协同工作。

**核心原则**:
1. **文档先行** - 每个模块先写设计文档，再写代码
2. **函数优先** - 以独立函数为最小单元，避免过度封装
3. **松耦合高内聚** - 模块间通过DataFrame传递数据，互不依赖
4. **简单实用** - 不做过度设计，够用即可
5. **代码即文档** - 中文注释，函数签名清晰，参数类型明确

---

## 2. 技术栈

| 类别 | 技术选型 | 说明 |
|------|---------|------|
| 语言 | Python 3.10+ | 主力语言 |
| 数据采集 | akshare, baostock | A股行情/财务数据 |
| 资讯抓取 | requests, BeautifulSoup4 | 新闻/公告爬取 |
| 数据处理 | pandas, numpy | DataFrame为统一数据格式 |
| 本地存储 | sqlite3 | 轻量级关系存储 |
| 技术指标 | 自研 + ta-lib(可选) | MA/MACD/RSI/BOLL等 |
| 可视化 | matplotlib, mplfinance | K线图、回测曲线 |
| 交易日历 | pandas_market_calendars | 交易日判断 |
| AI辅助 | LLM prompt模板 | 资讯分析、报告生成 |

---

## 3. 系统架构

```
quant_v1/
├── docs/                       # 设计文档
│   ├── project_design.md       # 本文档
│   ├── data_acquisition.md     # 数据采集模块设计
│   ├── news_crawler.md         # 资讯抓取模块设计
│   ├── data_analysis.md        # 数据分析模块设计
│   ├── backtest.md             # 回测引擎设计
│   └── indicators.md           # 技术指标模块设计
├── src/
│   ├── data_acquisition/       # 行情数据采集
│   │   ├── akshare_client.py   # akshare数据源
│   │   ├── baostock_client.py  # baostock数据源
│   │   └── stock_list.py       # 股票列表管理
│   ├── news_crawler/           # 资讯抓取
│   │   ├── eastmoney.py        # 东方财富新闻
│   │   ├── sina.py             # 新浪财经
│   │   └── cninfo.py           # 巨潮资讯(公告)
│   ├── data_cleaning/          # 数据清洗
│   │   ├── price_cleaner.py    # 行情数据清洗
│   │   └── news_cleaner.py     # 资讯数据清洗
│   ├── data_storage/           # 数据存储
│   │   ├── db_manager.py       # SQLite管理
│   │   └── schema.py           # 表结构定义
│   ├── indicators/             # 技术指标
│   │   ├── moving_average.py   # 均线 MA/EMA
│   │   ├── macd.py             # MACD
│   │   ├── rsi.py              # RSI
│   │   ├── bollinger_bands.py  # 布林带
│   │   └── volume.py           # 成交量指标
│   ├── analysis/               # 数据分析
│   │   ├── stock_analyzer.py   # 个股分析
│   │   ├── sector_analyzer.py  # 板块分析
│   │   └── screener.py         # 选股器
│   ├── backtest/               # 回测引擎
│   │   ├── engine.py           # 回测核心引擎
│   │   ├── strategy.py         # 策略基类
│   │   ├── portfolio.py        # 组合管理
│   │   └── metrics.py          # 回测指标计算
│   ├── news_analysis/          # AI资讯分析
│   │   ├── summarizer.py       # 资讯摘要
│   │   └── sentiment.py        # 情绪分析
│   └── utils/                  # 工具函数
│       ├── date_utils.py       # 日期/交易日工具
│       ├── logger.py           # 日志
│       └── config.py           # 配置管理
├── prompts/                    # LLM提示词模板
│   ├── news_summary.md         # 资讯摘要提示词
│   ├── company_analysis.md     # 个股分析提示词
│   └── strategy_review.md      # 策略评审提示词
├── config/                     # 配置文件
│   └── settings.yaml           # 全局配置
├── data/                       # 数据目录
│   ├── raw/                    # 原始数据
│   └── processed/              # 清洗后数据
├── tests/                      # 测试
├── scripts/                    # 脚本入口
│   ├── fetch_data.py           # 拉取行情数据
│   ├── fetch_news.py           # 拉取资讯
│   ├── run_backtest.py         # 运行回测
│   └── daily_report.py         # 每日报告
├── main.py                     # 主入口
├── pyproject.toml              # 项目配置
└── README.md                   # 项目说明
```

---

## 4. 模块设计

### 4.1 数据采集模块 (data_acquisition)

**职责**: 从akshare/baostock获取A股行情、财务等基础数据。

**核心函数**:

```python
# akshare_client.py
def fetch_daily_bars(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """获取日K线数据
    Args:
        code: 股票代码, 如 "000001" 或 "sh000001"
        start_date: 开始日期 "2024-01-01"
        end_date: 结束日期 "2024-12-31"
    Returns:
        DataFrame: columns=[date, open, high, low, close, volume, amount]
    """

def fetch_financial_report(code: str, report_type: str) -> pd.DataFrame:
    """获取财务报表数据
    Args:
        code: 股票代码
        report_type: "income" | "balance" | "cashflow"
    Returns:
        DataFrame: 对应报表数据
    """

def fetch_stock_list() -> pd.DataFrame:
    """获取全部A股列表
    Returns:
        DataFrame: columns=[code, name, market, industry]
    """
```

**数据源优先级**:
- 行情数据: akshare优先，baostock备用
- 财务数据: baostock优先(结构化更好)
- 实时行情: akshare(更新更快)

### 4.2 资讯抓取模块 (news_crawler)

**职责**: 抓取东方财富、新浪财经、巨潮资讯等来源的新闻和公告。

**核心函数**:

```python
# eastmoney.py
def fetch_stock_news(code: str, limit: int = 20) -> pd.DataFrame:
    """获取个股新闻
    Returns:
        DataFrame: columns=[title, url, source, publish_time, content]
    """

def fetch_market_news(limit: int = 50) -> pd.DataFrame:
    """获取市场要闻"""

# cninfo.py
def fetch_announcements(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """获取公司公告
    Returns:
        DataFrame: columns=[title, url, publish_time, type, content]
    """
```

**抓取策略**:
- 使用requests + BeautifulSoup4解析HTML
- 设置合理的请求间隔(1-3秒)，避免被封IP
- 支持增量抓取，记录上次抓取时间
- 原始HTML缓存到data/raw/目录

### 4.3 数据存储模块 (data_storage)

**职责**: SQLite数据库管理，定义表结构，提供统一的读写接口。

**核心表结构**:

```sql
-- 股票基本信息
CREATE TABLE stock_info (
    code TEXT PRIMARY KEY,
    name TEXT,
    market TEXT,        -- sh/sz/bj
    industry TEXT,
    list_date TEXT,
    updated_at TEXT
);

-- 日K线数据
CREATE TABLE daily_bars (
    code TEXT,
    date TEXT,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume INTEGER,
    amount REAL,
    PRIMARY KEY (code, date)
);

-- 新闻资讯
CREATE TABLE news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT,           -- 个股代码，市场新闻为空
    title TEXT,
    url TEXT UNIQUE,
    source TEXT,
    publish_time TEXT,
    content TEXT,
    crawled_at TEXT
);

-- 公司公告
CREATE TABLE announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT,
    title TEXT,
    url TEXT UNIQUE,
    publish_time TEXT,
    type TEXT,
    content TEXT,
    crawled_at TEXT
);

-- 回测结果
CREATE TABLE backtest_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    strategy_name TEXT,
    params TEXT,          -- JSON格式策略参数
    start_date TEXT,
    end_date TEXT,
    initial_capital REAL,
    final_capital REAL,
    total_return REAL,
    annual_return REAL,
    max_drawdown REAL,
    sharpe_ratio REAL,
    win_rate REAL,
    created_at TEXT
);
```

**核心函数**:

```python
# db_manager.py
def init_db(db_path: str = "data/quant.db") -> None:
    """初始化数据库，创建所有表"""

def save_daily_bars(df: pd.DataFrame, code: str) -> int:
    """保存日K线数据，返回插入行数"""

def load_daily_bars(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """加载日K线数据"""

def save_news(df: pd.DataFrame) -> int:
    """保存新闻数据，URL去重"""

def load_news(code: str = None, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """加载新闻数据"""
```

### 4.4 技术指标模块 (indicators)

**职责**: 计算各类技术指标，每个指标独立一个文件。

**核心函数**:

```python
# moving_average.py
def calculate_ma(prices: pd.Series, window: int) -> pd.Series:
    """简单移动平均线"""

def calculate_ema(prices: pd.Series, window: int) -> pd.Series:
    """指数移动平均线"""

# macd.py
def calculate_macd(prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """MACD指标
    Returns:
        DataFrame: columns=[dif, dea, macd_bar]
    """

# rsi.py
def calculate_rsi(prices: pd.Series, window: int = 14) -> pd.Series:
    """相对强弱指标"""

# bollinger_bands.py
def calculate_boll(prices: pd.Series, window: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    """布林带
    Returns:
        DataFrame: columns=[upper, middle, lower]
    """

# volume.py
def calculate_volume_ma(volume: pd.Series, window: int) -> pd.Series:
    """成交量均线"""

def calculate_obv(close: pd.Series, volume: pd.Series) -> pd.Series:
    """OBV能量潮"""
```

**设计约束**:
- 输入统一为pd.Series，输出为pd.Series或pd.DataFrame
- 不做任何绘图，纯计算
- 每个函数独立可用，可任意组合

### 4.5 数据分析模块 (analysis)

**职责**: 基于行情和指标数据，提供分析和选股功能。

```python
# stock_analyzer.py
def analyze_stock(code: str, end_date: str, lookback_days: int = 120) -> dict:
    """个股综合分析
    Returns:
        dict: {
            "trend": "上升" | "下降" | "震荡",
            "support": float,     # 支撑位
            "resistance": float,  # 压力位
            "signals": list[str], # 技术信号列表
            "score": float,       # 综合评分 0-100
        }
    """

# screener.py
def screen_stocks(conditions: dict) -> pd.DataFrame:
    """条件选股
    Args:
        conditions: {
            "ma_cross": "golden",       # 金叉
            "rsi_range": (30, 70),      # RSI区间
            "volume_ratio": 1.5,        # 量比
            "market_cap_range": (50, 500),  # 市值(亿)
        }
    Returns:
        DataFrame: 符合条件的股票列表
    """
```

### 4.6 回测引擎模块 (backtest)

**职责**: 模拟历史交易，评估策略表现。

```python
# strategy.py
class Strategy:
    """策略基类"""

    def __init__(self, params: dict = None):
        self.params = params or {}

    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """生成交易信号
        Args:
            data: 包含OHLCV和指标的DataFrame
        Returns:
            Series: 1=买入, -1=卖出, 0=持有
        """
        raise NotImplementedError

# engine.py
class BacktestEngine:
    """回测引擎"""

    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital

    def run(self, strategy: Strategy, data: pd.DataFrame,
            start_date: str, end_date: str) -> dict:
        """运行回测
        Returns:
            dict: {
                "total_return": float,
                "annual_return": float,
                "max_drawdown": float,
                "sharpe_ratio": float,
                "win_rate": float,
                "trade_count": int,
                "trades": pd.DataFrame,      # 交易明细
                "equity_curve": pd.Series,   # 资金曲线
            }
        """

# metrics.py
def calculate_max_drawdown(equity_curve: pd.Series) -> float:
    """最大回撤"""

def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.03) -> float:
    """夏普比率"""

def calculate_win_rate(trades: pd.DataFrame) -> float:
    """胜率"""
```

**回测约束**:
- 默认按收盘价成交，不考虑滑点(后续可扩展)
- 支持手续费设置(默认万分之三)
- 支持涨跌停限制
- 不支持做空(仅做多)

### 4.7 AI辅助模块 (news_analysis)

**职责**: 利用LLM对资讯进行摘要和情绪分析。

```python
# summarizer.py
def summarize_news(news_df: pd.DataFrame, llm_client) -> str:
    """对一批新闻生成摘要报告"""

# sentiment.py
def analyze_sentiment(text: str, llm_client) -> dict:
    """分析文本情绪
    Returns:
        dict: {"sentiment": "positive" | "negative" | "neutral", "score": float, "reason": str}
    """
```

---

## 5. 数据流

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  akshare    │────>│             │────>│             │
│  baostock   │     │  data_      │     │  SQLite     │
│             │     │  cleaning   │     │  (quant.db) │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                               │
┌─────────────┐     ┌─────────────┐            │
│  eastmoney  │────>│  news_      │────────────┤
│  sina       │     │  cleaning   │            │
│  cninfo     │     └─────────────┘            │
└─────────────┘                                │
                                               ▼
                    ┌─────────────┐     ┌─────────────┐
                    │  indicators │<────│  analysis   │
                    │             │     │  screener   │
                    └──────┬──────┘     └─────────────┘
                           │
                           ▼
                    ┌─────────────┐     ┌─────────────┐
                    │  backtest   │────>│  回测报告    │
                    │  engine     │     │  (图表+指标) │
                    └─────────────┘     └─────────────┘
```

---

## 6. 开发计划

### Phase 1: 基础设施
- [ ] 项目初始化(pyproject.toml, .gitignore)
- [ ] SQLite数据库模块(schema + db_manager)
- [ ] 日期工具函数
- [ ] 配置管理

### Phase 2: 数据采集
- [ ] akshare行情数据采集
- [ ] baostock备用数据源
- [ ] 股票列表管理
- [ ] 数据采集脚本(fetch_data.py)

### Phase 3: 资讯抓取
- [ ] 东方财富新闻抓取
- [ ] 巨潮资讯公告抓取
- [ ] 资讯去重和存储
- [ ] 资讯抓取脚本(fetch_news.py)

### Phase 4: 技术指标
- [ ] MA/EMA均线
- [ ] MACD指标
- [ ] RSI指标
- [ ] 布林带
- [ ] 成交量指标

### Phase 5: 分析与选股
- [ ] 个股技术分析
- [ ] 条件选股器
- [ ] K线可视化

### Phase 6: 回测引擎
- [ ] 策略基类
- [ ] 回测引擎核心
- [ ] 回测指标计算
- [ ] 内置策略示例(双均线、MACD等)
- [ ] 回测脚本(run_backtest.py)

### Phase 7: AI辅助
- [ ] LLM prompt模板
- [ ] 资讯摘要生成
- [ ] 情绪分析
- [ ] 每日报告生成(daily_report.py)

---

## 7. 配置示例

```yaml
# config/settings.yaml
database:
  path: "data/quant.db"

data_source:
  preferred: "akshare"      # 首选数据源
  fallback: "baostock"      # 备用数据源

crawler:
  request_interval: 2       # 请求间隔(秒)
  timeout: 30               # 请求超时(秒)
  max_retries: 3            # 最大重试次数
  user_agent: "Mozilla/5.0 ..."

backtest:
  initial_capital: 100000   # 初始资金
  commission_rate: 0.0003   # 手续费率
  slippage: 0               # 滑点(暂不启用)
  stamp_tax: 0.001          # 印花税(卖出)

logging:
  level: "INFO"
  file: "logs/quant.log"
```

---

## 8. 依赖清单

```toml
# pyproject.toml
[project]
name = "quant-v1"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "pandas>=2.0",
    "numpy>=1.24",
    "akshare>=1.10",
    "baostock>=0.8",
    "requests>=2.28",
    "beautifulsoup4>=4.12",
    "matplotlib>=3.7",
    "mplfinance>=0.12",
    "pandas_market_calendars>=4.0",
    "pyyaml>=6.0",
    "tqdm>=4.65",
]
```
