import duckdb


def analyze(zone_id: str, conn: duckdb.DuckDBPyConnection, shelf_sections: list[str] = None) -> dict:
    high_shrink = conn.execute("""
        SELECT sku, product_name, shelf_position, price, margin_pct,
               current_stock, units_sold_7d, shrink_rate, avg_weekly_shrink_units
        FROM inventory
        WHERE zone_id = ?
        ORDER BY shrink_rate DESC
        LIMIT 10
    """, [zone_id]).fetchall()

    items = []
    total_estimated_loss = 0.0
    for r in high_shrink:
        weekly_loss = r[5] * r[3] * (r[7] or 0)
        estimated_unit_loss = r[8] if len(r) > 8 and r[8] else round(r[6] * (r[7] or 0), 1)
        item = {
            "sku": r[0],
            "product": r[1],
            "shelf_position": r[2],
            "price": r[3],
            "margin_pct": r[4],
            "current_stock": r[5],
            "units_sold_7d": r[6],
            "shrink_rate": r[7] if r[7] else 0,
            "avg_weekly_shrink_units": estimated_unit_loss,
            "estimated_weekly_loss": round(estimated_unit_loss * r[3], 2),
        }
        total_estimated_loss += item["estimated_weekly_loss"]
        items.append(item)

    if shelf_sections:
        shelf_items = [i for i in items if i["shelf_position"] in shelf_sections]
    else:
        shelf_items = items

    top_risk = shelf_items[:5] if shelf_items else items[:5]

    concealable = [i for i in top_risk if i["price"] <= 50 and i["price"] >= 5]

    return {
        "agent": "inventory_correlation",
        "zone_id": zone_id,
        "findings": {
            "high_shrink_items": top_risk,
            "concealable_high_value": concealable,
            "total_zone_items": len(items),
            "estimated_weekly_loss_range": f"${total_estimated_loss * 0.7:.0f}–${total_estimated_loss * 1.3:.0f}",
            "total_estimated_weekly_loss": round(total_estimated_loss, 2),
        },
    }
