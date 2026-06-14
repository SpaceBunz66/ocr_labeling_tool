import json
import shutil
from pathlib import Path
from typing import Dict, List, Tuple


def find_coco_datasets(root_dir: str = "data/raw") -> List[Dict]:
    root = Path(root_dir)
    if not root.exists():
        return []

    records = []

    for json_path in root.rglob("_annotations.coco.json"):
        split_name = json_path.parent.name
        dataset_name = json_path.parent.parent.name
        image_dir = json_path.parent

        key = f"{dataset_name}::{split_name}"

        records.append(
            {
                "key": key,
                "dataset": dataset_name,
                "split": split_name,
                "json_path": json_path,
                "image_dir": image_dir,
                "label": f"{dataset_name} / {split_name}",
            }
        )

    records = sorted(records, key=lambda x: (x["dataset"], x["split"]))
    return records


def get_working_json_path(dataset_record: Dict) -> Path:
    export_dir = Path("data/exports")
    export_dir.mkdir(parents=True, exist_ok=True)

    dataset = dataset_record["dataset"]
    split = dataset_record["split"]

    return export_dir / f"{dataset}__{split}__working.coco.json"


def load_json(path: Path) -> Dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data: Dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_coco_working_copy(dataset_record: Dict) -> Tuple[Dict, Path]:
    source_path = Path(dataset_record["json_path"])
    working_path = get_working_json_path(dataset_record)

    if not working_path.exists():
        shutil.copy2(source_path, working_path)

    coco_data = load_json(working_path)
    return coco_data, working_path


def save_coco_working_copy(coco_data: Dict, working_json_path: Path) -> None:
    save_json(coco_data, Path(working_json_path))


def export_coco(coco_data: Dict, dataset_record: Dict) -> Path:
    export_dir = Path("data/exports")
    export_dir.mkdir(parents=True, exist_ok=True)

    dataset = dataset_record["dataset"]
    split = dataset_record["split"]

    export_path = export_dir / f"{dataset}__{split}__exported.coco.json"
    save_json(coco_data, export_path)
    return export_path
