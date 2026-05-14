import duckdb
from datetime import datetime


def analyze(zone_id: str, conn: duckdb.DuckDBPyConnection) -> dict:
    recent = conn.execute("""
        SELECT incident_id, timestamp, incident_type, description, resolution
        FROM incidents
        WHERE zone_id = ? AND incident_type = 'suspicious_behavior'
        ORDER BY timestamp DESC
        LIMIT 20
    """, [zone_id]).fetchall()

    all_shrink_incidents = conn.execute("""
        SELECT date_trunc('day', timestamp)::DATE as day, COUNT(*) as cnt
        FROM incidents
        WHERE zone_id = ? AND incident_type = 'suspicious_behavior'
        GROUP BY day
        ORDER BY day DESC
        LIMIT 14
    """, [zone_id]).fetchall()

    hourly = conn.execute("""
        SELECT EXTRACT(HOUR FROM timestamp)::INT as hr, COUNT(*) as cnt
        FROM incidents
        WHERE zone_id = ? AND incident_type = 'suspicious_behavior'
        GROUP BY hr
        ORDER BY cnt DESC
        LIMIT 5
    """, [zone_id]).fetchall()

    shelf_hotspots = conn.execute("""
        SELECT i.shelf_position, COUNT(inc.incident_id) as incident_count,
               SUM(i.price * i.shrink_rate * i.units_sold_7d) as estimated_loss
        FROM inventory i
        LEFT JOIN incidents inc ON inc.zone_id = i.zone_id
            AND inc.incident_type = 'suspicious_behavior'
        WHERE i.zone_id = ?
        GROUP BY i.shelf_position
        ORDER BY incident_count DESC
        LIMIT 5
    """, [zone_id]).fetchall()

    total_incidents = len(recent)

    now = datetime.now()
    current_hour = now.hour
    peak_hours = [(r[0], r[1]) for r in hourly] if hourly else []
    is_peak = any(h == current_hour for h, _ in peak_hours[:2])

    daily_counts = [r[1] for r in all_shrink_incidents]
    avg_daily = round(sum(daily_counts) / len(daily_counts), 1) if daily_counts else 0
    trend = "stable"
    if len(daily_counts) >= 3:
        recent_avg = sum(daily_counts[:3]) / 3
        older_avg = sum(daily_counts[3:6]) / 3 if len(daily_counts) >= 6 else recent_avg
        if recent_avg > older_avg * 1.3:
            trend = "increasing"
        elif recent_avg < older_avg * 0.7:
            trend = "decreasing"

    patterns = []
    if peak_hours:
        peak_str = ", ".join(f"{int(h)}:00" for h, _ in peak_hours[:2])
        patterns.append(f"Peak incident hours: {peak_str}")
    if trend == "increasing":
        patterns.append("Incident frequency is increasing over the past week")
    if total_incidents >= 3:
        patterns.append(f"{total_incidents} incidents in this zone recently — recurring hotspot")

    shelf_data = [{
        "shelf_position": r[0],
        "incident_count": r[1],
        "estimated_loss": round(r[2], 2) if r[2] else 0,
    } for r in shelf_hotspots] if shelf_hotspots else []

    insight = None
    if patterns:
        insight = f"{zone_id}: {'; '.join(patterns)}"
    else:
        insight = f"No established pattern for {zone_id} — first or rare incident"

    return {
        "agent": "pattern_agent",
        "zone_id": zone_id,
        "findings": {
            "total_recent_incidents": total_incidents,
            "avg_daily_incidents": avg_daily,
            "trend": trend,
            "peak_hours": peak_hours,
            "is_current_peak": is_peak,
            "shelf_hotspots": shelf_data,
            "daily_history": [{"date": str(r[0]), "count": r[1]} for r in all_shrink_incidents],
        },
        "patterns": patterns,
        "insight": insight,
    }
