import re
from typing import Optional


def validate_address(address: str) -> bool:
    """Validate Ethereum-style address."""
    return bool(re.match(r"^0x[a-fA-F0-9]{40}$", address))


def validate_pair(pair: str) -> bool:
    """Validate trading pair format (e.g., ETH/USD)."""
    return bool(re.match(r"^[A-Z]{2,10}/[A-Z]{2,10}$", pair.upper()))


def validate_chain(chain: str) -> bool:
    """Validate chain name."""
    valid_chains = {
        "ethereum", "arbitrum", "optimism", "polygon", "base",
        "avalanche", "binance", "solana", "fantom", "bsc",
    }
    return chain.lower() in valid_chains


def normalize_pair(pair: str) -> str:
    """Normalize trading pair format."""
    pair = pair.upper().strip()
    pair = pair.replace("-", "/")
    if "/" not in pair:
        # Try common mappings
        pair_map = {
            "ETHUSD": "ETH/USD",
            "BTCUSD": "BTC/USD",
            "SOLUSD": "SOL/USD",
        }
        pair = pair_map.get(pair, pair)
    return pair


def normalize_chain(chain: str) -> str:
    """Normalize chain name."""
    chain_map = {
        "eth": "ethereum",
        "bsc": "binance",
        "bnb": "binance",
        "arb": "arbitrum",
        "op": "optimism",
        "poly": "polygon",
        "avax": "avalanche",
        "ftm": "fantom",
        "base": "base",
        "sol": "solana",
    }
    return chain_map.get(chain.lower(), chain.lower())


def estimate_tokens(text: str) -> int:
    """Rough token count estimation."""
    return len(text) // 4


def calculate_deviation(expected: float, observed: float) -> float:
    """Calculate percentage deviation between expected and observed prices."""
    if expected == 0:
        return 0.0
    return abs(observed - expected) / expected * 100
