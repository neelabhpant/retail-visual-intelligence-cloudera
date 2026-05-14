import time
from collections import deque
from datetime import datetime, timezone
from typing import Callable

from backend.cv_pipeline import Zone


class ShrinkDetector:
    def __init__(self, zones: list[Zone], shrink_config: dict,
                 event_callback: Callable, fps: float = 30.0):
        self.zones = zones
        self.fps = fps
        self.event_callback = event_callback

        self.posture_ratio_threshold = shrink_config.get("posture_ratio_threshold", 0.35)
        self.posture_window_frames = shrink_config.get("posture_window_frames", 90)
        self.min_dwell_for_flag = shrink_config.get("min_dwell_for_flag", 6)
        self.checkout_bypass_enabled = shrink_config.get("checkout_bypass_enabled", True)
        self.deep_crouch_threshold = shrink_config.get("deep_crouch_threshold", 1.3)
        self.exit_approach_y_threshold = shrink_config.get("exit_approach_y_threshold", 700)

        self.zone_by_id: dict[str, Zone] = {z.id: z for z in zones}
        self.product_zones = [z for z in zones if "product" in z.id.lower() or "aisle" in z.label.lower()]
        self.checkout_zones = [z for z in zones if "checkout" in z.id.lower() or "checkout" in z.label.lower()]
        self.exit_zones = [z for z in zones if "exit" in z.id.lower() or "exit" in z.label.lower()]

        self.ratio_history: dict[int, deque] = {}
        self.person_zone_history: dict[int, list[str]] = {}
        self.person_dwell_in_product: dict[int, float] = {}
        self.person_first_frame: dict[int, int] = {}
        self.person_positions: dict[int, deque] = {}
        self.flagged_persons: dict[int, dict] = {}
        self.suspicious_fired: set[int] = set()
        self.linked_ids: dict[int, int] = {}

    def _get_canonical_id(self, person_id: int) -> int:
        return self.linked_ids.get(person_id, person_id)

    def _try_link_identity(self, person_id: int, foot_x: float, foot_y: float, frame_number: int):
        if person_id in self.linked_ids:
            return
        if person_id in self.person_first_frame and frame_number - self.person_first_frame[person_id] > 10:
            return

        best_match = None
        best_dist = 250.0

        for old_id, positions in self.person_positions.items():
            if old_id == person_id:
                continue
            if not positions:
                continue
            old_first = self.person_first_frame.get(old_id, 0)
            my_first = self.person_first_frame.get(person_id, frame_number)
            if abs(old_first - my_first) < 5:
                continue
            last_frame, last_x, last_y = positions[-1]
            gap = frame_number - last_frame
            if -30 <= gap <= 120:
                dist = ((foot_x - last_x) ** 2 + (foot_y - last_y) ** 2) ** 0.5
                if dist < best_dist:
                    best_dist = dist
                    best_match = old_id

        if best_match is not None:
            self.linked_ids[person_id] = best_match
            if best_match in self.ratio_history:
                if person_id not in self.ratio_history:
                    self.ratio_history[person_id] = deque(maxlen=self.posture_window_frames)
                self.ratio_history[person_id].extendleft(reversed(self.ratio_history[best_match]))
            if best_match in self.person_zone_history:
                if person_id not in self.person_zone_history:
                    self.person_zone_history[person_id] = []
                old_zones = self.person_zone_history[best_match]
                new_zones = self.person_zone_history[person_id]
                merged = list(old_zones)
                for z in new_zones:
                    if not merged or merged[-1] != z:
                        merged.append(z)
                self.person_zone_history[person_id] = merged
            if best_match in self.person_dwell_in_product:
                self.person_dwell_in_product[person_id] = max(
                    self.person_dwell_in_product.get(person_id, 0),
                    self.person_dwell_in_product[best_match]
                )
            if best_match in self.suspicious_fired:
                self.suspicious_fired.add(person_id)
                if best_match in self.flagged_persons:
                    self.flagged_persons[person_id] = self.flagged_persons[best_match]

    def update(self, person_id: int, box, frame_number: int,
               zone_entries: dict, foot_x: float, foot_y: float):
        if person_id not in self.person_first_frame:
            self.person_first_frame[person_id] = frame_number

        self._try_link_identity(person_id, foot_x, foot_y, frame_number)

        if person_id not in self.person_positions:
            self.person_positions[person_id] = deque(maxlen=300)
        self.person_positions[person_id].append((frame_number, foot_x, foot_y))

        x1, y1, x2, y2 = box
        bw = max(float(x2 - x1), 1.0)
        bh = float(y2 - y1)
        hw_ratio = bh / bw

        if person_id not in self.ratio_history:
            self.ratio_history[person_id] = deque(maxlen=self.posture_window_frames)
        self.ratio_history[person_id].append((frame_number, hw_ratio))

        current_zone_id = None
        for z in self.zones:
            if z.contains(foot_x, foot_y):
                current_zone_id = z.id
                break

        if person_id not in self.person_zone_history:
            self.person_zone_history[person_id] = []
        history = self.person_zone_history[person_id]
        if current_zone_id and (not history or history[-1] != current_zone_id):
            history.append(current_zone_id)

        in_product = any(z.contains(foot_x, foot_y) for z in self.product_zones)
        if in_product:
            for z in self.product_zones:
                key = (person_id, z.id)
                if key in zone_entries:
                    dwell = time.time() - zone_entries[key]
                    self.person_dwell_in_product[person_id] = dwell
                    break

        posture_score = self._compute_posture_score(person_id)
        deep_crouch = self._check_deep_crouch(person_id)
        moving_toward_exit = self._check_exit_trajectory(person_id, foot_x, foot_y)
        checkout_bypass = self._check_checkout_bypass(person_id, current_zone_id)

        dwell = self.person_dwell_in_product.get(person_id, 0)
        extended_dwell = dwell >= self.min_dwell_for_flag

        signals = []
        score = 0.0

        if extended_dwell:
            signals.append("extended_dwell")
            score += 1.0
        if posture_score >= self.posture_ratio_threshold:
            signals.append("posture_change")
            score += posture_score
        if deep_crouch:
            signals.append("deep_crouch")
            score += 1.5
        if checkout_bypass:
            signals.append("checkout_bypass")
            score += 4.0
        if moving_toward_exit and not checkout_bypass:
            signals.append("exit_approach")
            score += 2.5

        has_exit_signal = checkout_bypass or moving_toward_exit

        canonical = self._get_canonical_id(person_id)
        already_fired = person_id in self.suspicious_fired or canonical in self.suspicious_fired

        if not already_fired and has_exit_signal and score >= 3.5 and len(signals) >= 2:
            self.suspicious_fired.add(person_id)
            self.suspicious_fired.add(canonical)

            product_zone = None
            for z in self.product_zones:
                if z.contains(foot_x, foot_y):
                    product_zone = z
                    break
            if not product_zone and self.product_zones:
                product_zone = self.product_zones[0]

            ratios = list(self.ratio_history.get(person_id, []))
            max_ratio = max((r for _, r in ratios), default=0) if ratios else 0
            min_ratio = min((r for _, r in ratios), default=0) if ratios else 0

            event = {
                "type": "suspicious_behavior",
                "person_id": person_id,
                "zone_id": product_zone.id if product_zone else "unknown",
                "zone_label": product_zone.label if product_zone else "Unknown",
                "signals": signals,
                "dwell_seconds": round(dwell, 1),
                "posture_ratio_range": [round(min_ratio, 2), round(max_ratio, 2)],
                "zone_path": self.person_zone_history.get(person_id, []),
                "risk_score": round(score, 1),
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                "frame_number": frame_number,
            }

            self.flagged_persons[person_id] = event
            self.event_callback(event)

        if person_id in self.flagged_persons:
            self.flagged_persons[person_id]["last_frame"] = frame_number
            self.flagged_persons[person_id]["last_zone"] = current_zone_id
            self.flagged_persons[person_id]["dwell_seconds"] = round(dwell, 1)

    def _compute_posture_score(self, person_id: int) -> float:
        ratios = self.ratio_history.get(person_id)
        if not ratios or len(ratios) < 10:
            return 0.0

        ratio_vals = [r for _, r in ratios]
        max_r = max(ratio_vals)
        min_r = min(ratio_vals)

        if max_r > 0:
            return (max_r - min_r) / max_r
        return 0.0

    def _check_deep_crouch(self, person_id: int) -> bool:
        ratios = self.ratio_history.get(person_id)
        if not ratios or len(ratios) < 5:
            return False
        recent = [r for _, r in list(ratios)[-30:]]
        return min(recent) < self.deep_crouch_threshold

    def _check_exit_trajectory(self, person_id: int, foot_x: float, foot_y: float) -> bool:
        positions = self.person_positions.get(person_id)
        if not positions or len(positions) < 20:
            return False
        recent = list(positions)[-20:]
        y_start = recent[0][2]
        y_end = recent[-1][2]
        moving_down = (y_end - y_start) > 150
        near_exit_region = foot_y > self.exit_approach_y_threshold
        in_exit = any(z.contains(foot_x, foot_y) for z in self.exit_zones)
        return moving_down and near_exit_region and in_exit

    def _check_checkout_bypass(self, person_id: int, current_zone_id: str | None) -> bool:
        if not self.checkout_bypass_enabled:
            return False
        history = self.person_zone_history.get(person_id, [])
        if not history:
            return False

        was_in_product = any(
            any(z.id == zid for z in self.product_zones)
            for zid in history
        )
        is_in_exit = current_zone_id and any(z.id == current_zone_id for z in self.exit_zones)
        was_in_checkout = any(
            any(z.id == zid for z in self.checkout_zones)
            for zid in history
        )

        return was_in_product and is_in_exit and not was_in_checkout

    def get_flagged_persons(self) -> dict[int, dict]:
        return self.flagged_persons

    def is_flagged(self, person_id: int) -> bool:
        if person_id in self.flagged_persons:
            return True
        canonical = self._get_canonical_id(person_id)
        if canonical in self.flagged_persons:
            return True
        for new_id, old_id in self.linked_ids.items():
            if old_id == person_id and new_id in self.flagged_persons:
                return True
        return False
