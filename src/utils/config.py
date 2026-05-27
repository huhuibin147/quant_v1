"""全局配置管理"""

from pathlib import Path

import yaml

_config = None


def load_config(config_path: str = "config/settings.yaml") -> dict:
    """加载配置文件，全局单例

    Args:
        config_path: 配置文件路径

    Returns:
        dict: 配置字典
    """
    global _config
    if _config is None:
        path = Path(config_path)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                _config = yaml.safe_load(f) or {}
        else:
            _config = {}
    return _config


def get(key: str, default=None):
    """获取配置项，支持点号分隔

    Args:
        key: 配置键，如 "database.path"
        default: 默认值

    Returns:
        配置值
    """
    config = load_config()
    keys = key.split(".")
    for k in keys:
        if isinstance(config, dict):
            config = config.get(k)
        else:
            return default
    return config if config is not None else default


def reset() -> None:
    """重置配置缓存(用于测试)"""
    global _config
    _config = None
