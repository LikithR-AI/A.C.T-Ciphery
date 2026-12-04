
import yaml
from fastapi import APIRouter, Depends

from backend.app.config import PROJECT_ROOT
from backend.app.core.permissions import current_user
from backend.app.database.models import User

router = APIRouter(prefix="/datasets", tags=["datasets"])
MANIFEST = PROJECT_ROOT / "datasets" / "manifests" / "datasets.yaml"


def load_manifest() -> list[dict]:
    if not MANIFEST.exists():
        return []
    data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8")) or {}
    return [entry for entries in data.values() if isinstance(entries, list) for entry in entries]


@router.get("")
def list_datasets(_: User = Depends(current_user)) -> dict:
    return {"datasets": load_manifest()}


@router.get("/{dataset_id}")
def get_dataset(dataset_id: str, _: User = Depends(current_user)) -> dict:
    for dataset in load_manifest():
        if dataset.get("dataset_id") == dataset_id:
            return dataset
    return {"dataset_id": dataset_id, "status": "not_in_manifest"}


@router.post("/inspect")
def inspect_datasets(_: User = Depends(current_user)) -> dict:
    rows = []
    for dataset in load_manifest():
        path = PROJECT_ROOT / dataset.get("raw_path", "")
        rows.append({"dataset_id": dataset.get("dataset_id"), "path": str(path), "exists": path.exists(), "files": len(list(path.rglob("*"))) if path.is_dir() else 0})
    return {"datasets": rows}
