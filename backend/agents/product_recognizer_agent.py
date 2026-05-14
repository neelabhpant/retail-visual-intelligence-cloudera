"""
Product Recognizer Agent — correlates OpenSearch match with local inventory data.

Input: product_detected event with OpenSearch matches
Output: top match details, local inventory status, price, shrink rate
"""

import duckdb


def analyze(event: dict, conn: duckdb.DuckDBPyConnection) -> dict:
    matches = event.get("matches", [])
    person_id = event.get("person_id", "?")
    coco_label = event.get("coco_label", "product")
    zone_id = event.get("zone_id", "zone_cooler")

    if not matches:
        return {
            "agent": "product_recognizer",
            "zone_id": zone_id,
            "findings": {
                "match_status": "no_match",
                "message": f"No product match found for {coco_label} held by Person #{person_id}",
            },
        }

    top = matches[0]
    sku = top.get("sku", "")
    product_name = top.get("product_name", "Unknown")
    confidence = top.get("confidence", 0)
    is_mock = top.get("mock", False)

    # Query local inventory for this SKU
    inv_row = conn.execute("""
        SELECT sku, product_name, zone_id, current_stock, min_stock_threshold,
               backroom_stock, price, shrink_rate, units_sold_7d
        FROM inventory
        WHERE sku = ?
    """, [sku]).fetchone()

    if inv_row:
        current_stock = inv_row[3]
        min_threshold = inv_row[4]
        backroom = inv_row[5]
        price = inv_row[6]
        shrink_rate = inv_row[7]
        units_sold = inv_row[8]

        if current_stock == 0:
            stock_status = "out_of_stock"
        elif current_stock <= min_threshold:
            stock_status = "low_stock"
        else:
            stock_status = "in_stock"

        inventory_info = {
            "sku": sku,
            "current_stock": current_stock,
            "min_threshold": min_threshold,
            "backroom_stock": backroom,
            "price": price,
            "shrink_rate": round(shrink_rate * 100, 1) if shrink_rate else 0,
            "units_sold_7d": units_sold,
            "stock_status": stock_status,
        }
    else:
        # SKU not in local inventory (may be from OpenSearch catalog only)
        inventory_info = {
            "sku": sku,
            "stock_status": "not_tracked",
            "price": top.get("price"),
        }

    return {
        "agent": "product_recognizer",
        "zone_id": zone_id,
        "findings": {
            "match_status": "identified",
            "product_name": product_name,
            "sku": sku,
            "confidence": confidence,
            "brand": top.get("brand", ""),
            "category": top.get("category", ""),
            "person_id": person_id,
            "coco_label": coco_label,
            "inventory": inventory_info,
            "is_mock": is_mock,
            "alternate_matches": [
                {"product_name": m["product_name"], "confidence": m["confidence"], "sku": m["sku"]}
                for m in matches[1:3]
            ],
        },
        "hypothesis": _build_hypothesis(product_name, confidence, inventory_info),
    }


def _build_hypothesis(product_name: str, confidence: float, inv: dict) -> str:
    status = inv.get("stock_status", "unknown")
    if status == "out_of_stock":
        return (
            f"Identified {product_name} ({confidence:.0%} match) — currently OUT OF STOCK. "
            f"Customer may not find this product on shelf. Immediate restock needed."
        )
    elif status == "low_stock":
        return (
            f"Identified {product_name} ({confidence:.0%} match) — LOW STOCK "
            f"({inv.get('current_stock', '?')}/{inv.get('min_threshold', '?')} units). "
            f"Monitor for stockout risk."
        )
    elif status == "not_tracked":
        return (
            f"Identified {product_name} ({confidence:.0%} match) — "
            f"SKU not in local inventory system."
        )
    else:
        shrink = inv.get("shrink_rate", 0)
        if shrink > 5:
            return (
                f"Identified {product_name} ({confidence:.0%} match) — "
                f"HIGH SHRINK item ({shrink}% rate). Monitor for loss prevention."
            )
        return (
            f"Identified {product_name} ({confidence:.0%} match) — "
            f"in stock ({inv.get('current_stock', '?')} units). Normal status."
        )
