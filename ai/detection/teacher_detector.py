"""
YOLOv8-Pose Teacher vs. Student/Guest Detector with 5-Minute Presence Hold.
- Standing upright continuously for >= 2.0 seconds confirms TEACHER and activates a 5-minute (300s) hold.
- During the 5-minute hold, TEACHER status remains locked even if the teacher sits down or moves behind a podium.
- Seated individuals or people standing < 2.0s when no hold is active are labeled STUDENT / GUEST.
"""
import math
import os
import time
import numpy as np


def _iou(box_a, box_b) -> float:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    area_a = max(1, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(1, (bx2 - bx1) * (by2 - by1))
    return inter / float(area_a + area_b - inter)


def _angle_deg(a, b, c) -> float:
    ba = (a[0] - b[0], a[1] - b[1])
    bc = (c[0] - b[0], c[1] - b[1])
    norm = math.hypot(*ba) * math.hypot(*bc)
    if norm < 1e-5:
        return 0.0
    cos_val = max(-1.0, min(1.0, (ba[0] * bc[0] + ba[1] * bc[1]) / norm))
    return math.degrees(math.acos(cos_val))


class TeacherDetector:
    def __init__(
        self,
        weights_path: str = "ai/models/teacher_yolo.pt",
        conf_threshold: float = 0.25,
        min_standing_seconds: float = 2.0,
        hold_seconds: float = 300.0,
    ):
        self.weights_path = weights_path
        self.conf_threshold = conf_threshold
        self.min_standing_seconds = min_standing_seconds
        self.hold_seconds = hold_seconds
        self.model = None
        self.using_custom_weights = False
        self._tracks = []

        # 5-minute hold state
        self._hold_until = 0.0
        self._held_bbox = None
        self._held_conf = 90.0

        try:
            from ultralytics import YOLO
            if os.path.exists(weights_path):
                self.model = YOLO(weights_path)
                self.using_custom_weights = True
            else:
                self.model = YOLO("yolov8n-pose.pt")
        except Exception as exc:
            print(f"[AI Detector] Warning: Ultralytics model not loaded ({exc}).")

    @staticmethod
    def confidence_color(confidence_pct: float | None) -> str:
        if confidence_pct is None:
            return "N/A"
        if confidence_pct >= 90.0:
            return "Green"
        if confidence_pct >= 70.0:
            return "Yellow"
        return "Red"

    def _is_standing_pose(self, bbox, kpts_xy, kpts_conf, frame_h: int) -> bool:
        x1, y1, x2, y2 = bbox
        w = max(1, x2 - x1)
        h = max(1, y2 - y1)
        aspect = h / float(w)
        height_ratio = h / float(max(1, frame_h))

        if kpts_xy is not None and kpts_conf is not None and len(kpts_xy) >= 17:
            for hip_i, knee_i, ankle_i in ((11, 13, 15), (12, 14, 16)):
                if kpts_conf[hip_i] > 0.35 and kpts_conf[knee_i] > 0.35 and kpts_conf[ankle_i] > 0.35:
                    knee_angle = _angle_deg(kpts_xy[hip_i], kpts_xy[knee_i], kpts_xy[ankle_i])
                    vertical_leg = abs(kpts_xy[ankle_i][1] - kpts_xy[hip_i][1]) > (0.35 * h)
                    if knee_angle >= 150.0 and vertical_leg:
                        return True
                    if knee_angle < 130.0:
                        return False

            for sh_i, hip_i in ((5, 11), (6, 12)):
                if kpts_conf[sh_i] > 0.4 and kpts_conf[hip_i] > 0.4:
                    torso_dy = kpts_xy[hip_i][1] - kpts_xy[sh_i][1]
                    if torso_dy > 0.12 * frame_h and aspect >= 1.25:
                        return True

        return aspect >= 1.30 and height_ratio >= 0.22

    def detect_frame(self, frame: np.ndarray) -> dict:
        if self.model is None:
            return {
                "teacher_present": False,
                "confidence": None,
                "confidence_display": "N/A",
                "confidence_color": "N/A",
                "bbox": None,
                "stand_seconds": 0.0,
                "hold_remaining": 0,
                "people": [],
            }

        now = time.monotonic()
        frame_h = frame.shape[0]
        results = self.model.predict(frame, classes=[0], conf=self.conf_threshold, imgsz=640, verbose=False)

        raw_people = []
        for r in results:
            if r.boxes is None:
                continue
            has_kpts = getattr(r, "keypoints", None) is not None and r.keypoints is not None
            for idx, box in enumerate(r.boxes):
                conf_pct = round(float(box.conf[0].item()) * 100.0, 2)
                bbox = [int(v) for v in box.xyxy[0].tolist()]
                kpts_xy = r.keypoints.xy[idx].tolist() if has_kpts else None
                kpts_conf = r.keypoints.conf[idx].tolist() if (has_kpts and r.keypoints.conf is not None) else None
                raw_people.append((bbox, conf_pct, kpts_xy, kpts_conf))

        self._tracks = [t for t in self._tracks if (now - t["last_seen"]) <= 1.5]

        classified_people = []
        active_standing_teacher = None

        for bbox, conf_pct, kpts_xy, kpts_conf in raw_people:
            standing = self._is_standing_pose(bbox, kpts_xy, kpts_conf, frame_h)

            matched = None
            best_score = 0.30
            for tr in self._tracks:
                score = _iou(bbox, tr["bbox"])
                if score > best_score:
                    best_score = score
                    matched = tr

            if matched is not None:
                matched["bbox"] = bbox
                matched["last_seen"] = now
                if standing:
                    if matched["stand_start"] is None:
                        matched["stand_start"] = now
                else:
                    matched["stand_start"] = None
                track = matched
            else:
                track = {
                    "bbox": bbox,
                    "stand_start": now if standing else None,
                    "last_seen": now,
                }
                self._tracks.append(track)

            stand_duration = (now - track["stand_start"]) if (standing and track["stand_start"] is not None) else 0.0
            is_standing_teacher = standing and (stand_duration >= self.min_standing_seconds)

            if is_standing_teacher:
                # Trigger or refresh the 5-minute (300s) teacher hold
                self._hold_until = now + self.hold_seconds
                self._held_bbox = bbox
                self._held_conf = conf_pct
                if active_standing_teacher is None or conf_pct > active_standing_teacher["confidence"]:
                    active_standing_teacher = {
                        "bbox": bbox,
                        "confidence": conf_pct,
                        "stand_seconds": round(stand_duration, 1),
                    }

            classified_people.append({
                "bbox": bbox,
                "confidence": conf_pct,
                "confidence_display": f"{conf_pct:.1f}%",
                "role": "TEACHER" if is_standing_teacher else "STUDENT / GUEST",
                "is_teacher": is_standing_teacher,
                "standing": standing,
                "stand_seconds": round(stand_duration, 1),
            })

        hold_remaining = max(0, int(round(self._hold_until - now)))

        # If hold is active and no person is currently marked TEACHER in frame, keep the closest person locked as TEACHER
        if hold_remaining > 0 and active_standing_teacher is None and self._held_bbox is not None and classified_people:
            best_idx = max(range(len(classified_people)), key=lambda i: _iou(classified_people[i]["bbox"], self._held_bbox))
            if _iou(classified_people[best_idx]["bbox"], self._held_bbox) >= 0.25:
                self._held_bbox = classified_people[best_idx]["bbox"]
                classified_people[best_idx]["is_teacher"] = True
                classified_people[best_idx]["role"] = "TEACHER"

        if active_standing_teacher is not None or hold_remaining > 0:
            ref = active_standing_teacher or {
                "bbox": self._held_bbox,
                "confidence": self._held_conf,
                "stand_seconds": 0.0,
            }
            return {
                "teacher_present": True,
                "confidence": ref["confidence"],
                "confidence_display": f"{ref['confidence']:.1f}%",
                "confidence_color": self.confidence_color(ref["confidence"]),
                "bbox": ref["bbox"],
                "stand_seconds": ref["stand_seconds"],
                "hold_remaining": hold_remaining,
                "people": classified_people,
            }

        return {
            "teacher_present": False,
            "confidence": None,
            "confidence_display": "N/A",
            "confidence_color": "N/A",
            "bbox": None,
            "stand_seconds": 0.0,
            "hold_remaining": 0,
            "people": classified_people,
        }
