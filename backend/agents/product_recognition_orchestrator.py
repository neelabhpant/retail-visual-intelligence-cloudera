"""
Product Recognition Orchestrator — agent chain for product_detected events.

Sequential: product_recognizer → inventory_analyst → product_recommendation
Pushes agent_update messages to WebSocket send_queue with delays for UI animation.
"""

import asyncio
import duckdb

from backend.agents import (
    product_recognizer_agent,
    inventory_agent,
    product_recommendation_agent,
)


async def handle_product_detected(
    event: dict,
    conn: duckdb.DuckDBPyConnection,
    send_queue: asyncio.Queue,
    agent_results_out: list[dict],
):
    """
    Run the product recognition agent chain:
      1. Product Recognizer — correlate OpenSearch match with inventory
      2. Inventory Analyst — zone-level inventory health check
      3. Product Recommendation — synthesize actions
    """
    zone_id = event.get("zone_id", "zone_cooler")

    def _status(agent_name: str, status: str, data=None):
        send_queue.put_nowait({
            "type": "agent_update",
            "agent": agent_name,
            "status": status,
            "data": data,
        })

    # Agent 1: Product Recognizer
    _status("product_recognizer", "running")
    await asyncio.sleep(1.0)
    recognizer_result = product_recognizer_agent.analyze(event, conn)
    agent_results_out.append(recognizer_result)
    _status("product_recognizer", "complete", recognizer_result)
    await asyncio.sleep(0.4)

    # Agent 2: Inventory Analyst (zone-level check)
    _status("inventory_analyst", "running")
    await asyncio.sleep(1.0)
    inventory_result = inventory_agent.analyze(zone_id, conn)
    agent_results_out.append(inventory_result)
    _status("inventory_analyst", "complete", inventory_result)
    await asyncio.sleep(0.4)

    # Agent 3: Product Recommendation (synthesize)
    _status("product_recommendation", "running")
    await asyncio.sleep(1.2)
    recommendation = product_recommendation_agent.synthesize(
        event=event,
        recognizer=recognizer_result,
        inventory=inventory_result,
    )
    agent_results_out.append(recommendation)
    _status("product_recommendation", "complete", recommendation)
    await asyncio.sleep(0.3)

    # Push final recommendation
    send_queue.put_nowait({"type": "recommendation", "data": recommendation})
