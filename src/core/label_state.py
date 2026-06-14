from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def shorten_name(name: str, max_len: int = 46) -> str:
    if len(name) <= max_len:
        return name

    keep = max_len // 2 - 3
    return f"{name[:keep]}...{name[-keep:]}"


def get_category_lookup(coco_data: Dict) -> Dict:
    return {
        cat["id"]: cat.get("name", str(cat["id"]))
        for cat in coco_data.get("categories", [])
    }


def get_annotation_text(annotation: Dict) -> str:
    for key in ["text", "ocr", "transcription", "transcript", "label", "value"]:
        value = annotation.get(key)
        if value not in [None, ""]:
            return str(value)

    attrs = annotation.get("attributes", {})
    if isinstance(attrs, dict):
        for key in ["text", "ocr", "transcription", "transcript", "label", "value"]:
            value = attrs.get(key)
            if value not in [None, ""]:
                return str(value)

    return ""


def set_annotation_text(annotation: Dict, text: str) -> None:
    text = str(text).strip()

    annotation["text"] = text

    attrs = annotation.get("attributes")
    if not isinstance(attrs, dict):
        attrs = {}

    attrs["text"] = text
    annotation["attributes"] = attrs


def resolve_image_path(image_dir: Path, file_name: str) -> Path:
    direct_path = image_dir / file_name
    if direct_path.exists():
        return direct_path

    # Roboflow đôi khi lưu file_name có path tương đối.
    fallback = list(image_dir.rglob(Path(file_name).name))
    if fallback:
        return fallback[0]

    return direct_path


def build_dataset_state(coco_data: Dict, dataset_record: Dict) -> Dict:
    image_dir = Path(dataset_record["image_dir"])
    category_lookup = get_category_lookup(coco_data)

    raw_images = coco_data.get("images", [])
    raw_annotations = coco_data.get("annotations", [])

    ann_by_image = {}
    for ann in raw_annotations:
        image_id = ann.get("image_id")
        ann_by_image.setdefault(image_id, []).append(ann)

    images = []
    annotations = []

    for img in raw_images:
        image_id = img["id"]
        image_path = resolve_image_path(image_dir, img.get("file_name", ""))

        anns = ann_by_image.get(image_id, [])

        labeled_count = 0
        for ann in anns:
            if get_annotation_text(ann).strip():
                labeled_count += 1

        ann_count = len(anns)

        if ann_count == 0:
            status = "no_annotation"
            status_icon = "⚪"
        elif labeled_count == 0:
            status = "unlabeled"
            status_icon = "🔴"
        elif labeled_count < ann_count:
            status = "missing"
            status_icon = "🟡"
        else:
            status = "done"
            status_icon = "🟢"

        images.append(
            {
                "id": image_id,
                "file_name": img.get("file_name", ""),
                "short_name": shorten_name(img.get("file_name", "")),
                "path": image_path,
                "width": img.get("width"),
                "height": img.get("height"),
                "ann_count": ann_count,
                "labeled_count": labeled_count,
                "missing_count": max(0, ann_count - labeled_count),
                "status": status,
                "status_icon": status_icon,
            }
        )

    for ann in raw_annotations:
        bbox = ann.get("bbox", [0, 0, 0, 0])
        if len(bbox) != 4:
            bbox = [0, 0, 0, 0]

        x, y, w, h = bbox
        text = get_annotation_text(ann)
        category_name = category_lookup.get(
            ann.get("category_id"),
            str(ann.get("category_id")),
        )

        preview_text = text if text else "<empty>"
        preview_text = shorten_name(preview_text, 30)

        annotations.append(
            {
                "id": ann["id"],
                "image_id": ann.get("image_id"),
                "category_id": ann.get("category_id"),
                "category_name": category_name,
                "bbox": bbox,
                "bbox_short": f"x={x:.0f}, y={y:.0f}, w={w:.0f}, h={h:.0f}",
                "x": float(x),
                "y": float(y),
                "w": float(w),
                "h": float(h),
                "x2": float(x) + float(w),
                "y2": float(y) + float(h),
                "text": text,
                "preview_text": preview_text,
                "status_icon": "🟢" if text.strip() else "🔴",
            }
        )

    return {
        "dataset": dataset_record["dataset"],
        "split": dataset_record["split"],
        "image_dir": image_dir,
        "images": images,
        "annotations": annotations,
        "raw": coco_data,
    }


def get_filtered_images(
    dataset_state: Dict,
    filter_mode: str = "all",
    search_query: Optional[str] = None,
) -> List[Dict]:
    images = dataset_state["images"]

    if filter_mode == "unlabeled":
        images = [img for img in images if img["status"] == "unlabeled"]
    elif filter_mode == "missing":
        images = [img for img in images if img["status"] in ["unlabeled", "missing"]]
    elif filter_mode == "done":
        images = [img for img in images if img["status"] == "done"]
    elif filter_mode == "no_annotation":
        images = [img for img in images if img["status"] == "no_annotation"]

    if search_query and search_query.strip():
        q = search_query.strip().lower()
        images = [
            img for img in images
            if q in img["file_name"].lower()
        ]

    return sorted(
        images,
        key=lambda img: (
            img["status"] == "done",
            img["status"] == "no_annotation",
            -img["missing_count"],
            img["file_name"],
        ),
    )


def get_image_annotations(dataset_state: Dict, image_id) -> List[Dict]:
    return [
        ann for ann in dataset_state["annotations"]
        if str(ann["image_id"]) == str(image_id)
    ]


def update_annotation_text(coco_data: Dict, annotation_id, text: str) -> bool:
    for ann in coco_data.get("annotations", []):
        if str(ann.get("id")) == str(annotation_id):
            set_annotation_text(ann, text)
            return True

    return False


def get_progress_stats(dataset_state: Dict) -> Dict:
    images = dataset_state["images"]
    annotations = dataset_state["annotations"]

    total_images = len(images)
    total_annotations = len(annotations)
    labeled_annotations = sum(1 for ann in annotations if ann["text"].strip())
    missing_annotations = total_annotations - labeled_annotations

    done_images = sum(1 for img in images if img["status"] == "done")
    missing_images = sum(1 for img in images if img["status"] in ["unlabeled", "missing"])
    no_ann_images = sum(1 for img in images if img["status"] == "no_annotation")

    progress_ratio = (
        labeled_annotations / total_annotations
        if total_annotations > 0
        else 0
    )

    return {
        "total_images": total_images,
        "total_annotations": total_annotations,
        "labeled_annotations": labeled_annotations,
        "missing_annotations": missing_annotations,
        "done_images": done_images,
        "missing_images": missing_images,
        "no_ann_images": no_ann_images,
        "progress_ratio": progress_ratio,
    }
