from fastapi import APIRouter, HTTPException, Query
from app.models import (
    ValidateRequest, CompareRequest, FeedAnalysisResult,
    get_mock_feeds, detect_mock_anomalies, MOCK_FEEDS,
)
from app.services.analysis_pipeline import pipeline
from app.services.mimo_client import mimo_client
from app.core.token_tracker import tracker
from app.core.config import settings

router = APIRouter(prefix="/api")


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "MiMo Oracle",
        "version": "1.0.0",
        "budget_remaining": tracker.remaining_budget,
    }


@router.get("/feeds")
async def list_feeds(pair: str = Query(None, description="Filter by trading pair")):
    """List all monitored oracle feeds."""
    feeds = get_mock_feeds(pair)
    return {
        "feeds": [f.model_dump() for f in feeds],
        "total": len(feeds),
        "supported_pairs": list(MOCK_FEEDS.keys()),
        "supported_chains": list(settings.SUPPORTED_CHAINS),
    }


@router.get("/feeds/{pair}")
async def get_feed(pair: str):
    """Get detailed feed information for a specific trading pair."""
    pair_upper = pair.upper().replace("-", "/")
    if pair_upper not in MOCK_FEEDS:
        raise HTTPException(404, f"Pair '{pair_upper}' not found. Available: {list(MOCK_FEEDS.keys())}")

    feeds = get_mock_feeds(pair_upper)
    anomalies = detect_mock_anomalies(pair_upper)

    # Calculate consensus price
    prices = [f.price for f in feeds]
    consensus = sum(prices) / len(prices) if prices else 0

    return {
        "pair": pair_upper,
        "consensus_price": round(consensus, 2),
        "feeds": [f.model_dump() for f in feeds],
        "anomalies": [a.model_dump() for a in anomalies],
        "feed_count": len(feeds),
        "anomaly_count": len(anomalies),
    }


@router.get("/anomalies")
async def list_anomalies(pair: str = Query(None, description="Filter by pair")):
    """List all detected anomalies across oracle feeds."""
    all_anomalies = detect_mock_anomalies(pair)
    return {
        "anomalies": [a.model_dump() for a in all_anomalies],
        "total": len(all_anomalies),
        "threshold": settings.ANOMALY_THRESHOLD,
    }


@router.get("/anomalies/{anomaly_id}")
async def get_anomaly(anomaly_id: str):
    """Get details for a specific anomaly."""
    all_anomalies = detect_mock_anomalies()
    for a in all_anomalies:
        if a.id == anomaly_id:
            return {"anomaly": a.model_dump()}
    raise HTTPException(404, f"Anomaly '{anomaly_id}' not found")


@router.post("/validate")
async def validate_price(request: ValidateRequest):
    """Validate a price against oracle feeds using AI analysis."""
    if tracker.budget_exhausted:
        raise HTTPException(429, "Daily token budget exhausted")

    pair = request.pair.upper().replace("-", "/")
    feeds = get_mock_feeds(pair)

    # Filter to requested oracle if specified
    if request.oracle:
        feeds = [f for f in feeds if f.oracle == request.oracle.lower()]

    feed_data = "\n".join([
        f"  {f.oracle} on {f.chain}: ${f.price} (confidence: {f.confidence}, status: {f.status.value})"
        for f in feeds
    ])

    system = """You are MiMo Oracle's price validation agent.
Given raw price data from oracle feeds, validate the submitted price.
Check for deviations, provide a consensus price, and flag any anomalies.
Output: validated price, confidence interval, risk assessment."""

    response = await mimo_client.analyze(
        system_prompt=system,
        user_prompt=f"Validate price ${request.price} for {pair} on {request.chain} using oracle {request.oracle}.\n\nAvailable feeds:\n{feed_data}",
        agent_name="price_validator",
        pair=pair,
        chain=request.chain,
    )

    return {
        "pair": pair,
        "oracle": request.oracle,
        "submitted_price": request.price,
        "analysis": response,
        "tokens_used": tracker.today_total,
    }


@router.post("/compare")
async def compare_feeds(request: CompareRequest):
    """Compare oracle feeds across chains for a trading pair."""
    if tracker.budget_exhausted:
        raise HTTPException(429, "Daily token budget exhausted")

    pair = request.pair.upper().replace("-", "/")
    all_feeds = get_mock_feeds(pair)

    # Filter by requested chains
    if request.chains:
        all_feeds = [f for f in all_feeds if f.chain in request.chains]

    chain_data = {}
    for f in all_feeds:
        if f.chain not in chain_data:
            chain_data[f.chain] = []
        chain_data[f.chain].append(f"  {f.oracle}: ${f.price}")

    comparison_text = "\n".join([
        f"Chain: {chain}\n" + "\n".join(prices)
        for chain, prices in chain_data.items()
    ])

    system = """You are MiMo Oracle's cross-chain comparison agent.
Compare oracle feeds for the same pair across different chains.
Identify price discrepancies, latency issues, and arbitrage opportunities.
Provide chain rankings and cross-chain anomaly detection results."""

    response = await mimo_client.analyze(
        system_prompt=system,
        user_prompt=f"Compare oracle feeds for {pair} across chains:\n\n{comparison_text}\n\nProvide cross-chain analysis, discrepancy rankings, and recommendations.",
        agent_name="cross_chain_analyzer",
        pair=pair,
    )

    return {
        "pair": pair,
        "chains_compared": list(chain_data.keys()),
        "comparison": response,
        "tokens_used": tracker.today_total,
    }


@router.get("/stats")
async def get_stats():
    """Get token usage statistics."""
    return tracker.get_stats()


@router.get("/stats/history")
async def get_history():
    """Get usage history for the past 7 days."""
    return {"history": tracker.get_history(7)}
