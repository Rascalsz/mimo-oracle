const API_BASE = window.location.hostname === "localhost"
    ? "http://localhost:8000/api"
    : "/api";

// Tab navigation
document.querySelectorAll(".nav-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-content").forEach(t => t.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(btn.dataset.tab).classList.add("active");

        if (btn.dataset.tab === "anomalies") loadAnomalies();
        if (btn.dataset.tab === "stats") loadStats();
    });
});

// Dashboard — Load feed data
async function loadFeeds(pair) {
    try {
        const res = await fetch(`${API_BASE}/feeds/${encodeURIComponent(pair)}`);
        const data = await res.json();
        renderFeeds(data);
    } catch (err) {
        console.error("Failed to load feeds:", err);
    }
}

function renderFeeds(data) {
    const grid = document.getElementById("feeds-grid");
    grid.innerHTML = data.feeds.map(f => `
        <div class="feed-card">
            <div class="feed-header">
                <span class="oracle-name">${f.oracle}</span>
                <span class="badge ${f.status}">${f.status}</span>
            </div>
            <div class="feed-price">$${f.price.toLocaleString()}</div>
            <div class="feed-meta">
                <span>Chain: ${f.chain}</span>
                <span>Confidence: ${(f.confidence * 100).toFixed(2)}%</span>
                <span>Deviation: ${f.deviation_pct.toFixed(3)}%</span>
                <span>Updated: ${formatTimeAgo(f.last_update)}</span>
            </div>
        </div>
    `).join("");

    // Anomalies summary
    const summaryEl = document.getElementById("anomalies-summary");
    if (data.anomalies && data.anomalies.length > 0) {
        summaryEl.innerHTML = `<h3 style="margin-bottom:12px;">⚠️ ${data.anomalies.length} Anomalies Detected</h3>` +
            data.anomalies.map(a => `
                <div class="anomaly-card">
                    <div class="anomaly-header">
                        <h3>${a.pair} — ${a.oracle}</h3>
                        <span class="badge ${a.severity}">${a.severity}</span>
                    </div>
                    <div class="anomaly-details">
                        <div class="detail-row">
                            <span class="label">Chain:</span>
                            <span class="value">${a.chain}</span>
                        </div>
                        <div class="detail-row">
                            <span class="label">Deviation:</span>
                            <span class="value" style="color:var(--danger)">${a.deviation_pct.toFixed(3)}%</span>
                        </div>
                        <div class="detail-row">
                            <span class="label">Expected:</span>
                            <span class="value">$${a.expected_price.toLocaleString()}</span>
                        </div>
                        <div class="detail-row">
                            <span class="label">Observed:</span>
                            <span class="value">$${a.observed_price.toLocaleString()}</span>
                        </div>
                        <div style="margin-top:8px;font-size:12px;color:var(--text-secondary);">${a.description}</div>
                    </div>
                </div>
            `).join("");
    } else {
        summaryEl.innerHTML = '<p style="color:var(--success);text-align:center;padding:20px;">✅ No anomalies detected</p>';
    }
}

// Analysis button
document.getElementById("analyze-btn").addEventListener("click", async () => {
    const btn = document.getElementById("analyze-btn");
    const pair = document.getElementById("pair-select").value;
    const chain = document.getElementById("chain-select").value;

    btn.disabled = true;
    btn.innerHTML = '<span class="loading"></span> Analyzing (5 agents)...';

    try {
        // First load mock feeds immediately
        await loadFeeds(pair);

        // Show results card
        document.getElementById("results-card").classList.remove("hidden");

        // Then do the deep analysis if checked
        if (document.getElementById("deep-analysis").checked) {
            try {
                const analyzeRes = await fetch(`${API_BASE}/feeds/${encodeURIComponent(pair)}`);
                const feedData = await analyzeRes.json();

                // Re-render with updated data
                renderFeeds(feedData);
            } catch (e) {
                console.error("Deep analysis failed:", e);
            }
        }
    } catch (err) {
        console.error(err);
        alert("Analysis failed. Check console for details.");
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<span class="btn-icon">🔍</span> Run Analysis';
    }
});

// Load anomalies
async function loadAnomalies() {
    const container = document.getElementById("anomalies-list");
    container.innerHTML = '<div class="anomaly-empty">Loading anomalies...</div>';

    try {
        const res = await fetch(`${API_BASE}/anomalies`);
        const data = await res.json();

        if (data.anomalies.length === 0) {
            container.innerHTML = '<div class="anomaly-empty">✅ No active anomalies</div>';
            return;
        }

        container.innerHTML = data.anomalies.map(a => `
            <div class="anomaly-card">
                <div class="anomaly-header">
                    <h3>${a.pair} — ${a.oracle} (${a.chain})</h3>
                    <span class="badge ${a.severity}">${a.severity}</span>
                </div>
                <div class="anomaly-details">
                    <div class="detail-row">
                        <span class="label">Anomaly ID:</span>
                        <span class="value">${a.id}</span>
                    </div>
                    <div class="detail-row">
                        <span class="label">Deviation:</span>
                        <span class="value" style="color:var(--danger)">${a.deviation_pct.toFixed(3)}%</span>
                    </div>
                    <div class="detail-row">
                        <span class="label">Expected Price:</span>
                        <span class="value">$${a.expected_price.toLocaleString()}</span>
                    </div>
                    <div class="detail-row">
                        <span class="label">Observed Price:</span>
                        <span class="value">$${a.observed_price.toLocaleString()}</span>
                    </div>
                    <div class="detail-row">
                        <span class="label">Detected:</span>
                        <span class="value">${new Date(a.timestamp * 1000).toLocaleString()}</span>
                    </div>
                    <div style="margin-top:8px;">${a.description}</div>
                    <div style="margin-top:8px;font-size:12px;color:var(--text-secondary);">Agent findings: ${a.agent_findings}</div>
                </div>
            </div>
        `).join("");
    } catch (err) {
        container.innerHTML = '<div class="anomaly-empty">Failed to load anomalies</div>';
    }
}

// Compare feeds
document.getElementById("compare-btn").addEventListener("click", async () => {
    const btn = document.getElementById("compare-btn");
    const pair = document.getElementById("compare-pair").value;
    const chains = Array.from(document.querySelectorAll(".chain-checkboxes input:checked")).map(c => c.value);

    btn.disabled = true;
    btn.innerHTML = '<span class="loading"></span> Comparing...';

    try {
        const res = await fetch(`${API_BASE}/compare`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ pair, chains }),
        });
        const data = await res.json();
        const results = document.getElementById("compare-results");
        results.classList.remove("hidden");
        document.getElementById("compare-report").textContent = data.comparison;
    } catch (err) {
        console.error(err);
        alert("Comparison failed.");
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<span class="btn-icon">⚡</span> Compare Feeds';
    }
});

// Stats
async function loadStats() {
    try {
        const res = await fetch(`${API_BASE}/stats`);
        const data = await res.json();
        document.getElementById("stat-today").textContent = data.today_total.toLocaleString();
        document.getElementById("stat-remaining").textContent = data.remaining.toLocaleString();
        document.getElementById("stat-util").textContent = data.utilization_pct + "%";
        document.getElementById("footer-tokens").textContent = data.today_total.toLocaleString();

        // Agent breakdown
        const breakdown = document.getElementById("agent-breakdown");
        const agents = data.by_agent;
        if (Object.keys(agents).length > 0) {
            breakdown.innerHTML = '<h3 style="margin-bottom:12px;">Agent Breakdown</h3>' +
                Object.entries(agents).map(([name, tokens]) => `
                    <div style="display:flex;justify-content:space-between;padding:8px 12px;background:var(--bg-secondary);border-radius:6px;margin-bottom:6px;">
                        <span style="font-size:14px;">${name}</span>
                        <span style="color:var(--accent);font-weight:600;">${tokens.toLocaleString()} tokens</span>
                    </div>
                `).join("");
        }
    } catch (err) {
        console.error("Failed to load stats:", err);
    }
}

function updateFooterTokens() {
    loadStats();
}

function formatTimeAgo(timestamp) {
    const seconds = Math.floor(Date.now() / 1000 - timestamp);
    if (seconds < 60) return seconds + "s ago";
    if (seconds < 3600) return Math.floor(seconds / 60) + "m ago";
    return Math.floor(seconds / 3600) + "h ago";
}

// Init
loadFeeds("ETH/USD");
loadStats();
setInterval(loadStats, 30000);
