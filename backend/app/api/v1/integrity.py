from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.permissions import current_user
from backend.app.database.models import CustodyEvent, User
from backend.app.database.session import get_db

router = APIRouter(prefix="/integrity", tags=["integrity"])


@router.get("/chain/validate")
def validate_chain(db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    events = db.scalars(select(CustodyEvent).order_by(CustodyEvent.block_index)).all()
    if not events:
        return {"valid": True, "message": "Chain is empty."}
    for expected_index, event in enumerate(events):
        if event.block_index != expected_index:
            return {"valid": False, "message": f"Block index gap at {event.block_index}."}
        if expected_index == 0 and event.previous_hash != "0" * 64:
            return {"valid": False, "message": "Genesis block has an invalid previous hash."}
        if expected_index and event.previous_hash != events[expected_index - 1].block_hash:
            return {"valid": False, "message": f"Block {event.block_index} linkage mismatch."}
    return {"valid": True, "message": "All custody links and genesis invariants are valid."}
