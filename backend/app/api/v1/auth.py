from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.auth import ChangePasswordRequest, LoginRequest, LoginResponse, UserCreate, UserOut, UserUpdate, UsersListResponse
from app.security.auth import get_current_user, oauth2_scheme, require_roles
from app.services import auth_service

router = APIRouter(prefix="/api/v1/auth", tags=["v1-auth"])


@router.post("/login", response_model=LoginResponse)
async def login(request: Request, db: Session = Depends(get_db)) -> LoginResponse:
    """Accept JSON ``{username,password}`` and OAuth2 form-encoded logins."""
    content_type = request.headers.get("content-type", "").lower()
    try:
        if "application/json" in content_type:
            payload = await request.json()
            parsed = LoginRequest.model_validate(payload)
            username, password = parsed.username, parsed.password
        else:
            form = await request.form()
            username = str(form.get("username") or "")
            password = str(form.get("password") or "")
            if not username or not password:
                raise ValueError("username and password are required")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid login payload: {exc}",
        ) from exc
    client_ip = request.client.host if request.client else None
    return auth_service.login(db, username=username, password=password, client_ip=client_ip)


@router.post("/logout")
def logout(
    token: str = Depends(oauth2_scheme),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    return auth_service.logout(db, token=token, user=current_user)


@router.post("/change-password", response_model=LoginResponse)
def change_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> LoginResponse:
    return auth_service.change_own_password(
        db,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )


@router.get("/me", response_model=UserOut)
def me(current_user=Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    return auth_service.get_user_out(db, current_user)


@router.post("/users", response_model=UserOut)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> UserOut:
    return auth_service.create_user(db, payload, actor_id=current_user.user_id)


@router.get("/users", response_model=UsersListResponse)
def list_users(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin")),
) -> UsersListResponse:
    return UsersListResponse(items=auth_service.list_users(db))


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> UserOut:
    return auth_service.update_user(db, user_id, payload, actor_id=current_user.user_id)
