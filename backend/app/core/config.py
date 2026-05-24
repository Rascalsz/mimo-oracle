import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    MIMO_API_KEY: str = os.getenv("MIMO_API_KEY", "")
    MIMO_BASE_URL: str = os.getenv("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1")
    MIMO_MODEL: str = os.getenv("MIMO_MODEL", "mimo-v2.5-pro")
    MAX_DAILY_TOKENS: int = int(os.getenv("MAX_DAILY_TOKENS", "6000000"))
    CHAINLINK_RPC: str = os.getenv("CHAINLINK_RPC", "")
    PYTH_ENDPOINT: str = os.getenv("PYTH_ENDPOINT", "https://hermes.pyth.network/v2")
    BAND_ENDPOINT: str = os.getenv("BAND_ENDPOINT", "https://laozi1.bandchain.org/data/v1")
    API3_ENDPOINT: str = os.getenv("API3_ENDPOINT", "https://api.api3.org")
    ANOMALY_THRESHOLD: float = float(os.getenv("ANOMALY_THRESHOLD", "0.3"))
    FEED_STALENESS_LIMIT: int = int(os.getenv("FEED_STALENESS_LIMIT", "3600"))
    MAX_CONCURRENT_AGENTS: int = 5
    MONITORING_INTERVAL: int = 300  # 5 minutes
    CONTEXT_WINDOW_DAYS: int = 7
    SUPPORTED_CHAINS: list = [
        "ethereum", "arbitrum", "optimism", "polygon", "base",
        "avalanche", "binance", "solana", "fantom", "avalanche"
    ]


settings = Settings()
