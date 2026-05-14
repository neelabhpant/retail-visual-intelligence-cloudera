import asyncio
import base64
import json
import os
import time
from pathlib import Path
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from ultralytics import YOLO
from backend.cv_pipeline import CVPipeline, Zone, PersonTracker
from backend.shrink_detector import ShrinkDetector
from backend.data.init_db import get_connection, init_db, DB_PATH
from backend.agents import inventory_agent, staffing_agent, historical_agent, recommendation_agent
from backend.agents.shrink_orchestrator import handle_suspicious_behavior
from backend.agents.product_recognition_orchestrator import handle_product_detected
from backend.product_matcher import (
    ProductMatcher, ProductMatchTracker, PRODUCT_CLASSES, COCO_PRODUCT_NAMES,
    check_product_person_overlap,
)

SCENARIOS_DIR = Path(__file__).parent / "config" / "scenarios"
PROJECT_ROOT = Path(__file__).parent.parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not DB_PATH.exists():
        init_db()
    yield


app = FastAPI(title="Retail Visual Intelligence Platform", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

active_pipeline = None
pipeline_task = None


def list_scenarios():
    scenarios = []
    for f in sorted(SCENARIOS_DIR.glob("*.json")):
        with open(f) as fh:
            data = json.load(fh)
            scenarios.append({
                "id": data["id"],
                "name": data["name"],
                "description": data.get("description", ""),
                "file": f.name,
            })
    return scenarios


@app.get("/api/scenarios")
def get_scenarios():
    return list_scenarios()


@app.get("/api/store-data/zones")
def get_zones():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM zones").fetchall()
    cols = [d[0] for d in conn.description]
    conn.close()
    return [dict(zip(cols, r)) for r in rows]


@app.get("/api/store-data/inventory/{zone_id}")
def get_inventory(zone_id: str):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM inventory WHERE zone_id = ?", [zone_id]).fetchall()
    cols = [d[0] for d in conn.description]
    conn.close()
    return [dict(zip(cols, r)) for r in rows]


@app.get("/api/store-data/inventory")
def get_all_inventory():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM inventory ORDER BY zone_id, sku").fetchall()
    cols = [d[0] for d in conn.description]
    conn.close()
    return [dict(zip(cols, r)) for r in rows]


@app.get("/api/store-data/associates")
def get_associates():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM associates").fetchall()
    cols = [d[0] for d in conn.description]
    conn.close()
    return [dict(zip(cols, r)) for r in rows]


async def send_safety_alert(event: dict, send_queue: asyncio.Queue):
    await asyncio.sleep(0.5)
    alert = {
        "agent": "safety_monitor",
        "zone_id": event["zone_id"],
        "zone_label": event.get("zone_label", event["zone_id"]),
        "alert_type": "prolonged_dwell",
        "person_id": event["person_id"],
        "dwell_seconds": event.get("dwell_seconds", 0),
        "message": (
            f"Person #{event['person_id']} has been at {event.get('zone_label', event['zone_id'])} "
            f"for {event.get('dwell_seconds', 0):.0f}s. Flagged for safety review."
        ),
        "priority": "monitor",
    }
    send_queue.put_nowait({
        "type": "agent_update", "agent": "safety_monitor", "status": "running", "data": None,
    })
    await asyncio.sleep(1.0)
    send_queue.put_nowait({
        "type": "agent_update", "agent": "safety_monitor", "status": "complete", "data": alert,
    })


def generate_heatmap(last_frame: np.ndarray, positions: list[tuple[float, float]]) -> str:
    h, w = last_frame.shape[:2]
    heat = np.zeros((h, w), dtype=np.float32)
    for fx, fy in positions:
        x, y = int(fx), int(fy)
        if 0 <= x < w and 0 <= y < h:
            heat[y, x] += 1.0
    heat = cv2.GaussianBlur(heat, (0, 0), sigmaX=45, sigmaY=45)
    if heat.max() > 0:
        heat = heat / heat.max()
    heat = np.power(heat, 0.6)
    heat_u8 = (heat * 255).astype(np.uint8)
    colored = cv2.applyColorMap(heat_u8, cv2.COLORMAP_JET)
    mask = heat_u8 > 5
    brightened = cv2.convertScaleAbs(last_frame, alpha=1.3, beta=30)
    overlay = brightened.copy()
    overlay[mask] = cv2.addWeighted(brightened, 0.2, colored, 0.8, 0)[mask]
    _, buf = cv2.imencode(".jpg", overlay, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buf).decode("utf-8")


def compute_run_stats(
    events: list[dict], agent_results: list[dict], total_frames: int, fps: float
) -> dict:
    unique_ids: set[int] = set()
    zone_enters: dict[str, int] = {}
    zone_dwells: dict[str, list[float]] = {}
    threshold_count = 0
    zones_active: set[str] = set()
    dispatches = 0
    restocks = 0

    for e in events:
        pid = e.get("person_id")
        if pid is not None:
            unique_ids.add(pid)
        zid = e.get("zone_label", e.get("zone_id", "unknown"))
        if e["type"] == "zone_enter":
            zone_enters[zid] = zone_enters.get(zid, 0) + 1
            zones_active.add(zid)
        elif e["type"] == "zone_exit":
            d = e.get("total_dwell_seconds", 0)
            zone_dwells.setdefault(zid, []).append(d)
        elif e["type"] == "dwell_threshold":
            threshold_count += 1

    for r in agent_results:
        if r.get("agent") == "recommendation_engine":
            for a in r.get("actions", []):
                act = a.get("action", "").lower()
                if "dispatch" in act:
                    dispatches += 1
                if "restock" in act:
                    restocks += 1

    all_dwells = [d for ds in zone_dwells.values() for d in ds]
    avg_dwell = round(sum(all_dwells) / len(all_dwells), 1) if all_dwells else 0
    duration = round(total_frames / fps, 1) if fps > 0 else 0

    return {
        "total_people": len(unique_ids),
        "total_entries": sum(zone_enters.values()),
        "dwell_alerts": threshold_count,
        "avg_dwell": avg_dwell,
        "zones_active": len(zones_active),
        "duration_seconds": duration,
        "dispatches": dispatches,
        "restocks": restocks,
        "zone_entries": zone_enters,
        "zone_dwells": {k: round(sum(v) / len(v), 1) for k, v in zone_dwells.items() if v},
    }


async def generate_llm_bullets(
    events: list[dict], agent_results: list[dict], total_frames: int, fps: float
) -> list[str] | None:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=api_key)

        zone_enters: dict[str, int] = {}
        thresholds: list[str] = []
        for e in events:
            zid = e.get("zone_label", e.get("zone_id", "unknown"))
            if e["type"] == "zone_enter":
                zone_enters[zid] = zone_enters.get(zid, 0) + 1
            elif e["type"] == "dwell_threshold":
                thresholds.append(f"Person #{e['person_id']} in {zid} at {e.get('dwell_seconds', 0):.0f}s")

        recommendations: list[str] = []
        for r in agent_results:
            if r.get("agent") == "recommendation_engine":
                for a in r.get("actions", []):
                    recommendations.append(f"[{a['priority']}] {a['action']}")

        duration = total_frames / fps if fps > 0 else 0
        data_prompt = (
            f"Video duration: {duration:.0f}s ({total_frames} frames at {fps:.0f} FPS)\n"
            f"Zone entries: {json.dumps(zone_enters)}\n"
            f"Dwell threshold triggers: {thresholds}\n"
            f"Agent recommendations: {recommendations}\n"
        )

        resp = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a retail operations analyst. Return EXACTLY 3-4 bullet points "
                        "as a JSON array of strings. Each bullet should be one concise actionable "
                        "insight (max 15 words). Focus on: which zones had issues, staffing actions "
                        "taken, inventory problems found, and conversion risks. No preamble, "
                        "no markdown — just a JSON array like [\"bullet 1\", \"bullet 2\"]."
                    ),
                },
                {"role": "user", "content": data_prompt},
            ],
            max_tokens=200,
            temperature=0.5,
        )
        raw = resp.choices[0].message.content.strip()
        return json.loads(raw)
    except Exception as e:
        print(f"LLM bullets error: {e}")
        return None


async def run_agent_chain(event: dict, conn, send_queue: asyncio.Queue, agent_results_out: list[dict]):
    zone_id = event["zone_id"]
    dwell = event.get("dwell_seconds", 0)

    agents = [
        ("inventory_analyst", lambda: inventory_agent.analyze(zone_id, conn)),
        ("staffing_coordinator", lambda: staffing_agent.analyze(zone_id, conn)),
        ("historical_analyzer", lambda: historical_agent.analyze(zone_id, conn, current_dwell=dwell)),
    ]

    results = {}
    for agent_name, run_fn in agents:
        send_queue.put_nowait({
            "type": "agent_update", "agent": agent_name, "status": "running", "data": None,
        })
        await asyncio.sleep(1.2)

        result = run_fn()
        results[agent_name] = result
        agent_results_out.append(result)
        send_queue.put_nowait({
            "type": "agent_update", "agent": agent_name, "status": "complete", "data": result,
        })
        await asyncio.sleep(0.4)

    await asyncio.sleep(0.8)
    send_queue.put_nowait({
        "type": "agent_update", "agent": "recommendation_engine", "status": "running", "data": None,
    })
    await asyncio.sleep(1.5)

    recommendation = recommendation_agent.synthesize(
        event=event,
        inventory=results["inventory_analyst"],
        staffing=results["staffing_coordinator"],
        historical=results["historical_analyzer"],
    )
    agent_results_out.append(recommendation)
    send_queue.put_nowait({
        "type": "agent_update", "agent": "recommendation_engine", "status": "complete", "data": recommendation,
    })
    await asyncio.sleep(0.3)
    send_queue.put_nowait({"type": "recommendation", "data": recommendation})


async def run_pipeline(websocket: WebSocket, scenario_id: str):
    global active_pipeline

    scenario_file = SCENARIOS_DIR / f"{scenario_id}.json"
    if not scenario_file.exists():
        await websocket.send_json({"type": "error", "data": f"Scenario {scenario_id} not found"})
        return

    with open(scenario_file) as f:
        config = json.load(f)

    video_path = str(PROJECT_ROOT / config["video"])
    conn = get_connection()
    is_shrink = config.get("scenario_type") == "shrink"
    is_product_recognition = config.get("scenario_type") == "product_recognition"

    # Product recognition setup
    product_matcher = None
    product_tracker = None
    pr_config = config.get("product_recognition_config", {})
    pr_product_classes = set(pr_config.get("product_classes", []))
    if is_product_recognition:
        product_matcher = ProductMatcher()
        product_tracker = ProductMatchTracker(
            min_consecutive_frames=pr_config.get("min_consecutive_frames", 3),
            debounce_seconds=pr_config.get("debounce_seconds", 5.0),
            min_confidence=pr_config.get("min_confidence", 0.70),
        )

    alert_only_zones = {z["id"] for z in config.get("zones", []) if z.get("alert_only")}

    send_queue = asyncio.Queue()
    loop = asyncio.get_event_loop()
    all_agent_results: list[dict] = []

    def on_event(event):
        try:
            send_queue.put_nowait({"type": "detection_event", "data": event})
        except asyncio.QueueFull:
            pass

        if event["type"] == "suspicious_behavior":
            asyncio.run_coroutine_threadsafe(
                handle_suspicious_behavior(event, conn, send_queue, all_agent_results), loop
            )
        elif event["type"] == "product_detected":
            asyncio.run_coroutine_threadsafe(
                handle_product_detected(event, conn, send_queue, all_agent_results), loop
            )
        elif event["type"] == "dwell_threshold" and not is_shrink:
            if event["zone_id"] in alert_only_zones:
                asyncio.run_coroutine_threadsafe(
                    send_safety_alert(event, send_queue), loop
                )
            else:
                asyncio.run_coroutine_threadsafe(
                    run_agent_chain(event, conn, send_queue, all_agent_results), loop
                )

    pipeline = CVPipeline(
        video_path=video_path,
        zone_config=config,
        event_callback=on_event,
        frame_callback=lambda f, n: None,
        confidence=config.get("detection_config", {}).get("confidence_threshold", 0.5),
    )
    active_pipeline = pipeline

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        await websocket.send_json({"type": "error", "data": "Cannot open video"})
        conn.close()
        return

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_interval = max(1, int(fps / 10))

    shrink_detector = None
    if is_shrink:
        shrink_detector = ShrinkDetector(
            zones=pipeline.zones,
            shrink_config=config.get("shrink_config", {}),
            event_callback=on_event,
            fps=fps,
        )

    await websocket.send_json({
        "type": "scenario_started",
        "data": {
            "scenario_id": scenario_id,
            "name": config["name"],
            "fps": fps,
            "total_frames": total_frames,
            "zones": config["zones"],
            "scenario_type": config.get("scenario_type", "dwell"),
        }
    })

    frame_number = 0
    pipeline.running = True
    last_frame = None
    all_foot_positions: list[tuple[float, float]] = []
    all_events: list[dict] = []

    original_on_event = on_event

    def tracking_on_event(event):
        all_events.append(event)
        original_on_event(event)

    async def drain_queue():
        while True:
            try:
                msg = send_queue.get_nowait()
                await websocket.send_json(msg)
            except asyncio.QueueEmpty:
                break

    try:
        while pipeline.running:
            ret, frame = cap.read()
            if not ret:
                break

            frame_number += 1

            # Multi-class detection: persons + products when product recognition active
            detect_classes = [0]
            if is_product_recognition and pr_product_classes:
                detect_classes = [0] + sorted(pr_product_classes)

            results = pipeline.model.track(
                frame, persist=True, classes=detect_classes,
                conf=pipeline.confidence, verbose=False
            )

            # Separate persons from products
            all_det_boxes = results[0].boxes.xyxy.cpu().numpy() if results[0].boxes else np.empty((0, 4))
            all_det_cls = results[0].boxes.cls.int().cpu().tolist() if results[0].boxes else []
            all_det_ids = results[0].boxes.id.int().cpu().tolist() if results[0].boxes.id is not None else [None] * len(all_det_cls)

            boxes = np.empty((0, 4))
            track_ids = []
            product_boxes = []
            product_classes = []

            for det_box, det_cls, det_id in zip(all_det_boxes, all_det_cls, all_det_ids):
                if det_cls == 0 and det_id is not None:
                    boxes = np.vstack([boxes, det_box]) if boxes.size else det_box.reshape(1, -1)
                    track_ids.append(det_id)
                elif det_cls in pr_product_classes:
                    product_boxes.append(det_box)
                    product_classes.append(det_cls)

            if boxes.size == 0:
                boxes = np.empty((0, 4))

            # Person tracking (existing flow)
            for box, tid in zip(boxes, track_ids):
                foot_x = (box[0] + box[2]) / 2
                foot_y = box[3]
                all_foot_positions.append((foot_x, foot_y))
                pipeline.person_tracker.update(
                    tid, pipeline.zones, foot_x, foot_y,
                    frame_number, fps, tracking_on_event
                )
                if shrink_detector:
                    shrink_detector.update(
                        tid, box, frame_number,
                        pipeline.person_tracker.zone_entries,
                        foot_x, foot_y
                    )

            # Product-person association + OpenSearch matching
            if is_product_recognition and product_tracker and product_boxes:
                iomin_thresh = pr_config.get("overlap_iomin_threshold", 0.15)
                prox_ratio = pr_config.get("proximity_ratio", 0.3)
                top_k = pr_config.get("top_k_matches", 3)

                for pbox, pcls in zip(product_boxes, product_classes):
                    for person_box, pid in zip(boxes, track_ids):
                        if check_product_person_overlap(pbox, person_box, iomin_thresh, prox_ratio):
                            product_tracker.update_seen(pid, pcls, frame_number)
                            if product_tracker.should_query(pid, pcls):
                                product_tracker.record_query(pid, pcls)
                                # Crop product from frame and match
                                px1, py1, px2, py2 = map(int, pbox[:4])
                                px1, py1 = max(0, px1), max(0, py1)
                                px2 = min(frame.shape[1], px2)
                                py2 = min(frame.shape[0], py2)
                                crop = frame[py1:py2, px1:px2]
                                if crop.size > 0:
                                    match_results = product_matcher.match(crop, top_k=top_k, coco_class=pcls)
                                    product_tracker.record_match(pid, pcls, match_results)
                                    if match_results:
                                        product_event = {
                                            "type": "product_detected",
                                            "person_id": pid,
                                            "zone_id": "zone_cooler",
                                            "zone_label": "Beverage Cooler",
                                            "coco_class": pcls,
                                            "coco_label": COCO_PRODUCT_NAMES.get(pcls, str(pcls)),
                                            "matches": match_results,
                                            "frame_number": frame_number,
                                        }
                                        tracking_on_event(product_event)
                            break  # one person per product

                product_tracker.cleanup_stale(set(track_ids))

            last_frame = frame.copy()

            if frame_number % frame_interval == 0:
                annotated = pipeline._annotate_frame(frame, boxes, track_ids)

                # Draw product bounding boxes (cyan) with matched SKU labels
                if is_product_recognition and product_tracker:
                    for pbox, pcls in zip(product_boxes, product_classes):
                        px1, py1, px2, py2 = map(int, pbox[:4])
                        cv2.rectangle(annotated, (px1, py1), (px2, py2), (255, 255, 0), 2)  # cyan in BGR
                        label = COCO_PRODUCT_NAMES.get(pcls, str(pcls))
                        # Check if we have a cached match for any associated person
                        for person_box, pid in zip(boxes, track_ids):
                            cached = product_tracker.get_cached_match(pid, pcls)
                            if cached:
                                top_match = cached[0]
                                label = f"{top_match['product_name']} ({top_match['confidence']:.0%})"
                                break
                        (tw, th_t), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                        pad = 3
                        pill = annotated.copy()
                        cv2.rectangle(pill, (px1 - pad, py1 - th_t - pad - 8),
                                      (px1 + tw + pad, py1 - 8 + baseline + pad), (0, 0, 0), -1)
                        cv2.addWeighted(pill, 0.6, annotated, 0.4, 0, annotated)
                        cv2.putText(annotated, label, (px1, py1 - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1, cv2.LINE_AA)

                if shrink_detector:
                    for box, tid in zip(boxes, track_ids):
                        if shrink_detector.is_flagged(tid):
                            x1, y1, x2, y2 = map(int, box)
                            cv2.rectangle(annotated, (x1-2, y1-2), (x2+2, y2+2), (0, 0, 255), 3)
                            label = "FLAGGED"
                            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                            cv2.rectangle(annotated, (x1, y2+2), (x1+tw+8, y2+th+10), (0, 0, 200), -1)
                            cv2.putText(annotated, label, (x1+4, y2+th+6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                _, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 70])
                b64 = base64.b64encode(buf).decode("utf-8")

                detections = []
                for box, tid in zip(boxes, track_ids):
                    det = {
                        "person_id": tid,
                        "bbox": [int(box[0]), int(box[1]), int(box[2]), int(box[3])],
                    }
                    if shrink_detector and shrink_detector.is_flagged(tid):
                        det["flagged"] = True
                    for zone in pipeline.zones:
                        d = pipeline.person_tracker.get_dwell(tid, zone.id)
                        if d > 0:
                            det["zone"] = zone.id
                            det["dwell_seconds"] = round(d, 1)
                            break
                    # Attach held products from product recognition
                    if is_product_recognition and product_tracker:
                        held = []
                        for pcls in pr_product_classes:
                            cached = product_tracker.get_cached_match(tid, pcls)
                            if cached:
                                held.append({
                                    "coco_class": pcls,
                                    "coco_label": COCO_PRODUCT_NAMES.get(pcls, str(pcls)),
                                    "matches": cached[:1],  # top match only for payload size
                                })
                        if held:
                            det["held_products"] = held
                    detections.append(det)

                zone_stats = {}
                for zone in pipeline.zones:
                    occ = sum(
                        1 for tid in track_ids
                        for j, b in enumerate(boxes)
                        if track_ids[j] == tid and zone.contains((b[0]+b[2])/2, b[3])
                    )
                    avg_d = 0
                    dwells = [pipeline.person_tracker.get_dwell(tid, zone.id) for tid in track_ids]
                    active = [d for d in dwells if d > 0]
                    if active:
                        avg_d = round(sum(active) / len(active), 1)
                    zone_stats[zone.id] = {"occupancy": occ, "avg_dwell": avg_d}

                frame_msg = {
                    "type": "frame",
                    "data": b64,
                    "frame_number": frame_number,
                    "total_frames": total_frames,
                    "detections": detections,
                    "zone_stats": zone_stats,
                }

                await websocket.send_json(frame_msg)

            await drain_queue()
            await asyncio.sleep(0)

    except (WebSocketDisconnect, Exception):
        pass
    finally:
        cap.release()
        conn.close()
        active_pipeline = None

        heatmap_b64 = None
        bullets = None
        stats = {}
        try:
            if last_frame is not None and all_foot_positions:
                heatmap_b64 = generate_heatmap(last_frame, all_foot_positions)
            stats = compute_run_stats(all_events, all_agent_results, frame_number, fps)
            bullets = await generate_llm_bullets(all_events, all_agent_results, frame_number, fps)
        except Exception:
            pass

        try:
            await drain_queue()
            await websocket.send_json({
                "type": "scenario_ended",
                "data": {
                    "frames_processed": frame_number,
                    "heatmap": heatmap_b64,
                    "summary": bullets,
                    "stats": stats,
                    "scenario_type": config.get("scenario_type", "dwell"),
                },
            })
        except Exception:
            pass


@app.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket):
    global pipeline_task, active_pipeline

    await websocket.accept()

    try:
        while True:
            msg = await websocket.receive_json()

            if msg.get("action") == "start":
                scenario_id = msg.get("scenario_id", "dwell_convenience_store")
                if active_pipeline:
                    active_pipeline.stop()
                    if pipeline_task:
                        pipeline_task.cancel()
                        try:
                            await pipeline_task
                        except (asyncio.CancelledError, Exception):
                            pass

                pipeline_task = asyncio.create_task(run_pipeline(websocket, scenario_id))

            elif msg.get("action") == "stop":
                if active_pipeline:
                    active_pipeline.stop()

    except WebSocketDisconnect:
        if active_pipeline:
            active_pipeline.stop()
    except Exception:
        if active_pipeline:
            active_pipeline.stop()


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    await websocket.accept()

    model = YOLO("yolov8s.pt")
    tracker = PersonTracker()
    zones: list[Zone] = []
    zone_counters: dict[str, dict[str, int]] = {}
    frame_number = 0

    def on_event(event):
        zid = event.get("zone_id", "")
        if zid not in zone_counters:
            zone_counters[zid] = {"entered": 0, "inside": 0, "exited": 0}
        if event["type"] == "zone_enter":
            zone_counters[zid]["entered"] += 1
            zone_counters[zid]["inside"] += 1
        elif event["type"] == "zone_exit":
            zone_counters[zid]["inside"] = max(0, zone_counters[zid]["inside"] - 1)
            zone_counters[zid]["exited"] += 1

    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)

            if msg.get("action") == "set_zones":
                zones = []
                zone_counters = {}
                tracker = PersonTracker()
                for i, z in enumerate(msg.get("zones", [])):
                    zid = z.get("id", f"zone_{i}")
                    fw = msg.get("frame_width", 640)
                    fh = msg.get("frame_height", 480)
                    pixel_poly = [[p[0] * fw, p[1] * fh] for p in z["polygon"]]
                    zones.append(Zone({
                        "id": zid,
                        "label": z.get("label", f"Zone {i}"),
                        "polygon": pixel_poly,
                        "dwell_threshold_seconds": z.get("dwell_threshold_seconds", 30),
                        "color": z.get("color", "#3B82F6"),
                    }))
                    zone_counters[zid] = {"entered": 0, "inside": 0, "exited": 0}
                continue

            if msg.get("action") == "clear_zones":
                zones = []
                zone_counters = {}
                tracker = PersonTracker()
                continue

            if msg.get("action") == "frame":
                frame_number += 1
                jpg_bytes = base64.b64decode(msg["data"])
                nparr = np.frombuffer(jpg_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                if frame is None:
                    continue

                h, w = frame.shape[:2]
                results = model.track(frame, persist=True, conf=0.4, verbose=False)

                ANIMAL_CLASSES = {14, 15, 16, 17, 18, 19}
                CARRIED_CLASSES = {24, 26, 28}

                all_boxes = results[0].boxes.xyxy.cpu().numpy() if results[0].boxes else np.empty((0, 4))
                all_cls = results[0].boxes.cls.int().cpu().tolist() if results[0].boxes else []
                all_ids = results[0].boxes.id.int().cpu().tolist() if results[0].boxes.id is not None else [None] * len(all_cls)
                class_names = model.names

                person_boxes = []
                person_ids: list[int] = []
                other_boxes = []
                other_cls_ids = []

                for box, cls, tid in zip(all_boxes, all_cls, all_ids):
                    if cls == 0 and tid is not None:
                        person_boxes.append(box)
                        person_ids.append(tid)
                    elif cls != 0:
                        other_boxes.append(box)
                        other_cls_ids.append(cls)

                person_boxes_np = np.array(person_boxes) if person_boxes else np.empty((0, 4))

                fps_est = 10.0
                for box, tid in zip(person_boxes_np, person_ids):
                    foot_x = (box[0] + box[2]) / 2
                    foot_y = box[3]
                    tracker.update(tid, zones, foot_x, foot_y, frame_number, fps_est, on_event)

                annotated = frame.copy()
                now = time.time()
                for zone in zones:
                    pulse_age = now - tracker.zone_pulse_times.get(zone.id, 0)
                    fill_alpha = 0.10 + (0.20 * max(0, 1.0 - pulse_age)) if pulse_age < 1.0 else 0.10
                    border_color = tuple(int(c * 0.6) for c in zone.color)
                    overlay = annotated.copy()
                    cv2.fillPoly(overlay, [zone.points], zone.color)
                    cv2.addWeighted(overlay, fill_alpha, annotated, 1.0 - fill_alpha, 0, annotated)
                    cv2.polylines(annotated, [zone.points], True, border_color, 2)
                    centroid = zone.points.mean(axis=0).astype(int)
                    cv2.putText(annotated, zone.label, (centroid[0] - 40, centroid[1] - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, border_color, 1, cv2.LINE_AA)
                    cnt = zone_counters.get(zone.id, {})
                    inside = cnt.get("inside", 0)
                    if inside > 0:
                        cv2.putText(annotated, f"{inside} in zone",
                                    (centroid[0] - 40, centroid[1] + 15),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, border_color, 1, cv2.LINE_AA)

                for box, cls in zip(other_boxes, other_cls_ids):
                    x1, y1, x2, y2 = map(int, box)
                    if cls in ANIMAL_CLASSES:
                        color = (0, 255, 255)
                    elif cls in CARRIED_CLASSES:
                        color = (0, 165, 255)
                    else:
                        color = (255, 180, 0)
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                    label = class_names.get(cls, str(cls))
                    (tw, th_t), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                    lx, ly = x1, y1 - 8
                    pad = 3
                    pill = annotated.copy()
                    cv2.rectangle(pill, (lx - pad, ly - th_t - pad), (lx + tw + pad, ly + baseline + pad), (0, 0, 0), -1)
                    cv2.addWeighted(pill, 0.6, annotated, 0.4, 0, annotated)
                    cv2.putText(annotated, label, (lx, ly), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)

                for box, tid in zip(person_boxes_np, person_ids):
                    x1, y1, x2, y2 = map(int, box)
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    label = f"ID:{tid}"
                    for zone in zones:
                        dwell = tracker.get_dwell(tid, zone.id)
                        if dwell > 0:
                            label += f" | {zone.label}: {dwell:.0f}s"
                    (tw, th_t), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
                    lx, ly = x1, y1 - 10
                    pad = 4
                    pill = annotated.copy()
                    cv2.rectangle(pill, (lx - pad, ly - th_t - pad), (lx + tw + pad, ly + baseline + pad), (0, 0, 0), -1)
                    cv2.addWeighted(pill, 0.6, annotated, 0.4, 0, annotated)
                    cv2.putText(annotated, label, (lx, ly), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                _, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 70])
                b64 = base64.b64encode(buf).decode("utf-8")

                detections = []
                for box, tid in zip(person_boxes_np, person_ids):
                    det: dict = {"person_id": tid, "bbox": [int(box[0]), int(box[1]), int(box[2]), int(box[3])]}
                    for zone in zones:
                        d = tracker.get_dwell(tid, zone.id)
                        if d > 0:
                            det["zone"] = zone.id
                            det["dwell_seconds"] = round(d, 1)
                            break
                    detections.append(det)

                await websocket.send_json({
                    "type": "frame",
                    "data": b64,
                    "detections": detections,
                    "zone_counters": zone_counters,
                })

    except WebSocketDisconnect:
        pass
    except Exception:
        pass
