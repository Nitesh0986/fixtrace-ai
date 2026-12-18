from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, hash_password, require_roles
from app.models.user import ActivityLog, Authority, User
from app.schemas.user import (
    ActivityLogOut,
    AuthorityCreate,
    AuthorityOut,
    UserCreateAdmin,
    UserOut,
    UserUpdate,
)
from app.services.alert_service import log_activity

router = APIRouter(tags=["Administration & Users"])


@router.get("/api/users", response_model=List[UserOut])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority")),
):
    return db.query(User).options(joinedload(User.authority)).order_by(User.id).all()


@router.post("/api/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateAdmin,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered.")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        authority_id=payload.authority_id,
        is_active=payload.is_active,
    )
    db.add(user)
    db.flush()
    log_activity(
        db,
        action="user_created_by_admin",
        entity_type="user",
        entity_id=str(user.id),
        user_id=current_user.id,
        details={"email": user.email, "role": user.role},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.patch("/api/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(user, k, v)

    log_activity(
        db,
        action="user_updated",
        entity_type="user",
        entity_id=str(user.id),
        user_id=current_user.id,
        details=data,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/api/authorities", response_model=List[AuthorityOut])
def list_authorities(db: Session = Depends(get_db)):
    return db.query(Authority).order_by(Authority.id).all()


@router.post("/api/authorities", response_model=AuthorityOut, status_code=status.HTTP_201_CREATED)
def create_authority(
    payload: AuthorityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    auth = Authority(**payload.model_dump())
    db.add(auth)
    db.commit()
    db.refresh(auth)
    return AuthorityOut.model_validate(auth)


@router.get("/api/activity-logs", response_model=List[ActivityLogOut])
def list_activity_logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    logs = (
        db.query(ActivityLog)
        .options(joinedload(ActivityLog.user))
        .order_by(desc(ActivityLog.created_at))
        .limit(min(limit, 200))
        .all()
    )
    return [
        ActivityLogOut(
            id=l.id,
            user_id=l.user_id,
            user_name=l.user.full_name if l.user else "System",
            action=l.action,
            entity_type=l.entity_type,
            entity_id=l.entity_id,
            details=l.details,
            created_at=l.created_at,
        )
        for l in logs
    ]


@router.post("/api/admin/demo/reset", status_code=status.HTTP_200_OK)
def admin_reset_demo_records(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """Administrator-only reset/reseed of DEMO DATA records when DEMO_MODE=true."""
    from app.core.config import get_settings
    from app.models.intervention import RoadLocation
    from app.seed_demo import seed_demo_data

    settings = get_settings()
    if not settings.DEMO_MODE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo seeding is disabled when DEMO_MODE=false (Production Mode).",
        )

    db.query(RoadLocation).filter(RoadLocation.is_demo.is_(True)).delete(synchronize_session=False)
    db.commit()
    seed_demo_data(db)
    log_activity(
        db,
        action="admin_demo_reset",
        entity_type="system",
        entity_id="demo_mode",
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"message": "Demo dataset reset cleanly.", "demo_mode": True}


@router.post("/api/admin/demo/clear", status_code=status.HTTP_200_OK)
def admin_clear_demo_records(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """Administrator-only removal of synthetic DEMO DATA records while preserving real field records."""
    from app.models.intervention import RoadLocation

    deleted = db.query(RoadLocation).filter(RoadLocation.is_demo.is_(True)).delete(synchronize_session=False)
    log_activity(
        db,
        action="admin_demo_cleared",
        entity_type="system",
        entity_id="demo_mode",
        user_id=current_user.id,
        details={"locations_removed": deleted},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"message": f"Cleared {deleted} synthetic demo location(s).", "locations_removed": deleted}
