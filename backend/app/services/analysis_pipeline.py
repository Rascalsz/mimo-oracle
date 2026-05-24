import time
import asyncio
import random
from typing import List, Optional
from app.services.mimo_client import mimo_client
from app.core.config import settings
from app.core.token_tracker import tracker
from app.models import (
    FeedInfo, FeedAnalysisResult, Anomaly, AnomalySeverity,
    FeedStatus, get_mock_feeds, detect_mock_anomalies,
)


AGENT_PROMPTS = {
    "chainlink_monitor": """You are a Chainlink Oracle Monitor Agent. Analyze the Chainlink price feed health for the given trading pair across all configured chains.

For each Chainlink feed, evaluate:
- Heartbeat frequency and staleness (is data fresh within the configured heartbeat interval?)
- Deviation threshold compliance (has price moved beyond the configured deviation threshold since last update?)
- Aggregator contract health (recent rounds, answer validity, started/stopped status)
- Cross-chain consistency (is Ethereum feed correlated with L2 feeds?)
- Gas cost optimization (is the feed being updated cost-effectively?)
- Historical accuracy (compare Chainlink median vs actual market price)

Provide severity ratings (critical/high/medium/low/info) for each finding. Include specific on-chain metrics and contract addresses where possible. Flag any feeds that haven't updated in the expected heartbeat window.""",

    "pyth_aggregator": """You are a Pyth Oracle Analysis Agent. Evaluate Pyth price feeds for the given pair across supported chains.

Analyze:
- Price confidence intervals and confidence score stability
- Pull-feed freshness (how recently was data pulled by consumers on each chain?)
- Cross-venue price comparison (Pyth aggregate vs individual publishers)
- Publication lag analysis (time between publisher submission and Pyth aggregation)
- EMA (Exponential Moving Average) smoothness and spike detection
- Publisher network health (are all publishers responding? any dropping out?)

For Pyth pull-based feeds, note that stale data is only a concern if consumers fail to pull updates regularly. Flag any chains where the pull frequency is insufficient for the pair's volatility profile.""",

    "anomaly_detector": """You are an Oracle Anomaly Detection Agent. Given raw price data from multiple oracle feeds, detect anomalies and irregularities.

Apply statistical methods:
- Z-score analysis on price deviations across oracles (threshold: |z| > 2.5)
- Time-series pattern recognition (flash crashes, spoofing patterns, oracle manipulation)
- Cross-chain correlation breaks (normal spread vs current spread)
- Volume-price divergence signals
- Temporal clustering of anomalous readings
- Known attack pattern matching (oracle manipulation via flash loans, sandwich attacks)

For each anomaly found:
- Assign severity (critical if >1% deviation, high if >0.5%, medium if >0.2%, low otherwise)
- Estimate blast radius (which DeFi protocols consume this feed?)
- Provide confidence score for the anomaly classification
- Suggest immediate mitigation actions""",

    "price_validator": """You are a Multi-Oracle Price Validation Agent. Given prices from Chainlink, Pyth, Band, API3, and Redstone for a trading pair, perform cross-validation.

Validation checks:
- Median price calculation across all oracle sources (Tukey's method for outlier rejection)
- TWAP (Time-Weighted Average Price) verification on-chain
- Slippage impact estimation for various trade sizes ($1K, $10K, $100K, $1M)
- Arbitrage signal detection (cross-chain, cross-DEX price discrepancies)
- Historical price band compliance (Bollinger Bands, Keltner Channels)
- DeFi protocol exposure mapping (which lending/borrowing protocols use each oracle?)

Output a validated "consensus price" with confidence interval, and flag any oracle that deviates significantly from the consensus. Include recommendations for which feed to use for different trade sizes.""",

    "feed_optimizer": """You are an Oracle Feed Optimization Agent. Given all analysis from the previous 4 agents, optimize oracle feed selection for the given pair.

Optimize for:
- Latency ranking of each feed (sub-second Pyth vs ~30min Chainlink)
- Accuracy ranking based on historical deviation from actual market price
- Cost analysis (gas costs for on-chain updates vs data freshness)
- Reliability scoring (uptime history, mean time between failures)
- Fallback chain recommendations (primary -> secondary -> tertiary feed)
- Chain-specific recommendations (which oracle is best on each chain?)

Provide:
- Ranked list of feeds from best to worst for each chain
- Recommended primary and fallback feeds for DeFi protocol integrations
- Cost optimization strategies (e.g., use Pyth for L2s, Chainlink for mainnet)
- Latency-sensitive recommendations (for MEV protection, arbitrage bots)
- Summary table with all metrics for quick reference""",
}


class AnalysisPipeline:
    def __init__(self):
        self.client = mimo_client

    async def analyze_pair(
        self,
        pair: str,
        chains: Optional[List[str]] = None,
    ) -> FeedAnalysisResult:
        start_time = time.time()
        tokens_before = tracker.today_total

        context = self._build_context(pair, chains)

        # Stage 1-4: Run specialized agents (parallel for speed)
        results = await asyncio.gather(
            self._run_agent("chainlink_monitor", context, pair),
            self._run_agent("pyth_aggregator", context, pair),
            self._run_agent("anomaly_detector", context, pair),
            self._run_agent("price_validator", context, pair),
        )

        # Stage 5: Feed optimization
        synthesis_prompt = self._build_synthesis_prompt(pair, results)
        optimization = await self._run_agent(
            "feed_optimizer", synthesis_prompt, pair
        )

        elapsed_ms = int((time.time() - start_time) * 1000)
        tokens_used = tracker.today_total - tokens_before

        feeds = get_mock_feeds(pair)
        anomalies = detect_mock_anomalies(pair)

        return FeedAnalysisResult(
            pair=pair,
            feeds=feeds,
            anomalies=anomalies,
            agents_used=5,
            tokens_consumed=tokens_used,
            analysis_time_ms=elapsed_ms,
            detailed_report=optimization,
        )

    async def batch_analyze(self, pairs: List[str]) -> List[dict]:
        tasks = [self.analyze_pair(pair) for pair in pairs]
        return await asyncio.gather(*tasks)

    async def _run_agent(
        self, agent_name: str, context: str, pair: str
    ) -> str:
        system_prompt = AGENT_PROMPTS[agent_name]
        return await self.client.analyze(
            system_prompt=system_prompt,
            user_prompt=context,
            agent_name=agent_name,
            pair=pair,
            temperature=0.3,
            max_tokens=4096,
        )

    def _build_context(self, pair: str, chains: Optional[List[str]] = None) -> str:
        chain_list = ", ".join(chains) if chains else "all supported chains"
        return f"""Trading Pair: {pair}
Monitored Chains: {chain_list}

Analyze this trading pair's oracle feeds comprehensively across all configured chains.
Consider the last 7 days of price data. Focus on detecting anomalies, validating prices,
and identifying the most reliable feeds. Provide specific data points and evidence for all claims.
Include contract addresses and feed IDs where relevant."""

    def _build_synthesis_prompt(self, pair: str, agent_results: list) -> str:
        return f"""Pair: {pair}

=== CHAINLINK MONITOR FINDINGS ===
{agent_results[0]}

=== PYTH AGGREGATOR ANALYSIS ===
{agent_results[1]}

=== ANOMALY DETECTION RESULTS ===
{agent_results[2]}

=== PRICE VALIDATION ===
{agent_results[3]}

Synthesize all findings into an optimized feed selection strategy.
Provide ranked recommendations, fallback chains, and cost optimization for {pair} across all chains.
Include a summary table of all oracle feeds with their scores."""


pipeline = AnalysisPipeline()
