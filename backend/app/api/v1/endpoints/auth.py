from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.all_models import User
from app.schemas.auth import LoginRequest, TokenResponse, AuthUserResponse
from app.core.security import verify_password, create_access_token, get_current_user
from app.core.config import settings
from app.services.audit_service import log_audit

router = APIRouter()


@router.post("/login", response_model=TokenResponse, summary="Authenticate user and issue JWT Bearer token")
def login(login_req: LoginRequest, db: Session = Depends(get_db)):
    """
    Authenticates user credentials against the database.
    Returns signed JWT Bearer access token containing user identity and role.
    """
    user = db.query(User).filter(User.username == login_req.username.strip()).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not verify_password(login_req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been deactivated. Contact IT administrator."
        )

    user_role = user.role.name if user.role else "Operator"
    token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token(
        subject=user.username,
        role=user_role,
        user_id=user.id,
        expires_delta=token_expires
    )

    # Immutable Audit Log for authentication event
    try:
        log_audit(
            db=db,
            action="LOGIN",
            module="AUTH",
            record_id=str(user.id),
            username=user.username,
            user_id=user.id,
            role=user_role,
            new_values={"status": "SUCCESS"}
        )
    except Exception:
        pass  # Safeguard: Never block valid login if non-critical audit log write fails

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_id=user.id,
        username=user.username,
        role=user_role,
        full_name=user.full_name
    )


@router.get("/me", response_model=AuthUserResponse, summary="Get current authenticated user profile")
def get_me(current_user: User = Depends(get_current_user)):
    """Returns the authenticated user's profile details."""
    return AuthUserResponse(
        id=current_user.id,
        username=current_user.username,
        full_name=current_user.full_name,
        email=current_user.email,
        role=current_user.role.name if current_user.role else "Unknown",
        is_active=current_user.is_active,
        department=current_user.department
    )
