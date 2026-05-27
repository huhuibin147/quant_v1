# 开发规范与开发流程

## 1. 核心原则

```
文档先行 → 设计评审 → 编码实现 → 自动验证 → 合并入库
```

每一条规则都不是建议，是必须遵守的约束。违反规则的代码不允许提交。

---

## 2. 代码规范

### 2.1 项目结构

```
quant_v1/
├── src/                # 源码，按模块划分目录
├── tests/              # 测试，目录结构与src/镜像
├── docs/               # 设计文档，每个模块一个
├── prompts/            # LLM提示词模板
├── config/             # 配置文件
├── data/               # 数据(不入git)
│   ├── raw/
│   └── processed/
├── scripts/            # 脚本入口
└── logs/               # 日志(不入git)
```

### 2.2 文件命名

| 类型 | 规则 | 示例 |
|------|------|------|
| 模块目录 | 小写下划线 | `data_acquisition/` |
| 源文件 | 小写下划线.py | `moving_average.py` |
| 测试文件 | test_前缀 | `test_moving_average.py` |
| 文档文件 | 小写下划线.md | `data_acquisition.md` |
| 配置文件 | 小写.yaml | `settings.yaml` |
| 脚本文件 | 小写下划线.py | `fetch_data.py` |

### 2.3 函数规范

```python
def function_name(param1: str, param2: int, param3: float = 0.5) -> pd.DataFrame:
    """一句话说明函数用途

    Args:
        param1: 参数说明
        param2: 参数说明
        param3: 参数说明，默认值说明

    Returns:
        类型: 返回值说明，列出关键字段

    Raises:
        ValueError: 触发条件说明
    """
```

**规则**:
- 每个函数只做一件事
- 参数不超过5个，超过则用dataclass或dict封装
- 返回值统一用pd.DataFrame或dict，不用自定义类(除回测策略基类)
- 禁止隐式副作用(修改全局变量、写文件等，除非函数名明确表达)
- 函数体不超过50行，超过必须拆分

### 2.4 模块规范

- 一个文件一个主题，文件内函数不超过10个
- 模块间通过DataFrame传递数据，禁止跨模块直接import内部函数
- 公共函数在模块`__init__.py`中显式导出
- 循环依赖禁止，如需共享逻辑，提取到`utils/`

### 2.5 命名规范

```python
# 函数: 小写下划线，动词开头
def fetch_daily_bars() -> pd.DataFrame: ...
def calculate_ma() -> pd.Series: ...
def screen_stocks() -> pd.DataFrame: ...

# 变量: 小写下划线
daily_bars_df = fetch_daily_bars("000001", "2024-01-01", "2024-12-31")
short_ma = calculate_ma(prices, window=5)

# 常量: 大写下划线
DEFAULT_COMMISSION_RATE = 0.0003
MAX_RETRY_COUNT = 3

# 类: 大驼峰
class BacktestEngine: ...
class Strategy: ...

# 私有: 单下划线前缀
def _validate_date(date_str: str) -> bool: ...
```

### 2.6 导入顺序

```python
# 1. 标准库
import os
import sqlite3
from datetime import datetime

# 2. 第三方库
import pandas as pd
import numpy as np
import akshare as ak

# 3. 项目内部模块
from src.data_storage.db_manager import load_daily_bars
from src.indicators.moving_average import calculate_ma
```

### 2.7 错误处理

```python
# 只在系统边界做校验(用户输入、外部API、文件IO)
def fetch_daily_bars(code: str, start_date: str, end_date: str) -> pd.DataFrame:
    if not code or not code.isdigit():
        raise ValueError(f"无效的股票代码: {code}")
    # 内部逻辑不做防御性校验
    ...

# 网络请求必须有重试和超时
def _request_with_retry(url: str, max_retries: int = 3) -> requests.Response:
    for i in range(max_retries):
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            return resp
        except requests.RequestException:
            if i == max_retries - 1:
                raise
            time.sleep(2 ** i)

# 禁止裸except
try:
    ...
except ValueError as e:     # 捕获具体异常
    logger.error(f"数据格式错误: {e}")
```

### 2.8 日志规范

```python
from src.utils.logger import get_logger

logger = get_logger(__name__)

# 使用规则:
logger.info("开始获取000001日K线数据")           # 关键流程节点
logger.warning("akshare请求失败，切换baostock")  # 可恢复的异常
logger.error("数据库写入失败: {e}")               # 不可恢复的错误
logger.debug("获取到1250条记录")                  # 调试信息

# 禁止:
print(...)   # 不用print，全部用logger
```

---

## 3. 文档驱动开发

### 3.1 文档清单

每个模块必须有对应的设计文档，放在`docs/`目录:

| 模块 | 文档 | 内容 |
|------|------|------|
| data_acquisition | `docs/data_acquisition.md` | 数据源接口、字段映射、异常处理 |
| news_crawler | `docs/news_crawler.md` | 目标站点、抓取策略、反爬对策 |
| data_storage | `docs/data_storage.md` | 表结构、索引策略、迁移方案 |
| indicators | `docs/indicators.md` | 算法公式、参数含义、边界条件 |
| analysis | `docs/data_analysis.md` | 分析维度、评分逻辑、选股条件 |
| backtest | `docs/backtest.md` | 策略接口、回测流程、指标公式 |

### 3.2 文档模板

每个模块设计文档必须包含以下章节:

```markdown
# 模块名称

## 1. 模块职责
一句话说明该模块做什么、不做什么。

## 2. 接口设计
列出所有公开函数，包含完整签名、参数说明、返回值说明。

## 3. 数据模型
涉及的数据结构、表结构、字段定义。

## 4. 外部依赖
依赖的第三方库、外部API、数据源。

## 5. 异常处理
可能的异常场景和处理策略。

## 6. 性能约束
数据量预期、时间复杂度要求、内存限制。

## 7. 测试要点
关键测试用例，覆盖正常/边界/异常场景。
```

### 3.3 文档与代码同步

- 代码变更必须同步更新文档，PR审查时检查一致性
- 文档中的函数签名必须与代码完全匹配
- 文档版本与代码版本绑定，不允许文档落后于代码

---

## 4. 开发流程

### 4.1 需求流程

```
需求提出 → 文档编写 → 设计评审 → 任务拆解 → 编码 → 测试 → 代码审查 → 合并
```

每个需求必须:
1. 在对应模块的设计文档中补充/修改设计
2. 拆解为可独立完成的任务
3. 每个任务关联到具体的函数或文件

### 4.2 Git分支策略

```
main              ← 稳定版本，可直接运行
├── dev           ← 开发主线，功能合并到这里
│   ├── feat/data-acquisition    ← 功能分支
│   ├── feat/news-crawler
│   ├── feat/indicators
│   └── fix/db-connection
```

**分支命名**:
- 新功能: `feat/模块名`
- 修复: `fix/问题描述`
- 文档: `docs/文档名`
- 重构: `refactor/描述`

**提交信息**:
```
<类型>(<模块>): <一句话描述>

类型: feat / fix / docs / refactor / test / chore

示例:
feat(indicators): 实现MACD指标计算
fix(storage): 修复日期索引重复插入问题
docs(backtest): 补充回测引擎接口设计
```

### 4.3 代码审查清单

提交PR前逐项自查:

**结构**
- [ ] 函数是否只做一件事
- [ ] 参数是否不超过5个
- [ ] 函数体是否不超过50行
- [ ] 文件内函数是否不超过10个

**规范**
- [ ] 命名是否符合规范(函数/变量/常量)
- [ ] 类型注解是否完整
- [ ] docstring是否包含Args/Returns/Raises
- [ ] 导入顺序是否正确
- [ ] 是否有print语句(应用logger)

**质量**
- [ ] 是否有单元测试
- [ ] 边界条件是否处理
- [ ] 网络请求是否有重试和超时
- [ ] 是否有硬编码的配置值(应提取到config)
- [ ] 模块间是否通过DataFrame交互(无跨模块内部import)

**文档**
- [ ] 设计文档是否同步更新
- [ ] 函数签名是否与文档一致
- [ ] 新增模块是否有对应设计文档

---

## 5. 测试规范

### 5.1 测试结构

```
tests/
├── test_data_acquisition/
│   ├── test_akshare_client.py
│   └── test_stock_list.py
├── test_indicators/
│   ├── test_moving_average.py
│   └── test_macd.py
├── test_backtest/
│   └── test_engine.py
└── conftest.py              # 共享fixtures
```

### 5.2 测试规则

```python
import pytest
import pandas as pd
from src.indicators.moving_average import calculate_ma

class TestCalculateMA:
    """均线计算测试"""

    def test_basic(self):
        """正常数据计算正确"""
        prices = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        result = calculate_ma(prices, window=3)
        assert result.iloc[2] == pytest.approx(2.0)
        assert result.iloc[4] == pytest.approx(4.0)

    def test_window_larger_than_data(self):
        """窗口大于数据长度时返回全NaN"""
        prices = pd.Series([1.0, 2.0])
        result = calculate_ma(prices, window=5)
        assert result.isna().all()

    def test_empty_series(self):
        """空序列输入"""
        prices = pd.Series([], dtype=float)
        result = calculate_ma(prices, window=3)
        assert len(result) == 0

    def test_with_nan(self):
        """输入含NaN"""
        prices = pd.Series([1.0, float('nan'), 3.0, 4.0, 5.0])
        result = calculate_ma(prices, window=3)
        # 验证行为是否符合预期
```

**覆盖率要求**:
- 工具函数(utils/): 100%
- 技术指标(indicators/): 100%
- 数据存储(data_storage/): ≥90%
- 回测引擎(backtest/): ≥90%
- 数据采集(data_acquisition/): ≥70%(依赖外部API，部分mock)

### 5.3 测试分类

```python
# 单元测试: 不依赖外部服务，纯计算逻辑
@pytest.mark.unit
def test_calculate_ma(): ...

# 集成测试: 需要数据库或文件系统
@pytest.mark.integration
def test_save_and_load_daily_bars(): ...

# 端到端测试: 需要网络请求(可选跳过)
@pytest.mark.e2e
def test_fetch_real_data(): ...
```

运行方式:
```bash
pytest                          # 运行全部
pytest -m unit                  # 只运行单元测试
pytest -m "not e2e"             # 跳过端到端测试
pytest --cov=src --cov-report=html  # 生成覆盖率报告
```

---

## 6. 自动化

### 6.1 Git Hooks (pre-commit)

提交前自动执行，任一失败则拒绝提交:

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: ruff-check
        name: 代码规范检查
        entry: ruff check src/ tests/
        language: system
        pass_filenames: false

      - id: ruff-format
        name: 代码格式化
        entry: ruff format --check src/ tests/
        language: system
        pass_filenames: false

      - id: type-check
        name: 类型检查
        entry: mypy src/ --ignore-missing-imports
        language: system
        pass_filenames: false

      - id: unit-test
        name: 单元测试
        entry: pytest tests/ -m unit --tb=short -q
        language: system
        pass_filenames: false
```

### 6.2 Makefile 统一入口

```makefile
.PHONY: install lint format test test-unit test-integration check clean

install:
	pip install -e ".[dev]"

lint:
	ruff check src/ tests/
	mypy src/ --ignore-missing-imports

format:
	ruff format src/ tests/

test:
	pytest tests/ -v

test-unit:
	pytest tests/ -m unit -v

test-integration:
	pytest tests/ -m integration -v

check: lint test
	@echo "=== 全部检查通过 ==="

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .mypy_cache htmlcov .coverage
```

**开发循环**:
```bash
make check      # 提交前跑一遍，确保通过
git commit ...  # pre-commit hooks再跑一遍
```

### 6.3 定时任务(后续扩展)

```bash
# crontab -e

# 每日18:00拉取当日行情数据
0 18 * * 1-5 cd /path/to/quant_v1 && python scripts/fetch_data.py --date today

# 每日18:30拉取当日资讯
30 18 * * 1-5 cd /path/to/quant_v1 && python scripts/fetch_news.py --date today

# 每日19:00生成每日报告
0 19 * * 1-5 cd /path/to/quant_v1 && python scripts/daily_report.py --date today

# 每周日20:00运行策略回测
0 20 * * 0 cd /path/to/quant_v1 && python scripts/run_backtest.py --weekly
```

### 6.4 CI/CD (后续扩展)

```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -e ".[dev]"
      - run: make check
```

---

## 7. 性能规则

| 场景 | 规则 |
|------|------|
| 数据库查询 | 必须走索引，禁止全表扫描 |
| 批量写入 | 必须用事务包裹，禁止逐行INSERT |
| DataFrame操作 | 优先用向量化操作，禁止逐行apply |
| 数据采集 | 必须有请求间隔(≥1秒)，禁止并发轰炸 |
| 内存使用 | 单次加载数据不超过1GB，大数据分批处理 |
| 回测 | 按需加载数据，不一次性加载全量历史 |

**批量写入示例**:
```python
# 错误: 逐行写入
for _, row in df.iterrows():
    cursor.execute("INSERT INTO ...", row)

# 正确: 批量写入
df.to_sql("daily_bars", conn, if_exists="append", index=False, method="multi")
```

---

## 8. 配置管理

```python
# src/utils/config.py
import yaml
from pathlib import Path

_config = None

def load_config(config_path: str = "config/settings.yaml") -> dict:
    """加载配置文件，全局单例"""
    global _config
    if _config is None:
        with open(config_path, "r", encoding="utf-8") as f:
            _config = yaml.safe_load(f)
    return _config

def get(key: str, default=None):
    """获取配置项，支持点号分隔: get("database.path")"""
    config = load_config()
    keys = key.split(".")
    for k in keys:
        if isinstance(config, dict):
            config = config.get(k)
        else:
            return default
    return config if config is not None else default
```

**规则**:
- 所有可变配置必须在`config/settings.yaml`中，禁止硬编码
- 代码中通过`get("database.path")`读取，不直接读文件
- 敏感信息(API key等)用环境变量，不写入配置文件

---

## 9. 速查表

### 启动新模块

1. 在`docs/`编写模块设计文档(用文档模板)
2. 在`src/`创建模块目录和`__init__.py`
3. 在`tests/`创建镜像测试目录
4. 设计评审通过后开始编码
5. 完成后`make check`通过再提交

### 提交代码

1. `make format` - 格式化
2. `make check` - lint + 测试
3. `git add` 具体文件(不用`add -A`)
4. `git commit -m "feat(模块): 描述"`
5. pre-commit hooks自动再跑一遍

### 新增依赖

1. 添加到`pyproject.toml`的dependencies
2. 运行`pip install -e ".[dev]"`
3. 提交`pyproject.toml`和`pyproject.lock`(如有)
