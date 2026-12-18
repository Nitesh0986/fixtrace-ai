import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
import cv2
import numpy as np

from app.core.config import get_settings
from app.utils.image_processing import load_cv_image, preprocess_image

logger = logging.getLogger("fixtrace.vision")

# Maps expected intervention types to specialized OpenCV + ML detection strategies
SIGN_TYPES = {"speed_limit_sign", "warning_sign", "chevron_sign", "traffic_sign"}

INDIAN_INFRASTRUCTURE_PROFILES = {
    "speed_limit_sign": "IRC-67 Circular Red-Border Regulatory Speed Limit Sign",
    "warning_sign": "IRC-67 Triangular Red-Border / Yellow Cautionary Sign",
    "chevron_sign": "IRC-67 Yellow-Black Sequential Curve Chevron Board",
    "traffic_sign": "General Highway Regulatory / Warning Sign",
    "road_markings": "IRC-35 Thermoplastic Edge & Centerline Markings",
    "pedestrian_crossing": "IRC-35 High-Contrast Zebra Pedestrian Crossing",
    "crash_barrier": "IRC-119 Galvanized W-Beam Roadside Crash Barrier",
    "rumble_strips": "IRC-99 Transverse Speed-Calming Rumble Strip Array",
    "streetlight": "Highway & Junction High-Mast / Pole Luminaire",
}


class RoadVisionDetector:
    """
    Modular road-infrastructure CV inspector separating:
    1. ML Object Detection: Custom Indian road model (when trained weights exist)
       or pretrained Ultralytics YOLOv8n (COCO traffic classes).
    2. Heuristic Feature Localization: Deterministic OpenCV color, contour,
       stripe-periodicity, guardrail, and luminaire region candidates.
    3. Visual Condition Estimation: Separate saturation/edge/alignment grading.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self._yolo_model = None
        self._yolo_attempted = False
        self.has_custom_indian_model = False
        self.model_name = "OpenCV-Road-Heuristic-Inspector"
        self.model_version = "1.1.0"

    def get_model_status(self) -> Dict[str, Any]:
        custom_path = Path(self.settings.CUSTOM_INDIAN_MODEL_PATH)
        coco_path = Path(self.settings.YOLO_MODEL_PATH)
        registry_path = custom_path.parent / "model_registry.json"

        custom_exists = custom_path.exists()
        coco_exists = coco_path.exists()
        validated_real = False
        dataset_source = "Deterministic OpenCV Heuristic Analyzers (No trained Indian road ML dataset)"

        if custom_exists and registry_path.exists():
            try:
                reg = json.loads(registry_path.read_text(encoding="utf-8"))
                validated_real = bool(reg.get("validated_on_real_indian_roads", False))
                dataset_source = reg.get("dataset_source", dataset_source)
                if reg.get("model_version"):
                    self.model_version = str(reg["model_version"])
            except Exception:
                pass

        if custom_exists:
            validation_status = "validated_indian_roads" if validated_real else "custom_trained_unvalidated_field"
            model_source = "custom_indian_yolo"
        elif coco_exists and self.settings.ENABLE_YOLO:
            validation_status = "coco_baseline_unvalidated_indian_roads"
            model_source = "coco_yolo_plus_opencv"
        else:
            validation_status = "unvalidated_opencv_heuristic_fallback"
            model_source = "opencv_heuristic_fallback"

        return {
            "model_name": self.model_name,
            "model_version": self.model_version,
            "model_source": model_source,
            "custom_indian_model_available": custom_exists,
            "coco_yolo_available": coco_exists,
            "opencv_fallback_active": True,
            "yolo_enabled": self.settings.ENABLE_YOLO,
            "validated_on_real_indian_roads": validated_real,
            "dataset_validation_status": validation_status,
            "dataset_source": dataset_source,
            "supported_classes": list(INDIAN_INFRASTRUCTURE_PROFILES.keys()),
        }

    def _get_yolo(self):
        if self._yolo_attempted:
            return self._yolo_model
        self._yolo_attempted = True
        if not self.settings.ENABLE_YOLO:
            return None
        try:
            from ultralytics import YOLO

            custom_path = Path(self.settings.CUSTOM_INDIAN_MODEL_PATH)
            coco_path = Path(self.settings.YOLO_MODEL_PATH)
            if custom_path.exists():
                self._yolo_model = YOLO(str(custom_path))
                self.has_custom_indian_model = True
                self.model_name = "FIXTRACE-IndiaRoads-YOLO + OpenCV"
            elif coco_path.exists():
                self._yolo_model = YOLO(str(coco_path))
                self.model_name = "YOLOv8n-COCO + OpenCV-Heuristics"
            else:
                logger.info(
                    "No YOLO weights at %s or %s; running deterministic OpenCV road-feature localization.",
                    custom_path,
                    coco_path,
                )
        except Exception as exc:
            logger.warning("YOLO initialization unavailable, using OpenCV fallback: %s", exc)
            self._yolo_model = None
        return self._yolo_model

    def _run_yolo_detections(self, bgr_img: np.ndarray) -> List[Dict[str, Any]]:
        model = self._get_yolo()
        if model is None:
            return []
        results_out: List[Dict[str, Any]] = []
        try:
            preds = model.predict(
                bgr_img,
                conf=self.settings.YOLO_CONFIDENCE_THRESHOLD,
                verbose=False,
            )
            relevant_names = {
                "stop sign": "traffic_sign",
                "traffic light": "traffic_signal",
                "person": "pedestrian_context",
                "car": "vehicle_context",
                "truck": "vehicle_context",
                "bus": "vehicle_context",
                "motorcycle": "vehicle_context",
            }
            for r in preds:
                names = r.names
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    cls_name = names.get(cls_id, str(cls_id))
                    conf = float(box.conf[0])
                    if cls_name in relevant_names:
                        xyxy = [round(float(v), 1) for v in box.xyxy[0].tolist()]
                        results_out.append(
                            {
                                "object": relevant_names[cls_name],
                                "raw_label": cls_name,
                                "confidence": round(conf, 3),
                                "visible_condition": "detected_by_yolo",
                                "bbox": xyxy,
                                "source": "ultralytics_yolov8n",
                            }
                        )
        except Exception as exc:
            logger.warning("YOLO inference failed: %s", exc)
        return results_out

    def _detect_signage(self, prep: Dict[str, Any], expected_type: str) -> List[Dict[str, Any]]:
        """Detect red/yellow/blue traffic sign candidates via HSV + contour geometry."""
        bgr = prep["bgr"]
        hsv = prep["hsv"]
        h, w = bgr.shape[:2]
        detections: List[Dict[str, Any]] = []

        # Red border/stop/speed-limit mask (HSV wraps around 0 and 180)
        red_mask1 = cv2.inRange(hsv, np.array([0, 75, 55]), np.array([12, 255, 255]))
        red_mask2 = cv2.inRange(hsv, np.array([165, 75, 55]), np.array([180, 255, 255]))
        red_mask = cv2.bitwise_or(red_mask1, red_mask2)

        # Yellow/amber warning & chevron sign mask
        yellow_mask = cv2.inRange(hsv, np.array([15, 85, 80]), np.array([36, 255, 255]))

        # Blue mandatory sign mask
        blue_mask = cv2.inRange(hsv, np.array([98, 85, 60]), np.array([130, 255, 255]))

        color_masks = [
            ("red_regulatory_or_warning", red_mask),
            ("yellow_warning_or_chevron", yellow_mask),
            ("blue_mandatory", blue_mask),
        ]

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        for color_label, mask in color_masks:
            cleaned = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
            contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for cnt in contours:
                area = cv2.contourArea(cnt)
                if area < (h * w * 0.0025) or area > (h * w * 0.35):
                    continue
                x, y, bw, bh = cv2.boundingRect(cnt)
                aspect = bw / max(bh, 1)
                if aspect < 0.45 or aspect > 2.2:
                    continue

                perimeter = cv2.arcLength(cnt, True)
                if perimeter <= 0:
                    continue
                circularity = 4 * np.pi * area / (perimeter * perimeter)
                approx = cv2.approxPolyDP(cnt, 0.04 * perimeter, True)
                vertices = len(approx)

                # Score shape match
                roi_bgr = bgr[y : y + bh, x : x + bw]
                roi_hsv = hsv[y : y + bh, x : x + bw]
                mean_sat = float(np.mean(roi_hsv[:, :, 1])) / 255.0
                edge_density = float(np.mean(cv2.Canny(roi_bgr, 60, 150) > 0))

                # Determine sign condition from color vibrancy and crispness
                if mean_sat < 0.28:
                    condition = "deteriorated"
                elif edge_density > 0.38 and mean_sat < 0.35:
                    condition = "damaged"
                elif mean_sat >= 0.42 and edge_density >= 0.06:
                    condition = "good"
                else:
                    condition = "fair"

                inferred_type = "traffic_sign"
                shape_score = 0.0
                if color_label == "red_regulatory_or_warning" and circularity > 0.60:
                    inferred_type = "speed_limit_sign" if expected_type == "speed_limit_sign" else "traffic_sign"
                    shape_score = min(0.95, 0.45 + 0.35 * circularity + 0.15 * mean_sat)
                elif color_label == "yellow_warning_or_chevron" and (vertices in (3, 4) or 0.45 <= aspect <= 1.6):
                    inferred_type = "chevron_sign" if expected_type == "chevron_sign" else "warning_sign"
                    shape_score = min(0.90, 0.42 + 0.25 * mean_sat + 0.20 * min(edge_density * 3, 1.0))
                elif vertices in (3, 4, 8) or circularity > 0.55:
                    inferred_type = expected_type if expected_type in SIGN_TYPES else "traffic_sign"
                    shape_score = min(0.84, 0.40 + 0.25 * circularity + 0.15 * mean_sat)
                else:
                    continue

                if shape_score >= 0.48:
                    detections.append(
                        {
                            "object": inferred_type,
                            "confidence": round(shape_score, 3),
                            "visible_condition": condition,
                            "bbox": [float(x), float(y), float(x + bw), float(y + bh)],
                            "source": "opencv_sign_geometry",
                            "metrics": {
                                "circularity": round(circularity, 3),
                                "saturation": round(mean_sat, 3),
                                "edge_density": round(edge_density, 3),
                            },
                        }
                    )

        detections.sort(key=lambda d: d["confidence"], reverse=True)
        return detections[:4]

    def _detect_pedestrian_crossing(self, prep: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect bright periodic transverse bars in the lower road-plane ROI."""
        bgr = prep["bgr"]
        h, w = bgr.shape[:2]
        roi = bgr[int(h * 0.48) :, :]
        hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        # Bright low-saturation white paint stripes
        white_mask = cv2.inRange(hsv_roi, np.array([0, 0, 165]), np.array([180, 65, 255]))
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 5))
        cleaned = cv2.morphologyEx(white_mask, cv2.MORPH_OPEN, kernel)
        contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        stripe_boxes = []
        roi_area = roi.shape[0] * roi.shape[1]
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < roi_area * 0.004 or area > roi_area * 0.20:
                continue
            x, y, bw, bh = cv2.boundingRect(cnt)
            if bw >= 10 and bh >= 6:
                stripe_boxes.append((x, y + int(h * 0.48), bw, bh, area))

        if len(stripe_boxes) < 3:
            return []

        paint_ratio = sum(b[4] for b in stripe_boxes) / max(roi_area, 1)
        conf = min(0.91, 0.45 + min(len(stripe_boxes), 8) * 0.045 + min(paint_ratio * 1.5, 0.15))
        condition = "good" if len(stripe_boxes) >= 5 and paint_ratio > 0.06 else "deteriorated"
        x1 = min(b[0] for b in stripe_boxes)
        y1 = min(b[1] for b in stripe_boxes)
        x2 = max(b[0] + b[2] for b in stripe_boxes)
        y2 = max(b[1] + b[3] for b in stripe_boxes)
        return [
            {
                "object": "pedestrian_crossing",
                "confidence": round(conf, 3),
                "visible_condition": condition,
                "bbox": [float(x1), float(y1), float(x2), float(y2)],
                "source": "opencv_stripe_periodicity",
                "metrics": {"stripe_count": len(stripe_boxes), "paint_coverage": round(paint_ratio, 3)},
            }
        ]

    def _detect_rumble_strips(self, prep: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect closely-spaced horizontal rumble bars across the lower carriageway."""
        gray = prep["enhanced_gray"]
        hsv = prep["hsv"]
        h, w = gray.shape[:2]
        roi_hsv = hsv[int(h * 0.52) :, int(w * 0.12) : int(w * 0.88)]
        # Yellow or white transverse strips
        yellow = cv2.inRange(roi_hsv, np.array([14, 70, 90]), np.array([38, 255, 255]))
        white = cv2.inRange(roi_hsv, np.array([0, 0, 175]), np.array([180, 60, 255]))
        mask = cv2.bitwise_or(yellow, white)

        row_sums = np.sum(mask > 0, axis=1) / max(mask.shape[1], 1)
        # Count transitions across rows representing parallel rumble bars
        active_rows = row_sums > 0.22
        transitions = int(np.sum(np.abs(np.diff(active_rows.astype(int)))))
        band_count = transitions // 2

        if band_count < 3:
            return []

        conf = min(0.88, 0.42 + min(band_count, 10) * 0.045)
        coverage = float(np.mean(row_sums))
        condition = "good" if band_count >= 4 and coverage > 0.10 else "deteriorated"
        return [
            {
                "object": "rumble_strips",
                "confidence": round(conf, 3),
                "visible_condition": condition,
                "bbox": [float(w * 0.12), float(h * 0.52), float(w * 0.88), float(h * 0.95)],
                "source": "opencv_transverse_band_detector",
                "metrics": {"transverse_bands": band_count, "coverage": round(coverage, 3)},
            }
        ]

    def _detect_road_markings(self, prep: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect lane/edge paint markings via Hough lines on white/yellow road mask."""
        hsv = prep["hsv"]
        h, w = hsv.shape[:2]
        roi = hsv[int(h * 0.45) :, :]
        white = cv2.inRange(roi, np.array([0, 0, 170]), np.array([180, 60, 255]))
        yellow = cv2.inRange(roi, np.array([14, 70, 95]), np.array([38, 255, 255]))
        mask = cv2.bitwise_or(white, yellow)
        edges = cv2.Canny(mask, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=35, minLineLength=35, maxLineGap=20)
        if lines is None or len(lines) == 0:
            return []

        paint_ratio = float(np.mean(mask > 0))
        line_count = int(lines.reshape(-1, 4).shape[0])
        if line_count < 2 or paint_ratio < 0.015:
            return []

        conf = min(0.87, 0.44 + min(line_count, 12) * 0.025 + min(paint_ratio * 2.0, 0.18))
        condition = "good" if paint_ratio > 0.045 and line_count >= 4 else "deteriorated"
        return [
            {
                "object": "road_markings",
                "confidence": round(conf, 3),
                "visible_condition": condition,
                "bbox": [0.0, float(h * 0.45), float(w), float(h)],
                "source": "opencv_hough_lane_analyzer",
                "metrics": {"line_segments": line_count, "paint_ratio": round(paint_ratio, 3)},
            }
        ]

    def _detect_crash_barrier(self, prep: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect long horizontal/slightly-angled guardrail bands & vertical posts."""
        gray = prep["enhanced_gray"]
        h, w = gray.shape[:2]
        roi = gray[int(h * 0.30) : int(h * 0.85), :]
        edges = cv2.Canny(roi, 65, 170)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=55, minLineLength=85, maxLineGap=18)
        if lines is None:
            return []

        horiz_lines = []
        for x1, y1, x2, y2 in lines.reshape(-1, 4):
            dx = abs(int(x2) - int(x1))
            dy = abs(int(y2) - int(y1))
            if dx > 70 and dy < dx * 0.35:
                horiz_lines.append((int(x1), int(y1) + int(h * 0.30), int(x2), int(y2) + int(h * 0.30)))

        if len(horiz_lines) < 2:
            return []

        conf = min(0.84, 0.42 + min(len(horiz_lines), 10) * 0.04)
        # Check structural continuity vs jagged damage
        y_spread = np.std([l[1] for l in horiz_lines]) if len(horiz_lines) > 1 else 0.0
        condition = "damaged" if y_spread > 85 else "good"
        return [
            {
                "object": "crash_barrier",
                "confidence": round(conf, 3),
                "visible_condition": condition,
                "bbox": [
                    float(min(l[0] for l in horiz_lines)),
                    float(min(l[1] for l in horiz_lines)),
                    float(max(l[2] for l in horiz_lines)),
                    float(max(l[3] for l in horiz_lines)),
                ],
                "source": "opencv_guardrail_contour",
                "metrics": {"rail_segments": len(horiz_lines), "alignment_spread": round(float(y_spread), 2)},
            }
        ]

    def _detect_streetlight(self, prep: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect vertical poles + high-luminance luminaire regions in upper frame."""
        gray = prep["gray"]
        h, w = gray.shape[:2]
        upper = gray[: int(h * 0.55), :]
        bright_spots = (upper > 220).astype(np.uint8) * 255
        contours, _ = cv2.findContours(bright_spots, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        luminaire_cnt = sum(1 for c in contours if 12 <= cv2.contourArea(c) <= 4500)

        edges = cv2.Canny(gray[:, :], 60, 160)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=45, minLineLength=65, maxLineGap=15)
        vert_poles = 0
        if lines is not None:
            for x1, y1, x2, y2 in lines.reshape(-1, 4):
                if abs(int(y2) - int(y1)) > 55 and abs(int(x2) - int(x1)) < 18:
                    vert_poles += 1

        if luminaire_cnt == 0 or vert_poles == 0:
            return []

        conf = min(0.82, 0.40 + min(luminaire_cnt, 4) * 0.07 + min(vert_poles, 4) * 0.05)
        return [
            {
                "object": "streetlight",
                "confidence": round(conf, 3),
                "visible_condition": "good" if luminaire_cnt >= 1 and vert_poles >= 1 else "fair",
                "bbox": [0.0, 0.0, float(w), float(h * 0.65)],
                "source": "opencv_pole_luminaire_detector",
                "metrics": {"luminaire_candidates": luminaire_cnt, "vertical_poles": vert_poles},
            }
        ]

    def inspect_image(self, image_path: str, expected_infrastructure: str) -> Dict[str, Any]:
        img = load_cv_image(image_path)
        prep = preprocess_image(img)

        detections: List[Dict[str, Any]] = []
        yolo_detections = self._run_yolo_detections(prep["bgr"])
        detections.extend(yolo_detections)

        # Always run targeted OpenCV road-infrastructure analyzers
        if expected_infrastructure in SIGN_TYPES:
            detections.extend(self._detect_signage(prep, expected_infrastructure))
        elif expected_infrastructure == "pedestrian_crossing":
            detections.extend(self._detect_pedestrian_crossing(prep))
        elif expected_infrastructure == "rumble_strips":
            detections.extend(self._detect_rumble_strips(prep))
        elif expected_infrastructure == "road_markings":
            detections.extend(self._detect_road_markings(prep))
        elif expected_infrastructure == "crash_barrier":
            detections.extend(self._detect_crash_barrier(prep))
        elif expected_infrastructure == "streetlight":
            detections.extend(self._detect_streetlight(prep))
        else:
            # General sweep across core infrastructure
            detections.extend(self._detect_signage(prep, "traffic_sign"))
            detections.extend(self._detect_road_markings(prep))

        # If poor quality (extremely dark or severely blurred), avoid misleading high-confidence heuristics
        quality_issues = prep.get("quality_issues", [])
        if "low_illumination" in quality_issues and expected_infrastructure != "streetlight":
            detections = []

        # Separate ML detections vs heuristic OpenCV localizations
        ml_detections = [d for d in detections if d.get("source") == "ultralytics_yolov8n"]
        heuristic_detections = [d for d in detections if d.get("source") != "ultralytics_yolov8n"]

        return {
            "model_name": self.model_name,
            "model_version": self.model_version,
            "has_custom_indian_model": self.has_custom_indian_model,
            "infrastructure_standard_ref": INDIAN_INFRASTRUCTURE_PROFILES.get(
                expected_infrastructure, "Indian Highway Safety Asset"
            ),
            "detection_paradigm": (
                "custom_indian_ml_plus_heuristics"
                if self.has_custom_indian_model
                else ("coco_yolo_plus_opencv_heuristics" if ml_detections else "opencv_heuristic_localization")
            ),
            "ml_detections": ml_detections,
            "heuristic_detections": heuristic_detections,
            "detections": detections,
            "image_quality": {
                "mean_brightness": prep["mean_brightness"],
                "contrast_std": prep["contrast_std"],
                "sharpness_score": prep["sharpness_score"],
                "quality_issues": quality_issues,
            },
        }


detector_singleton = RoadVisionDetector()
