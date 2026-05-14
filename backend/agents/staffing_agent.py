import duckdb


def analyze(zone_id: str, conn: duckdb.DuckDBPyConnection) -> dict:
    in_zone = conn.execute("""
        SELECT associate_id, name, role, current_task, specialty_department, avg_customer_rating
        FROM associates
        WHERE current_zone = ?
    """, [zone_id]).fetchall()

    available_all = conn.execute("""
        SELECT associate_id, name, role, current_zone, specialty_department, avg_customer_rating
        FROM associates
        WHERE current_task = 'available'
        ORDER BY avg_customer_rating DESC
    """).fetchall()

    zone_info = conn.execute(
        "SELECT avg_daily_traffic FROM zones WHERE zone_id = ?", [zone_id]
    ).fetchone()
    daily_traffic = zone_info[0] if zone_info else 0

    available_in_zone = [r for r in in_zone if r[3] == "available"]
    busy_in_zone = [r for r in in_zone if r[3] != "available"]

    available_list = [{
        "id": r[0], "name": r[1], "role": r[2],
        "specialty": r[4], "rating": r[5]
    } for r in available_in_zone]

    busy_list = [{
        "id": r[0], "name": r[1], "role": r[2],
        "task": r[3], "specialty": r[4]
    } for r in busy_in_zone]

    nearby_available = [{
        "id": r[0], "name": r[1], "role": r[2],
        "current_zone": r[3], "specialty": r[4], "rating": r[5]
    } for r in available_all if r[3] != zone_id]

    avail_count = len(available_in_zone)
    ratio = f"{avail_count} available associate(s) per {daily_traffic} daily visitors"

    action = None
    dispatch_target = None
    if available_in_zone:
        best = available_in_zone[0]
        dispatch_target = {"id": best[0], "name": best[1]}
        action = f"Dispatch {best[1]} ({best[0]}) to assist browsing customer in {zone_id}"
    elif nearby_available:
        best = nearby_available[0]
        dispatch_target = {"id": best["id"], "name": best["name"]}
        action = (
            f"Dispatch {best['name']} ({best['id']}) from {best['current_zone']} "
            f"to assist in {zone_id}"
        )
    else:
        action = f"No available associates — all staff busy. Consider paging for zone {zone_id}"

    return {
        "agent": "staffing_coordinator",
        "zone_id": zone_id,
        "findings": {
            "associates_in_zone": len(in_zone),
            "available": available_list,
            "busy": busy_list,
            "nearby_available": nearby_available,
            "zone_traffic_ratio": ratio,
        },
        "dispatch_target": dispatch_target,
        "action": action,
    }
