"""
Product Recommendation Agent — synthesizes product recognition + inventory findings
into prioritized actions.
"""


def synthesize(event: dict, recognizer: dict, inventory: dict) -> dict:
    zone_id = event.get("zone_id", "zone_cooler")
    actions = []

    rec_findings = recognizer.get("findings", {})
    inv_findings = inventory.get("findings", {})

    product_name = rec_findings.get("product_name", "Unknown Product")
    confidence = rec_findings.get("confidence", 0)
    sku = rec_findings.get("sku", "")
    person_id = rec_findings.get("person_id", "?")
    coco_label = rec_findings.get("coco_label", "product")
    inv_info = rec_findings.get("inventory", {})
    stock_status = inv_info.get("stock_status", "unknown")

    # Action 1: Product identification confirmation
    actions.append({
        "priority": "monitor",
        "action": f"Product identified: {product_name} (SKU: {sku}, {confidence:.0%} match)",
        "reason": f"Person #{person_id} picked up {coco_label} near Beverage Cooler. "
                  f"OpenSearch visual matching identified as {product_name}.",
        "expected_impact": "Real-time product tracking for inventory and customer analytics",
    })

    # Action 2: Stock-based actions
    if stock_status == "out_of_stock":
        backroom = inv_info.get("backroom_stock", 0)
        if backroom > 0:
            actions.append({
                "priority": "urgent",
                "action": f"Restock {product_name} — {backroom} units available in backroom",
                "reason": f"{product_name} (SKU: {sku}) is OUT OF STOCK on shelf. "
                          f"Customer interaction detected — high likelihood of purchase intent.",
                "expected_impact": f"Recover estimated ${inv_info.get('price', 0) * inv_info.get('units_sold_7d', 0) / 7:.0f}/day in lost sales",
            })
        else:
            actions.append({
                "priority": "immediate",
                "action": f"Emergency reorder {product_name} — zero stock (floor + backroom)",
                "reason": f"{product_name} has zero inventory. "
                          f"Sold {inv_info.get('units_sold_7d', 0)} units in last 7 days. "
                          f"Customer currently attempting to purchase.",
                "expected_impact": f"Prevent continued revenue loss — est. ${inv_info.get('price', 0) * inv_info.get('units_sold_7d', 0) / 7:.0f}/day",
            })
    elif stock_status == "low_stock":
        actions.append({
            "priority": "soon",
            "action": f"Schedule restock for {product_name} — {inv_info.get('current_stock', 0)} units remaining",
            "reason": f"Below minimum threshold ({inv_info.get('current_stock', 0)}/{inv_info.get('min_threshold', 0)} units). "
                      f"Active customer demand detected.",
            "expected_impact": "Prevent stockout within 1-2 days based on sales velocity",
        })

    # Action 3: Shrink monitoring
    shrink_rate = inv_info.get("shrink_rate", 0)
    if shrink_rate > 5:
        actions.append({
            "priority": "alert",
            "action": f"High shrink alert: {product_name} ({shrink_rate}% shrink rate)",
            "reason": f"Product removal detected — {product_name} has elevated shrink rate. "
                      f"Monitor checkout completion for this transaction.",
            "expected_impact": "Loss prevention: verify product reaches POS",
        })

    # Action 4: Inventory correlation from zone-level inventory agent
    inv_oos = inv_findings.get("out_of_stock", [])
    inv_low = inv_findings.get("low_stock", [])
    if inv_oos or inv_low:
        oos_names = [i.get("product", "") for i in inv_oos]
        low_names = [i.get("product", "") for i in inv_low]
        details = []
        if oos_names:
            details.append(f"OOS: {', '.join(oos_names)}")
        if low_names:
            details.append(f"Low: {', '.join(low_names)}")
        actions.append({
            "priority": "monitor",
            "action": f"Cooler zone inventory review — {len(inv_oos)} OOS, {len(inv_low)} low stock items",
            "reason": f"Zone-level scan alongside product detection: {'; '.join(details)}",
            "expected_impact": "Comprehensive cooler restocking reduces browse-and-abandon rate",
        })

    # Summary
    summary = _build_summary(product_name, confidence, stock_status, person_id, actions)

    return {
        "agent": "product_recommendation",
        "zone_id": zone_id,
        "actions": actions,
        "summary": summary,
    }


def _build_summary(product_name: str, confidence: float, stock_status: str,
                   person_id, actions: list) -> str:
    urgent_count = sum(1 for a in actions if a["priority"] in ("immediate", "urgent"))
    status_desc = {
        "out_of_stock": "OUT OF STOCK",
        "low_stock": "LOW STOCK",
        "in_stock": "in stock",
        "not_tracked": "not tracked in local inventory",
    }.get(stock_status, stock_status)

    base = (
        f"Product Recognition: Person #{person_id} picked up {product_name} "
        f"({confidence:.0%} visual match). Current status: {status_desc}."
    )

    if urgent_count > 0:
        base += f" {urgent_count} urgent action(s) recommended."
    return base
