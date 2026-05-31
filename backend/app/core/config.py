import os
from pathlib import Path

# Project root
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Data directory
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Exchange config
EXCHANGE_CONFIG = {
    "okx": {
        "name": "okx",
        "key": os.getenv("OKX_API_KEY", ""),
        "secret": os.getenv("OKX_SECRET", ""),
        "passphrase": os.getenv("OKX_PASSPHRASE", ""),
    },
    "binance": {
        "name": "binance",
        "key": os.getenv("BINANCE_API_KEY", ""),
        "secret": os.getenv("BINANCE_SECRET", ""),
    },
}

# Default pairs
DEFAULT_PAIRS = [
    "BTC/USDT",
    "ETH/USDT",
    "SOL/USDT",
    "DOGE/USDT",
    "XRP/USDT",
]

# Simulated trading config
SIMULATION_CONFIG = {
    "initial_capital": 10000.0,
    "fee_rate": 0.0005,  # 0.05% - realistic for VIP/high-volume accounts
    "slippage": 0.0002,  # 0.02%
}
