import hashlib
import io
import random
from pathlib import Path
from typing import Any

from PIL import Image

from ..config import settings
from ..schemas import DetectionSummary


PERSON_LABELS = {"person", "worker"}
HELMET_LABELS = {"helmet", "hardhat"}
HEAD_LABELS = {"head", "blur_head"}
FOCUSED_LABELS = PERSON_LABELS | HELMET_LABELS | HEAD_LABELS


class SafetyDetector:
    def __init__(self) -> None:
        self.mode = "mock"
        self._model = None
        self._loaded_model_path: str | None = None
        self._try_load_model()

    def _try_load_model(self) -> None:
        preferred_mode = settings.detector_mode.lower()
        model_path = Path(settings.model_path)

        if preferred_mode == "mock":
            self.mode = "mock"
            return

        if not model_path.exists():
            self.mode = "mock"
            return

        try:
            from ultralytics import YOLO  # type: ignore
        except Exception:
            self.mode = "mock"
            return

        try:
            self._model = YOLO(str(model_path))
            self.mode = "yolo"
            self._loaded_model_path = str(model_path.resolve())
        except Exception:
            self._model = None
            self.mode = "mock"
            self._loaded_model_path = None

    def _ensure_runtime_model(self) -> None:
        model_path = Path(settings.model_path)
        resolved_path = str(model_path.resolve()) if model_path.exists() else None

        if self.mode == "yolo" and self._model is not None and resolved_path == self._loaded_model_path:
            return

        if resolved_path is None:
            return

        self._try_load_model()

    def runtime_status(self) -> dict[str, Any]:
        self._ensure_runtime_model()
        return {
            "detector_mode": self.mode,
            "model_path": str(settings.model_path),
            "model_exists": Path(settings.model_path).exists(),
        }

    def analyze(self, image_bytes: bytes, filename: str) -> DetectionSummary:
        self._ensure_runtime_model()
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        width, height = image.size

        if self.mode == "yolo" and self._model is not None:
            try:
                return self._analyze_with_yolo(image)
            except Exception:
                return self._mock_summary(image_bytes, filename, width, height)

        return self._mock_summary(image_bytes, filename, width, height)

    def _resolve_focus_class_ids(self, names: Any) -> list[int]:
        if isinstance(names, dict):
            items = names.items()
        else:
            items = enumerate(names)

        class_ids = []
        for idx, name in items:
            if str(name).lower() in FOCUSED_LABELS:
                class_ids.append(int(idx))
        return sorted(set(class_ids))

    def _extract_detections(self, result: Any) -> list[dict[str, Any]]:
        boxes = result.boxes
        if boxes is None:
            return []

        cls_list = boxes.cls.tolist() if boxes.cls is not None else []
        xyxy_list = boxes.xyxy.tolist() if boxes.xyxy is not None else []
        conf_list = boxes.conf.tolist() if boxes.conf is not None else [1.0] * len(cls_list)
        names = result.names

        detections: list[dict[str, Any]] = []
        for cls_index, xyxy, conf in zip(cls_list, xyxy_list, conf_list):
            label = str(names[int(cls_index)]).lower()
            detections.append(
                {
                    "label": label,
                    "xyxy": [float(value) for value in xyxy],
                    "conf": float(conf),
                }
            )
        return detections

    @staticmethod
    def _center(box: list[float]) -> tuple[float, float]:
        x1, y1, x2, y2 = box
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)

    @staticmethod
    def _person_head_region(box: list[float]) -> list[float]:
        x1, y1, x2, y2 = box
        head_bottom = y1 + (y2 - y1) * 0.45
        x_margin = (x2 - x1) * 0.08
        return [x1 + x_margin, y1, x2 - x_margin, head_bottom]

    @staticmethod
    def _point_in_box(point: tuple[float, float], box: list[float]) -> bool:
        x, y = point
        x1, y1, x2, y2 = box
        return x1 <= x <= x2 and y1 <= y <= y2

    def _match_people_with_helmets(
        self,
        person_boxes: list[list[float]],
        helmet_boxes: list[list[float]],
    ) -> int:
        unused_helmets = set(range(len(helmet_boxes)))
        matched_people = 0

        for person_box in person_boxes:
            head_region = self._person_head_region(person_box)
            best_helmet_idx: int | None = None
            best_score = -1.0

            for helmet_idx in list(unused_helmets):
                helmet_center = self._center(helmet_boxes[helmet_idx])
                if not self._point_in_box(helmet_center, head_region):
                    continue

                score = helmet_boxes[helmet_idx][3] - helmet_boxes[helmet_idx][1]
                if score > best_score:
                    best_score = score
                    best_helmet_idx = helmet_idx

            if best_helmet_idx is not None:
                unused_helmets.remove(best_helmet_idx)
                matched_people += 1

        return matched_people

    def _match_people_with_heads(
        self,
        person_boxes: list[list[float]],
        head_boxes: list[list[float]],
    ) -> int:
        matched_heads = 0
        for person_box in person_boxes:
            head_region = self._person_head_region(person_box)
            if any(self._point_in_box(self._center(head_box), head_region) for head_box in head_boxes):
                matched_heads += 1
        return matched_heads

    def _analyze_with_yolo(self, image: Image.Image) -> DetectionSummary:
        focus_class_ids = self._resolve_focus_class_ids(self._model.names)
        predict_kwargs: dict[str, Any] = {
            "verbose": False,
            "conf": 0.25,
            "iou": 0.45,
            "imgsz": 640,
        }
        if focus_class_ids:
            predict_kwargs["classes"] = focus_class_ids

        results = self._model.predict(image, **predict_kwargs)
        result = results[0]
        detections = self._extract_detections(result)

        person_boxes: list[list[float]] = []
        helmet_boxes: list[list[float]] = []
        head_boxes: list[list[float]] = []

        for detection in detections:
            label = detection["label"]
            if label in PERSON_LABELS:
                person_boxes.append(detection["xyxy"])
            elif label in HELMET_LABELS:
                helmet_boxes.append(detection["xyxy"])
            elif label in HEAD_LABELS:
                head_boxes.append(detection["xyxy"])

        if person_boxes:
            total_workers = len(person_boxes)
            helmet_compliant = self._match_people_with_helmets(person_boxes, helmet_boxes)

            if helmet_compliant == 0 and helmet_boxes:
                helmet_compliant = min(total_workers, len(helmet_boxes))
        else:
            total_workers = max(len(helmet_boxes), len(head_boxes))
            helmet_compliant = min(total_workers, len(helmet_boxes))

        helmet_compliant = min(helmet_compliant, total_workers)

        return DetectionSummary(
            total_workers=total_workers,
            helmet_compliant=helmet_compliant,
            vest_compliant=total_workers,
            gloves_compliant=total_workers,
            mask_compliant=total_workers,
            raw_labels={
                "person": len(person_boxes),
                "helmet": len(helmet_boxes),
                "head": len(head_boxes),
            },
            detector_mode=f"yolo:{Path(settings.model_path).name}:helmet-person",
            image_width=image.size[0],
            image_height=image.size[1],
        )

    def _mock_summary(
        self,
        image_bytes: bytes,
        filename: str,
        width: int,
        height: int,
    ) -> DetectionSummary:
        seed_text = f"{filename}:{width}x{height}:{hashlib.sha256(image_bytes).hexdigest()}"
        seed = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:8], 16)
        rng = random.Random(seed)

        density_factor = max((width * height) // 500_000, 1)
        total_workers = min(max(rng.randint(1, 4) * density_factor, 1), 18)
        helmet_missing = rng.randint(0, min(3, total_workers))

        return DetectionSummary(
            total_workers=total_workers,
            helmet_compliant=max(total_workers - helmet_missing, 0),
            vest_compliant=total_workers,
            gloves_compliant=total_workers,
            mask_compliant=total_workers,
            raw_labels={
                "person": total_workers,
                "helmet": max(total_workers - helmet_missing, 0),
                "head": helmet_missing,
            },
            detector_mode="mock:helmet-person",
            image_width=width,
            image_height=height,
        )
