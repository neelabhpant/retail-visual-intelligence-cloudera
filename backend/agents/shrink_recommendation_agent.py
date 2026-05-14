def synthesize(event: dict, incident: dict, inventory_corr: dict,
               response: dict, pattern: dict) -> dict:
    actions = []
    zone_id = event.get("zone_id", "unknown")
    zone_label = event.get("zone_label", zone_id)
    person_id = event.get("person_id", -1)
    signals = event.get("signals", [])
    dwell = event.get("dwell_seconds", 0)

    inc = incident.get("findings", {})
    risk_level = inc.get("risk_level", "MEDIUM")

    if response.get("dispatch_target"):
        target = response["dispatch_target"]
        actions.append({
            "priority": "alert",
            "action": (
                f"Deploy {target['name']} ({target['id']}) to {zone_label} — "
                f"customer-service intervention: 'Can I help you find anything?'"
            ),
            "reason": (
                f"Person #{person_id} flagged with {len(signals)} behavioral signals: "
                f"{', '.join(signals)}. {response.get('action', '')}"
            ),
            "expected_impact": "Deterrence through visible associate presence without confrontation",
        })
    else:
        actions.append({
            "priority": "alert",
            "action": "No available associates — increase visual deterrent (camera awareness)",
            "reason": f"Person #{person_id} flagged but no staff available for service approach",
            "expected_impact": "Limited deterrence — monitor via camera feed",
        })

    inv = inventory_corr.get("findings", {})
    concealable = inv.get("concealable_high_value", [])
    if concealable:
        items_str = ", ".join(f"{i['product']} (${i['price']:.2f})" for i in concealable[:3])
        loss_range = inv.get("estimated_weekly_loss_range", "unknown")
        actions.append({
            "priority": "investigate",
            "action": f"Audit shelf inventory for high-shrink items: {items_str}",
            "reason": (
                f"Zone has {len(concealable)} concealable high-value items. "
                f"Estimated weekly shrink loss: {loss_range}"
            ),
            "expected_impact": "Identify actual loss and trigger replenishment if needed",
        })

    pat = pattern.get("findings", {})
    trend = pat.get("trend", "stable")
    total_incidents = pat.get("total_recent_incidents", 0)

    if trend == "increasing" or total_incidents >= 3:
        actions.append({
            "priority": "prevent",
            "action": f"Schedule enhanced coverage for {zone_label} during peak incident hours",
            "reason": pattern.get("insight", "Recurring incident pattern detected"),
            "expected_impact": "Reduce incident frequency through proactive staffing",
        })

    shelf_hotspots = pat.get("shelf_hotspots", [])
    if shelf_hotspots:
        top_shelf = shelf_hotspots[0]
        actions.append({
            "priority": "prevent",
            "action": f"Review merchandising layout at {top_shelf['shelf_position']} — consider security tags or repositioning",
            "reason": f"Shelf section has highest incident correlation in this zone",
            "expected_impact": "Reduce opportunity for concealment",
        })

    actions.append({
        "priority": "log",
        "action": f"Incident {incident.get('incident_id', 'unknown')} logged — Person #{person_id} in {zone_label}",
        "reason": f"Behavioral signals: {', '.join(signals)}. Dwell: {dwell:.0f}s. Risk: {risk_level}",
        "expected_impact": "Pattern database updated for trend analysis",
    })

    priority_order = {"alert": 0, "investigate": 1, "prevent": 2, "log": 3}
    actions.sort(key=lambda a: priority_order.get(a["priority"], 99))

    summary_parts = [
        f"Suspicious behavior detected: Person #{person_id} in {zone_label}.",
        f"Signals: {', '.join(signals)}.",
        f"Risk level: {risk_level}.",
    ]
    if response.get("dispatch_target"):
        summary_parts.append(
            f"Customer-service intervention via {response['dispatch_target']['name']}."
        )
    if concealable:
        summary_parts.append(
            f"{len(concealable)} high-shrink concealable items in zone."
        )
    if trend == "increasing":
        summary_parts.append("Incident trend is increasing — enhanced coverage recommended.")

    return {
        "agent": "shrink_recommendation",
        "zone_id": zone_id,
        "actions": actions,
        "summary": " ".join(summary_parts),
    }
