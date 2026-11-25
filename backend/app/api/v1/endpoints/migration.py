import os
from typing import Optional, List
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, HTTPException, status, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import pandas as pd
import io

from app.db.session import get_db
from app.models.all_models import User
from app.schemas.migration import (
    ImportValidateResponse, ImportConfirmRequest, ImportConfirmResponse,
    ImportHistoryResponse, ImportErrorItem
)
from app.services.migration_service import MigrationService
from app.core.websocket_manager import ws_manager
from app.core.security import get_current_user, require_roles
from app.core.rate_limiter import RateLimitDependency
from app.core.config import settings

router = APIRouter()

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB Limit
ALLOWED_EXTENSIONS = (".xlsx", ".xls")
PROHIBITED_MACRO_EXTENSIONS = (".xlsm", ".xltm", ".xla", ".xlam")
CHUNK_SIZE = 1024 * 1024  # 1 MB


@router.post("/upload", response_model=ImportValidateResponse, summary="Upload and validate Excel spreadsheet")
async def upload_and_validate_excel(
    file: UploadFile = File(..., description="Excel workbook (Production.xlsx or Quality_NC_s_tracking.xlsx)"),
    file_type: str = Form("PRODUCTION", description="Workbook type: PRODUCTION or QUALITY"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Supervisor", "Administrator", "Quality Engineer"])),
    _rate: None = Depends(RateLimitDependency(max_requests=settings.UPLOAD_RATE_LIMIT_PER_MINUTE))
):
    """
    Validates an Excel workbook using Pandas.
    - Security: Streamed bounded reading prevents memory exhaustion attacks.
    - Security: Path traversal protection, macro prohibition, and magic byte validation.
    - Enforces RBAC: Only Supervisors, Administrators, and Quality Engineers may upload.
    """
    # 1. Path traversal and extension sanitization
    safe_filename = os.path.basename(file.filename or "")
    if not safe_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file: filename cannot be empty."
        )

    lower_name = safe_filename.lower()
    if lower_name.endswith(PROHIBITED_MACRO_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Macro-enabled spreadsheet files (.xlsm) are prohibited for enterprise security."
        )

    if not lower_name.endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{safe_filename}'. Only .xlsx and .xls files are permitted."
        )

    # 2. Bounded chunked streaming read (enforce 20 MB ceiling without buffering oversized files)
    chunks = []
    total_bytes = 0
    while True:
        chunk = await file.read(CHUNK_SIZE)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum permitted limit ({MAX_FILE_SIZE // (1024 * 1024)} MB)."
            )
        chunks.append(chunk)

    if total_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes)."
        )

    contents = b"".join(chunks)

    # 3. File magic byte header verification
    # .xlsx is a ZIP archive (PK\x03\x04), .xls is OLE2 compound document (\xd0\xcf\x11\xe0)
    is_zip = contents.startswith(b"PK\x03\x04")
    is_ole = contents.startswith(b"\xd0\xcf\x11\xe0")
    if not (is_zip or is_ole):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format: uploaded file does not match a valid Excel spreadsheet signature."
        )

    # 4. Validate with Pandas engine
    validation_res = MigrationService.validate_excel_file(
        db=db,
        file_bytes=contents,
        file_name=safe_filename,
        file_type=file_type.upper()
    )

    return validation_res


@router.post("/confirm", response_model=ImportConfirmResponse, summary="Confirm and commit validated import batch into PostgreSQL")
async def confirm_import_batch(
    confirm_in: ImportConfirmRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Supervisor", "Administrator"])),
    _rate: None = Depends(RateLimitDependency())
):
    """
    Executes database insertion of a validated batch in an atomic transaction.
    Identity and role derived strictly from server-side JWT session.
    """
    ip_addr = request.client.host if request.client else "127.0.0.1"
    user_role = current_user.role.name if current_user.role else "Supervisor"
    res = MigrationService.confirm_import(
        db=db,
        batch_id=confirm_in.batch_id,
        user_id=current_user.id,
        username=current_user.username,
        role=user_role,
        ip_address=ip_addr
    )

    # Broadcast notification to dashboard clients
    await ws_manager.broadcast("DATA_IMPORT_COMPLETED", {
        "import_history_id": res.import_history_id,
        "file_name": res.file_name,
        "file_type": res.file_type,
        "imported_records": res.imported_records_count,
        "rejected_records": res.rejected_records_count
    })

    return res


@router.get("/history", response_model=List[ImportHistoryResponse], summary="Get history of past spreadsheet migrations")
def list_import_history(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _rate: None = Depends(RateLimitDependency())
):
    return MigrationService.get_import_history(db=db, limit=limit)


@router.get("/{history_id}/errors", response_model=List[ImportErrorItem], summary="Get rejected rows and reasons for an import batch")
def get_import_errors(
    history_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _rate: None = Depends(RateLimitDependency())
):
    errs = MigrationService.get_import_errors(db=db, history_id=history_id)
    return [
        ImportErrorItem(
            row_number=e.row_number,
            error_type=e.error_type,
            field_name=e.field_name,
            error_message=e.error_message,
            raw_data=e.raw_data
        ) for e in errs
    ]


@router.get("/{history_id}/errors/download", summary="Download rejected rows report as CSV")
def download_import_errors_csv(
    history_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _rate: None = Depends(RateLimitDependency())
):
    errs = MigrationService.get_import_errors(db=db, history_id=history_id)
    if not errs:
        raise HTTPException(status_code=404, detail="No error records found for this batch.")

    rows = []
    for e in errs:
        rows.append({
            "Row Number": e.row_number,
            "Error Type": e.error_type,
            "Field Name": e.field_name or "",
            "Error Message": e.error_message,
            "Raw Row Data": str(e.raw_data or "")
        })

    df = pd.DataFrame(rows)
    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)
    csv_buf.seek(0)

    return StreamingResponse(
        io.BytesIO(csv_buf.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=rejected_rows_batch_{history_id}.csv"}
    )


# -------------------------------------------------------------
# EXCEL EXPORT ENDPOINTS
# -------------------------------------------------------------
@router.get("/export/production", summary="Export production records to an Excel workbook")
def export_production_excel(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    machine_id: Optional[int] = Query(None),
    status_val: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Supervisor", "Quality Engineer", "Administrator"])),
    _rate: None = Depends(RateLimitDependency(max_requests=settings.UPLOAD_RATE_LIMIT_PER_MINUTE))
):
    excel_stream = MigrationService.export_production_to_excel(
        db=db,
        start_date=start_date,
        end_date=end_date,
        machine_id=machine_id,
        status_val=status_val
    )
    return StreamingResponse(
        excel_stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=Production_Records_Export.xlsx"}
    )


@router.get("/export/quality", summary="Export quality and NC records to an Excel workbook")
def export_quality_excel(
    status_val: Optional[str] = Query(None, alias="status"),
    classification: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Supervisor", "Quality Engineer", "Administrator"])),
    _rate: None = Depends(RateLimitDependency(max_requests=settings.UPLOAD_RATE_LIMIT_PER_MINUTE))
):
    excel_stream = MigrationService.export_quality_to_excel(
        db=db,
        status_val=status_val,
        classification=classification
    )
    return StreamingResponse(
        excel_stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=Quality_NC_Records_Export.xlsx"}
    )
