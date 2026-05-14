import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np
from shapely.geometry import Point, Polygon
from ultralytics import YOLO


class Zone:
    def __init__(self, zone_config: dict):
        self.id = zone_config["id"]
        self.label = zone_config["label"]
        self.polygon = Polygon(zone_config["polygon"])
        self.points = np.array(zone_config["polygon"], dtype=np.int32)
        self.dwell_threshold = zone_config["dwell_threshold_seconds"]
        self.color = tuple(int(zone_config.get("color", "#3B82F6").lstrip("#")[i:i+2], 16) for i in (4, 2, 0))

    def contains(self, x: float, y: float) -> bool:
        return self.polygon.contains(Point(x, y))


class PersonTracker:
    HYSTERESIS_FRAMES = 30

    def __init__(self):
        self.zone_entries: dict[tuple[int, str], float] = {}
        self.threshold_fired: set[tuple[int, str]] = set()
        self.last_dwell_update: dict[tuple[int, str], float] = {}
        self.zone_pulse_times: dict[str, float] = {}
        self.exit_counters: dict[tuple[int, str], int] = {}

    @staticmethod
    def _resolve_zone(zones: list[Zone], foot_x: float, foot_y: float) -> set[str]:
        hits: list[Zone] = [z for z in zones if z.contains(foot_x, foot_y)]
        if len(hits) <= 1:
            return {z.id for z in hits}
        hits.sort(key=lambda z: z.polygon.area)
        return {hits[0].id}

    def update(self, person_id: int, zones: list[Zone], foot_x: float, foot_y: float,
               frame_number: int, fps: float, event_callback: Callable):
        current_time = time.time()
        timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")

        active_zone_ids = self._resolve_zone(zones, foot_x, foot_y)

        for zone in zones:
            key = (person_id, zone.id)
            in_zone = zone.id in active_zone_ids

            if in_zone:
                self.exit_counters.pop(key, None)

            if in_zone and key not in self.zone_entries:
                self.zone_entries[key] = current_time
                self.last_dwell_update[key] = current_time
                self.zone_pulse_times[zone.id] = current_time
                event_callback({
                    "type": "zone_enter",
                    "person_id": person_id,
                    "zone_id": zone.id,
                    "zone_label": zone.label,
                    "timestamp": timestamp,
                    "frame_number": frame_number,
                })

            elif in_zone and key in self.zone_entries:
                dwell = current_time - self.zone_entries[key]

                if current_time - self.last_dwell_update.get(key, 0) >= 5.0:
                    self.last_dwell_update[key] = current_time
                    event_callback({
                        "type": "dwell_update",
                        "person_id": person_id,
                        "zone_id": zone.id,
                        "zone_label": zone.label,
                        "dwell_seconds": round(dwell, 1),
                        "timestamp": timestamp,
                        "frame_number": frame_number,
                    })

                if dwell >= zone.dwell_threshold and key not in self.threshold_fired:
                    self.threshold_fired.add(key)
                    self.zone_pulse_times[zone.id] = current_time
                    event_callback({
                        "type": "dwell_threshold",
                        "person_id": person_id,
                        "zone_id": zone.id,
                        "zone_label": zone.label,
                        "dwell_seconds": round(dwell, 1),
                        "timestamp": timestamp,
                        "frame_number": frame_number,
                    })

            elif not in_zone and key in self.zone_entries:
                count = self.exit_counters.get(key, 0) + 1
                self.exit_counters[key] = count
                if count >= self.HYSTERESIS_FRAMES:
                    dwell = current_time - self.zone_entries[key]
                    event_callback({
                        "type": "zone_exit",
                        "person_id": person_id,
                        "zone_id": zone.id,
                        "zone_label": zone.label,
                        "total_dwell_seconds": round(dwell, 1),
                        "timestamp": timestamp,
                        "frame_number": frame_number,
                    })
                    del self.zone_entries[key]
                    self.threshold_fired.discard(key)
                    self.last_dwell_update.pop(key, None)
                    self.exit_counters.pop(key, None)

    def get_dwell(self, person_id: int, zone_id: str) -> float:
        key = (person_id, zone_id)
        if key in self.zone_entries:
            return time.time() - self.zone_entries[key]
        return 0.0


class CVPipeline:
    def __init__(self, video_path: str, zone_config: Optional[dict] = None,
                 model_path: str = "yolov8s.pt", confidence: float = 0.5,
                 event_callback: Optional[Callable] = None,
                 frame_callback: Optional[Callable] = None):
        self.video_path = video_path
        self.model = YOLO(model_path)
        self.confidence = confidence
        self.event_callback = event_callback or self._default_event_callback
        self.frame_callback = frame_callback
        self.person_tracker = PersonTracker()
        self.running = False

        self.zones: list[Zone] = []
        if zone_config and "zones" in zone_config:
            self.zones = [Zone(z) for z in zone_config["zones"]]

    @staticmethod
    def _default_event_callback(event: dict):
        print(json.dumps(event, indent=2))

    def _annotate_frame(self, frame: np.ndarray, boxes: np.ndarray,
                        track_ids: list[int]) -> np.ndarray:
        annotated = frame.copy()
        now = time.time()

        for zone in self.zones:
            pulse_age = now - self.person_tracker.zone_pulse_times.get(zone.id, 0)
            if pulse_age < 1.0:
                t = 1.0 - pulse_age
                fill_alpha = 0.10 + 0.20 * t
                border_thick = 2 + int(2 * t)
                border_color = tuple(min(255, int(c + (255 - c) * t * 0.5)) for c in zone.color)
            else:
                fill_alpha = 0.10
                border_thick = 2
                border_color = tuple(int(c * 0.6) for c in zone.color)

            overlay = annotated.copy()
            cv2.fillPoly(overlay, [zone.points], zone.color)
            cv2.addWeighted(overlay, fill_alpha, annotated, 1.0 - fill_alpha, 0, annotated)
            cv2.polylines(annotated, [zone.points], True, border_color, border_thick)

            centroid = zone.points.mean(axis=0).astype(int)
            cv2.putText(annotated, zone.label, (centroid[0] - 60, centroid[1] - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, border_color, 1, cv2.LINE_AA)

            occupancy = sum(
                1 for tid in track_ids
                for i, b in enumerate(boxes)
                if track_ids[i] == tid and zone.contains((b[0] + b[2]) / 2, b[3])
            )
            if occupancy > 0:
                cv2.putText(annotated, f"{occupancy} in zone",
                            (centroid[0] - 60, centroid[1] + 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, border_color, 1, cv2.LINE_AA)

        for i, (box, tid) in enumerate(zip(boxes, track_ids)):
            x1, y1, x2, y2 = map(int, box)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)

            foot_x, foot_y = (x1 + x2) / 2, y2
            label = f"ID:{tid}"
            for zone in self.zones:
                dwell = self.person_tracker.get_dwell(tid, zone.id)
                if dwell > 0:
                    label += f" | {zone.label}: {dwell:.0f}s"

            (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
            lx, ly = x1, y1 - 10
            pad = 4
            overlay_pill = annotated.copy()
            cv2.rectangle(overlay_pill, (lx - pad, ly - th - pad), (lx + tw + pad, ly + baseline + pad), (0, 0, 0), -1)
            cv2.addWeighted(overlay_pill, 0.6, annotated, 0.4, 0, annotated)
            cv2.putText(annotated, label, (lx, ly),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        return annotated

    def process(self):
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video: {self.video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        frame_number = 0
        self.running = True

        print(f"Processing video: {self.video_path}")
        print(f"FPS: {fps}, Zones: {len(self.zones)}")

        try:
            while self.running:
                ret, frame = cap.read()
                if not ret:
                    break

                frame_number += 1

                results = self.model.track(frame, persist=True, classes=[0],
                                           conf=self.confidence, verbose=False)

                boxes = np.empty((0, 4))
                track_ids = []

                if results[0].boxes.id is not None:
                    track_ids = results[0].boxes.id.int().cpu().tolist()
                    boxes = results[0].boxes.xyxy.cpu().numpy()

                    for box, tid in zip(boxes, track_ids):
                        foot_x = (box[0] + box[2]) / 2
                        foot_y = box[3]
                        self.person_tracker.update(tid, self.zones, foot_x, foot_y,
                                                   frame_number, fps, self.event_callback)

                annotated = self._annotate_frame(frame, boxes, track_ids)

                if self.frame_callback:
                    self.frame_callback(annotated, frame_number)

                cv2.imshow("Retail Visual Intelligence", annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

        finally:
            self.running = False
            cap.release()
            cv2.destroyAllWindows()

    def stop(self):
        self.running = False


def show_first_frame(video_path: str):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    ret, frame = cap.read()
    cap.release()

    if not ret:
        raise RuntimeError("Cannot read first frame")

    h, w = frame.shape[:2]
    print(f"Frame dimensions: {w}x{h}")

    save_path = Path(video_path).parent / "first_frame.jpg"
    cv2.imwrite(str(save_path), frame)
    print(f"First frame saved to: {save_path}")

    cv2.imshow("First Frame — Press any key to close", frame)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    return str(save_path)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Retail CV Pipeline")
    parser.add_argument("--video", required=True, help="Path to video file")
    parser.add_argument("--config", help="Path to zone config JSON")
    parser.add_argument("--show-frame", action="store_true",
                        help="Show first frame and save it for zone coordinate planning")
    args = parser.parse_args()

    if args.show_frame:
        show_first_frame(args.video)
    else:
        zone_config = None
        if args.config:
            with open(args.config) as f:
                zone_config = json.load(f)

        pipeline = CVPipeline(
            video_path=args.video,
            zone_config=zone_config,
        )
        pipeline.process()
