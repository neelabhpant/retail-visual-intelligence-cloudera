import duckdb


def analyze(zone_id: str, conn: duckdb.DuckDBPyConnection) -> dict:
    out_of_stock = conn.execute("""
        SELECT sku, product_name, units_sold_7d, last_restocked, backroom_stock
        FROM inventory
        WHERE zone_id = ? AND current_stock = 0
        ORDER BY units_sold_7d DESC
    """, [zone_id]).fetchall()

    low_stock = conn.execute("""
        SELECT sku, product_name, current_stock, min_stock_threshold, backroom_stock
        FROM inventory
        WHERE zone_id = ? AND current_stock > 0 AND current_stock <= min_stock_threshold
        ORDER BY (min_stock_threshold - current_stock) DESC
    """, [zone_id]).fetchall()

    total_skus = conn.execute(
        "SELECT COUNT(*) FROM inventory WHERE zone_id = ?", [zone_id]
    ).fetchone()[0]

    oos_count = len(out_of_stock)
    low_count = len(low_stock)

    if oos_count > 0:
        health = "critical" if oos_count >= 2 else "degraded"
    elif low_count > 0:
        health = "degraded"
    else:
        health = "healthy"

    oos_items = [{
        "sku": r[0], "product": r[1], "units_sold_7d": r[2],
        "last_restocked": str(r[3]), "backroom_stock": r[4]
    } for r in out_of_stock]

    low_items = [{
        "sku": r[0], "product": r[1], "current": r[2],
        "threshold": r[3], "backroom_stock": r[4]
    } for r in low_stock]

    hypothesis = None
    if oos_items:
        top = oos_items[0]
        hypothesis = (
            f"High dwell time may correlate with customer unable to find "
            f"{top['product']} (top seller at {top['units_sold_7d']} units/7d, "
            f"currently out of stock since {top['last_restocked'][:10]})"
        )
    elif low_items:
        top = low_items[0]
        hypothesis = (
            f"Low stock on {top['product']} ({top['current']}/{top['threshold']} units) "
            f"may be causing customer hesitation"
        )

    return {
        "agent": "inventory_analyst",
        "zone_id": zone_id,
        "findings": {
            "out_of_stock": oos_items,
            "low_stock": low_items,
            "total_skus": total_skus,
            "zone_stock_health": health,
        },
        "hypothesis": hypothesis,
    }
