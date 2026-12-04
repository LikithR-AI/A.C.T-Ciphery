from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppError
from backend.app.core.permissions import current_user
from backend.app.database.models import User
from backend.app.database.session import get_db
from backend.app.schemas.common import WebsiteScanRequest
from backend.app.services.website import scan_website

router = APIRouter(prefix="/website", tags=["website"])


@router.post("/scan")
def scan(payload: WebsiteScanRequest, _: User = Depends(current_user), __: Session = Depends(get_db)) -> dict:
    try:
        return scan_website(payload.url)
    except ValueError as exc:
        raise AppError(str(exc), 422, "invalid_scan_target") from exc
    except Exception as exc:
        raise AppError(f"Website scan failed: {exc}", 422, "website_scan_failed") from exc
