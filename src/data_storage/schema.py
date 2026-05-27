"""数据库表结构定义"""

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

ALL_TABLES = [DAILY_BARS_TABLE, STOCK_INFO_TABLE, FETCH_LOG_TABLE]
ALL_INDEXES = DAILY_BARS_INDEXES
