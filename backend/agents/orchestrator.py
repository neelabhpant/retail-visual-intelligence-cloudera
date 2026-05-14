import json
import time
import duckdb

from backend.agents import inventory_agent, staffing_agent, historical_agent, recommendation_agent


def handle_dwell_threshold(event: dict, conn: duckdb.DuckDBPyConnection,
                           status_callback=None) -> dict:
    zone_id = event["zone_id"]
    dwell = event.get("dwell_seconds", 0)

    def _status(agent_name, status, data=None):
        if status_callback:
            status_callback({
                "type": "agent_update",
                "agent": agent_name,
                "status": status,
                "data": data,
            })

    _status("inventory_analyst", "running")
    t0 = time.time()
    inventory_result = inventory_agent.analyze(zone_id, conn)
    _status("inventory_analyst", "complete", inventory_result)
    print(f"  [inventory_analyst] {time.time()-t0:.2f}s")

    _status("staffing_coordinator", "running")
    t0 = time.time()
    staffing_result = staffing_agent.analyze(zone_id, conn)
    _status("staffing_coordinator", "complete", staffing_result)
    print(f"  [staffing_coordinator] {time.time()-t0:.2f}s")

    _status("historical_analyzer", "running")
    t0 = time.time()
    historical_result = historical_agent.analyze(zone_id, conn, current_dwell=dwell)
    _status("historical_analyzer", "complete", historical_result)
    print(f"  [historical_analyzer] {time.time()-t0:.2f}s")

    _status("recommendation_engine", "running")
    t0 = time.time()
    recommendation = recommendation_agent.synthesize(
        event=event,
        inventory=inventory_result,
        staffing=staffing_result,
        historical=historical_result,
    )
    _status("recommendation_engine", "complete", recommendation)
    print(f"  [recommendation_engine] {time.time()-t0:.2f}s")

    return {
        "trigger_event": event,
        "agent_results": [inventory_result, staffing_result, historical_result],
        "recommendation": recommendation,
    }


def print_agent_chain(result: dict):
    print("\n" + "=" * 80)
    print("AGENT REASONING CHAIN")
    print("=" * 80)

    event = result["trigger_event"]
    print(f"\nTRIGGER: Person #{event['person_id']} dwell {event['dwell_seconds']:.0f}s "
          f"in {event['zone_label']} ({event['zone_id']})")
    print("-" * 80)

    for agent_result in result["agent_results"]:
        agent = agent_result["agent"]
        print(f"\n>> {agent.upper()}")
        findings = agent_result.get("findings", {})

        if agent == "inventory_analyst":
            oos = findings.get("out_of_stock", [])
            low = findings.get("low_stock", [])
            print(f"   Stock health: {findings.get('zone_stock_health', 'unknown')}")
            if oos:
                print(f"   Out of stock ({len(oos)}):")
                for item in oos:
                    print(f"     - {item['product']} ({item['sku']}): {item['units_sold_7d']} sold/7d")
            if low:
                print(f"   Low stock ({len(low)}):")
                for item in low:
                    print(f"     - {item['product']} ({item['sku']}): {item['current']}/{item['threshold']}")
            if agent_result.get("hypothesis"):
                print(f"   Hypothesis: {agent_result['hypothesis']}")

        elif agent == "staffing_coordinator":
            print(f"   Associates in zone: {findings.get('associates_in_zone', 0)}")
            for a in findings.get("available", []):
                print(f"     - {a['name']} ({a['id']}) [available] rating: {a['rating']}")
            for a in findings.get("busy", []):
                print(f"     - {a['name']} ({a['id']}) [{a['task']}]")
            print(f"   Traffic ratio: {findings.get('zone_traffic_ratio', 'N/A')}")
            print(f"   Action: {agent_result.get('action', 'none')}")

        elif agent == "historical_analyzer":
            print(f"   Current dwell: {findings.get('current_dwell', 0):.0f}s vs "
                  f"historical avg: {findings.get('historical_avg_dwell', 0):.0f}s")
            print(f"   Dwell trend: {findings.get('dwell_trend', 'N/A')}")
            print(f"   Conversion: today {findings.get('conversion_today', 0):.2f} vs "
                  f"avg {findings.get('conversion_avg', 0):.2f}")
            incidents = findings.get("recent_incidents", [])
            if incidents:
                print(f"   Recent incidents ({len(incidents)}):")
                for inc in incidents[:3]:
                    print(f"     - {inc['date']}: {inc['type']} (x{inc['count']})")
            if agent_result.get("insight"):
                print(f"   Insight: {agent_result['insight']}")

    rec = result["recommendation"]
    print(f"\n{'=' * 80}")
    print("RECOMMENDATION ENGINE")
    print("=" * 80)
    for action in rec.get("actions", []):
        pri = action["priority"].upper()
        print(f"\n  [{pri}] {action['action']}")
        print(f"    Reason: {action['reason']}")
        print(f"    Impact: {action['expected_impact']}")

    print(f"\n  SUMMARY: {rec.get('summary', '')}")
    print("=" * 80 + "\n")
