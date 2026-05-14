import duckdb
from datetime import date


def analyze(zone_id: str, conn: duckdb.DuckDBPyConnection, current_dwell: float = 0) -> dict:
    hist = conn.execute("""
        SELECT
            AVG(avg_dwell_seconds) as avg_dwell,
            AVG(conversion_rate) as avg_conv,
            SUM(transactions) as total_txns,
            SUM(revenue) as total_rev
        FROM zone_performance
        WHERE zone_id = ?
    """, [zone_id]).fetchone()

    hist_avg_dwell = round(hist[0], 1) if hist[0] else 0
    hist_avg_conv = round(hist[1], 2) if hist[1] else 0

    today = date.today().isoformat()
    today_stats = conn.execute("""
        SELECT
            AVG(avg_dwell_seconds) as avg_dwell,
            AVG(conversion_rate) as avg_conv,
            SUM(transactions) as total_txns,
            SUM(revenue) as total_rev
        FROM zone_performance
        WHERE zone_id = ? AND date = ?
    """, [zone_id, today]).fetchone()

    today_dwell = round(today_stats[0], 1) if today_stats and today_stats[0] else current_dwell
    today_conv = round(today_stats[1], 2) if today_stats and today_stats[1] else 0

    dwell_pct = 0
    if hist_avg_dwell > 0:
        dwell_pct = round((current_dwell - hist_avg_dwell) / hist_avg_dwell * 100, 1)

    dwell_trend = f"{abs(dwell_pct)}% {'above' if dwell_pct >= 0 else 'below'} 7-day average"

    recent_incidents = conn.execute("""
        SELECT date_trunc('day', timestamp)::DATE as day, incident_type, COUNT(*) as cnt
        FROM incidents
        WHERE zone_id = ?
        GROUP BY day, incident_type
        ORDER BY day DESC
        LIMIT 10
    """, [zone_id]).fetchall()

    incidents_list = [{
        "date": str(r[0]), "type": r[1], "count": r[2]
    } for r in recent_incidents]

    conv_delta = round(today_conv - hist_avg_conv, 2) if hist_avg_conv else 0

    patterns = []
    if dwell_pct > 15 and conv_delta < 0:
        patterns.append("increasing dwell with declining conversion — browse-and-abandon pattern")
    if any(i["type"] == "stockout_detected" for i in incidents_list):
        patterns.append("recent stockout incidents in this zone")
    if any(i["type"] == "long_dwell_no_assist" for i in incidents_list):
        patterns.append("history of unassisted long-dwell customers")

    insight = None
    zone_label = conn.execute(
        "SELECT zone_label FROM zones WHERE zone_id = ?", [zone_id]
    ).fetchone()
    label = zone_label[0] if zone_label else zone_id

    if patterns:
        insight = f"{label} showing: {'; '.join(patterns)}"
    else:
        insight = f"{label} performance within normal range"

    return {
        "agent": "historical_analyzer",
        "zone_id": zone_id,
        "findings": {
            "current_dwell": current_dwell,
            "historical_avg_dwell": hist_avg_dwell,
            "dwell_trend": dwell_trend,
            "conversion_today": today_conv,
            "conversion_avg": hist_avg_conv,
            "conversion_delta": conv_delta,
            "recent_incidents": incidents_list,
        },
        "patterns": patterns,
        "insight": insight,
    }
