import time
import asyncio
import random
from typing import List, Optional
from pydantic import BaseModel
from enum import Enum


class AnomalySeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class FeedStatus(str, Enum):
    HEALTHY = "healthy"
    STALE = "stale"
    DEVIATED = "deviated"
    OFFLINE = "offline"


class FeedInfo(BaseModel):
    pair: str
    chain: str
    oracle: str
    price: float
    confidence: float
    last_update: float
    status: FeedStatus
    deviation_pct: float = 0.0


class Anomaly(BaseModel):
    id: str
    pair: str
    oracle: str
    chain: str
    severity: AnomalySeverity
    deviation_pct: float
    expected_price: float
    observed_price: float
    timestamp: float
    description: str
    agent_findings: str


class ValidateRequest(BaseModel):
    pair: str
    oracle: str
    price: float
    chain: str = "ethereum"


class CompareRequest(BaseModel):
    pair: str
    chains: List[str] = ["ethereum", "arbitrum", "polygon"]


class FeedAnalysisResult(BaseModel):
    pair: str
    feeds: List[FeedInfo]
    anomalies: List[Anomaly]
    agents_used: int
    tokens_consumed: int
    analysis_time_ms: int
    detailed_report: str


# Mock oracle feeds for demo
MOCK_FEEDS = {
    "ETH/USD": {
        "ethereum": {"chainlink": 2450.12, "pyth": 2451.30, "band": 2449.80},
        "arbitrum": {"chainlink": 2450.50, "pyth": 2451.10, "api3": 2448.90},
        "polygon": {"chainlink": 2449.90, "redstone": 2450.70},
        "solana": {"pyth": 2451.50},
    },
    "BTC/USD": {
        "ethereum": {"chainlink": 67250.00, "pyth": 67245.50, "band": 67248.30},
        "arbitrum": {"chainlink": 67251.20, "pyth": 67247.80},
        "polygon": {"chainlink": 67249.10, "redstone": 67252.40},
        "solana": {"pyth": 67246.90},
    },
    "SOL/USD": {
        "ethereum": {"pyth": 142.30},
        "solana": {"pyth": 142.45, "chainlink": 142.20},
        "arbitrum": {"pyth": 142.35, "api3": 141.80},
    },
    "AVAX/USD": {
        "avalanche": {"chainlink": 25.80, "pyth": 25.75, "redstone": 25.82},
        "ethereum": {"chainlink": 25.78, "pyth": 25.73},
    },
    "LINK/USD": {
        "ethereum": {"chainlink": 14.50, "pyth": 14.48, "band": 14.52},
        "arbitrum": {"chainlink": 14.49, "pyth": 14.51},
        "solana": {"pyth": 14.47},
    },
}

MOCK_ORACLE_ADDRESSES = {
    "ethereum": {
        "chainlink": "0x1234...5678",
        "pyth": "0x4352...8765",
        "band": "0x9876...5432",
    },
    "arbitrum": {
        "chainlink": "0xabcd...ef01",
    },
}


def get_mock_feeds(pair: Optional[str] = None) -> List[FeedInfo]:
    """Generate mock feed data with slight random variations."""
    feeds = []
    pairs_to_fetch = [pair] if pair else list(MOCK_FEEDS.keys())

    for p in pairs_to_fetch:
        if p not in MOCK_FEEDS:
            continue
        for chain, oracles in MOCK_FEEDS[p].items():
            for oracle, base_price in oracles.items():
                variation = random.uniform(-0.005, 0.005)
                price = round(base_price * (1 + variation), 2)
                dev = abs(variation) * 100
                status = FeedStatus.HEALTHY
                if dev > 0.4:
                    status = FeedStatus.DEVIATED
                if random.random() < 0.03:
                    status = FeedStatus.STALE
                feeds.append(FeedInfo(
                    pair=p,
                    chain=chain,
                    oracle=oracle,
                    price=price,
                    confidence=round(random.uniform(0.95, 1.0), 4),
                    last_update=time.time() - random.randint(1, 300),
                    status=status,
                    deviation_pct=round(dev, 3),
                ))

    return feeds


def detect_mock_anomalies(pair: Optional[str] = None) -> List[Anomaly]:
    """Generate mock anomaly data."""
    anomalies = []
    pairs_to_check = [pair] if pair else list(MOCK_FEEDS.keys())

    for p in pairs_to_check:
        if p not in MOCK_FEEDS:
            continue
        for chain, oracles in MOCK_FEEDS[p].items():
            oracle_names = list(oracles.keys())
            if len(oracle_names) >= 2:
                prices = []
                for o in oracle_names:
                    base = oracles[o]
                    prices.append(round(base * random.uniform(0.995, 1.005), 2))
                max_price = max(prices)
                min_price = min(prices)
                if max_price > 0:
                    dev = (max_price - min_price) / max_price * 100
                    if dev > 0.2:
                        anomalies.append(Anomaly(
                            id=f"ANM-{random.randint(10000, 99999)}",
                            pair=p,
                            oracle=oracle_names[0],
                            chain=chain,
                            severity=AnomalySeverity.HIGH if dev > 0.5 else AnomalySeverity.MEDIUM,
                            deviation_pct=round(dev, 3),
                            expected_price=max_price,
                            observed_price=min_price,
                            timestamp=time.time() - random.randint(60, 3600),
                            description=f"Price divergence of {dev:.2f}% detected between {oracle_names[0]} and {oracle_names[-1]} on {chain}",
                            agent_findings=f"Chainlink Monitor: Heartbeat normal. Pyth Aggregator: Confidence 99.2%. Anomaly Detector: {dev:.2f}% deviation exceeds threshold.",
                        ))

    return anomalies
