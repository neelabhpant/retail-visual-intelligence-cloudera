import asyncio
import time
import duckdb

from backend.agents import (
    incident_analyst,
    inventory_correlation_agent,
    response_agent,
    pattern_agent,
    shrink_recommendation_agent,
)


async def handle_suspicious_behavior(event: dict, conn: duckdb.DuckDBPyConnection,
                                     send_queue: asyncio.Queue,
                                     agent_results_out: list[dict]):
    zone_id = event["zone_id"]

    def _status(agent_name, status, data=None):
        send_queue.put_nowait({
            "type": "agent_update",
            "agent": agent_name,
            "status": status,
            "data": data,
        })

    _status("incident_analyst", "running")
    await asyncio.sleep(1.0)
    incident_result = incident_analyst.analyze(event, conn)
    agent_results_out.append(incident_result)
    _status("incident_analyst", "complete", incident_result)
    await asyncio.sleep(0.4)

    shelf_sections = incident_result.get("findings", {}).get("shelf_sections", [])

    _status("inventory_correlation", "running")
    await asyncio.sleep(1.0)
    inv_result = inventory_correlation_agent.analyze(zone_id, conn, shelf_sections=shelf_sections)
    agent_results_out.append(inv_result)
    _status("inventory_correlation", "complete", inv_result)
    await asyncio.sleep(0.4)

    risk_level = incident_result.get("findings", {}).get("risk_level", "MEDIUM")

    _status("response_agent", "running")
    await asyncio.sleep(1.0)
    resp_result = response_agent.analyze(zone_id, conn, risk_level=risk_level)
    agent_results_out.append(resp_result)
    _status("response_agent", "complete", resp_result)
    await asyncio.sleep(0.4)

    _status("pattern_agent", "running")
    await asyncio.sleep(1.0)
    pat_result = pattern_agent.analyze(zone_id, conn)
    agent_results_out.append(pat_result)
    _status("pattern_agent", "complete", pat_result)
    await asyncio.sleep(0.4)

    _status("shrink_recommendation", "running")
    await asyncio.sleep(1.2)
    recommendation = shrink_recommendation_agent.synthesize(
        event=event,
        incident=incident_result,
        inventory_corr=inv_result,
        response=resp_result,
        pattern=pat_result,
    )
    agent_results_out.append(recommendation)
    _status("shrink_recommendation", "complete", recommendation)
    await asyncio.sleep(0.3)

    send_queue.put_nowait({"type": "recommendation", "data": recommendation})
