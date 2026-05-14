import duckdb
from datetime import datetime, timezone


def analyze(event: dict, conn: duckdb.DuckDBPyConnection) -> dict:
    zone_id = event.get("zone_id", "unknown")
    person_id = event.get("person_id", -1)
    signals = event.get("signals", [])
    dwell = event.get("dwell_seconds", 0)
    posture_range = event.get("posture_ratio_range", [0, 0])
    zone_path = event.get("zone_path", [])
    frame_number = event.get("frame_number", 0)

    zone_info = conn.execute(
        "SELECT zone_label, department FROM zones WHERE zone_id = ?", [zone_id]
    ).fetchone()
    zone_label = zone_info[0] if zone_info else event.get("zone_label", zone_id)
    department = zone_info[1] if zone_info else "Unknown"

    shelf_section = conn.execute(
        "SELECT DISTINCT shelf_position FROM inventory WHERE zone_id = ? LIMIT 3", [zone_id]
    ).fetchall()
    shelf_sections = [r[0] for r in shelf_section] if shelf_section else ["Unknown"]

    signal_descriptions = []
    if "extended_dwell" in signals:
        signal_descriptions.append(f"Prolonged dwell time ({dwell:.0f}s) in product zone")
    if "posture_change" in signals:
        ratio_change = posture_range[1] - posture_range[0] if len(posture_range) == 2 else 0
        signal_descriptions.append(
            f"Significant posture change detected (h/w ratio {posture_range[0]:.2f} → {posture_range[1]:.2f}, "
            f"delta {ratio_change:.2f}) — indicates crouching or bending"
        )
    if "checkout_bypass" in signals:
        signal_descriptions.append("Subject moved from product zone toward exit without visiting checkout")

    risk_score = len(signals)
    if "checkout_bypass" in signals:
        risk_score += 1
    risk_level = "HIGH" if risk_score >= 3 else "MEDIUM" if risk_score >= 2 else "LOW"

    incident_id = f"INC-S-{frame_number:06d}-{person_id}"

    timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")

    try:
        conn.execute("""
            INSERT INTO incidents VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            incident_id,
            timestamp,
            zone_id,
            "suspicious_behavior",
            f"Person #{person_id}: {'; '.join(signal_descriptions)}",
            "pending",
            0,
        ])
    except Exception:
        pass

    return {
        "agent": "incident_analyst",
        "zone_id": zone_id,
        "incident_id": incident_id,
        "findings": {
            "person_id": person_id,
            "zone_label": zone_label,
            "department": department,
            "risk_level": risk_level,
            "signals_detected": signals,
            "signal_descriptions": signal_descriptions,
            "dwell_seconds": round(dwell, 1),
            "posture_ratio_range": posture_range,
            "zone_path": zone_path,
            "shelf_sections": shelf_sections,
            "frame_number": frame_number,
            "timestamp": timestamp,
        },
    }
