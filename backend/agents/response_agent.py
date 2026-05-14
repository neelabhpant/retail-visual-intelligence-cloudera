import duckdb


def analyze(zone_id: str, conn: duckdb.DuckDBPyConnection, risk_level: str = "MEDIUM") -> dict:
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

    available_in_zone = [r for r in in_zone if r[3] == "available"]
    busy_in_zone = [r for r in in_zone if r[3] != "available"]
    nearby = [r for r in available_all if r[3] != zone_id]

    dispatch_target = None
    dispatch_action = None

    if available_in_zone:
        best = available_in_zone[0]
        dispatch_target = {"id": best[0], "name": best[1], "role": best[2]}
        dispatch_action = (
            f"Direct {best[1]} ({best[0]}) to approach customer with service offer: "
            f"'Can I help you find anything?' — non-confrontational per store policy"
        )
    elif nearby:
        best = nearby[0]
        dispatch_target = {"id": best[0], "name": best[1], "role": best[2]}
        dispatch_action = (
            f"Dispatch {best[1]} ({best[0]}) from {best[3]} to approach customer "
            f"with service offer — non-confrontational per store policy"
        )
    else:
        dispatch_action = "No available associates — activate visual deterrent (increased camera visibility)"

    protocol = "standard_service_approach"
    if risk_level == "HIGH":
        protocol = "enhanced_service_approach"

    protocol_steps = []
    if protocol == "enhanced_service_approach":
        protocol_steps = [
            "Associate approaches with friendly greeting",
            "Offers assistance finding products",
            "Maintains visible presence in zone",
            "If customer declines help, associate remains nearby organizing shelves",
            "Notify shift lead for secondary awareness",
        ]
    else:
        protocol_steps = [
            "Associate approaches with friendly greeting",
            "Offers assistance finding products",
            "If customer declines help, associate moves to nearby position",
        ]

    return {
        "agent": "response_agent",
        "zone_id": zone_id,
        "findings": {
            "associates_in_zone": len(in_zone),
            "available_in_zone": [{
                "id": r[0], "name": r[1], "role": r[2], "rating": r[5]
            } for r in available_in_zone],
            "busy_in_zone": [{
                "id": r[0], "name": r[1], "task": r[3]
            } for r in busy_in_zone],
            "nearby_available": [{
                "id": r[0], "name": r[1], "role": r[2], "current_zone": r[3]
            } for r in nearby[:3]],
            "protocol": protocol,
            "protocol_steps": protocol_steps,
        },
        "dispatch_target": dispatch_target,
        "action": dispatch_action,
    }
