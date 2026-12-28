from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.config import JWT_EXPIRE_MINUTES
from app.database import get_db
from app.deps import get_current_user
from app.models import User, StudentProfile
from app.schemas import RegisterRequest, LoginRequest, TokenResponse, UserOut
from app.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["auth"])

LOGIN_ERROR = "E-mail or password is incorrect"


def user_out(user):
    return UserOut(
        user_id=user.user_id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
    )


def token_response(user):
    return TokenResponse(
        access_token=create_access_token(user),
        expires_in=JWT_EXPIRE_MINUTES * 60,
        user=user_out(user),
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    email = data.email.lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="This e-mail address is already registered")

    user = User(
        email=email,
        password_hash=hash_password(data.password),
        display_name=data.display_name,
        role="STUDENT",
    )
    user.profile = StudentProfile()
    try:
        db.add(user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This e-mail address is already registered")
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=503, detail="Registration is temporarily unavailable, please try again later")
    db.refresh(user)
    # NFR-03: only the login response contains an access token, so the client logs in after registering.
    return user_out(user)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None or not verify_password(data.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail=LOGIN_ERROR)
    return token_response(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.token_version += 1
    db.commit()


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user_out(user)
