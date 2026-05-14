def synthesize(event: dict, inventory: dict, staffing: dict, historical: dict) -> dict:
    actions = []
    zone_id = event.get("zone_id", "unknown")
    zone_label = event.get("zone_label", zone_id)
    dwell = event.get("dwell_seconds", 0)

    if staffing.get("dispatch_target"):
        target = staffing["dispatch_target"]
        actions.append({
            "priority": "immediate",
            "action": f"Dispatch {target['name']} ({target['id']}) to {zone_label} for customer assistance",
            "reason": (
                f"Customer dwell at {dwell:.0f}s exceeds threshold. "
                f"{staffing['action']}"
            ),
            "expected_impact": "Potential conversion from browse to purchase",
        })

    inv_findings = inventory.get("findings", {})
    for item in inv_findings.get("out_of_stock", []):
        weekly_rev = item["units_sold_7d"] * 3.0
        restock_action = "Check backroom stock" if item.get("backroom_stock", 0) > 0 else "Place emergency reorder"
        actions.append({
            "priority": "urgent",
            "action": f"Restock {item['product']} ({item['sku']}) — currently out of stock. {restock_action}",
            "reason": (
                f"Top seller ({item['units_sold_7d']} units/7d) with zero floor stock. "
                f"Likely contributor to browse-and-abandon pattern"
            ),
            "expected_impact": f"Estimated ${weekly_rev:,.0f}/week revenue recovery",
        })

    for item in inv_findings.get("low_stock", []):
        if item.get("backroom_stock", 0) > 0:
            actions.append({
                "priority": "soon",
                "action": f"Restock {item['product']} ({item['sku']}) from backroom — {item['current']}/{item['threshold']} on shelf",
                "reason": f"Below minimum threshold, backroom stock available ({item['backroom_stock']} units)",
                "expected_impact": "Prevent stockout before next delivery",
            })

    hist_findings = historical.get("findings", {})
    patterns = historical.get("patterns", [])
    if patterns:
        conv_avg = hist_findings.get("conversion_avg", 0)
        conv_today = hist_findings.get("conversion_today", 0)
        conv_delta_pct = round((conv_avg - conv_today) / conv_avg * 100, 1) if conv_avg else 0
        actions.append({
            "priority": "monitor",
            "action": f"Flag {zone_label} for operational review",
            "reason": f"{historical.get('insight', 'Pattern anomaly detected')}",
            "expected_impact": f"Potential {conv_delta_pct}% conversion recovery",
        })

    priority_order = {"immediate": 0, "urgent": 1, "soon": 2, "monitor": 3}
    actions.sort(key=lambda a: priority_order.get(a["priority"], 99))

    oos_count = len(inv_findings.get("out_of_stock", []))
    low_count = len(inv_findings.get("low_stock", []))
    staff_avail = len(staffing.get("findings", {}).get("available", []))
    staff_total = staffing.get("findings", {}).get("associates_in_zone", 0)

    summary_parts = []
    summary_parts.append(
        f"{zone_label} has a customer dwelling at {dwell:.0f}s."
    )
    if oos_count:
        summary_parts.append(
            f"{oos_count} item(s) out of stock."
        )
    if low_count:
        summary_parts.append(
            f"{low_count} item(s) running low."
        )
    summary_parts.append(
        f"Staffing: {staff_avail} of {staff_total} associate(s) available."
    )
    if patterns:
        summary_parts.append(
            f"Historical patterns: {'; '.join(patterns)}."
        )

    immediate = [a for a in actions if a["priority"] == "immediate"]
    urgent = [a for a in actions if a["priority"] == "urgent"]
    if immediate:
        summary_parts.append(f"Recommend immediate associate dispatch.")
    if urgent:
        summary_parts.append(f"Urgent restocking needed for {urgent[0]['action'].split('—')[0].strip().replace('Restock ', '')}.")

    return {
        "agent": "recommendation_engine",
        "zone_id": zone_id,
        "actions": actions,
        "summary": " ".join(summary_parts),
    }
