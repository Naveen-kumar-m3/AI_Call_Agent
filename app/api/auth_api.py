from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.auth.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.database.connection import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    tenant_id: str
    email: str
    password: str
    role: str = "org_admin"


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/register")
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    existing = db.execute(
        text("SELECT id FROM users WHERE email = :email"),
        {"email": payload.email.lower().strip()},
    ).scalar()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_id = db.execute(
        text(
            """
            INSERT INTO users (tenant_id, email, password_hash, role)
            VALUES (:tid, :email, :pw_hash, :role)
            RETURNING id
            """
        ),
        {
            "tid": payload.tenant_id,
            "email": payload.email.lower().strip(),
            "pw_hash": hash_password(payload.password),
            "role": payload.role,
        },
    ).scalar()
    db.commit()
    return {"user_id": str(user_id), "email": payload.email.lower().strip(), "role": payload.role}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> dict:
    row = db.execute(
        text("SELECT id, tenant_id, email, password_hash, role FROM users WHERE email = :email"),
        {"email": payload.email.lower().strip()},
    ).mappings().first()

    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token(
        user_id=str(row["id"]),
        tenant_id=str(row["tenant_id"]),
        email=row["email"],
        role=row["role"],
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "tenant_id": str(row["tenant_id"]),
        "role": row["role"],
    }


@router.get("/me")
def get_me(user: dict = Depends(get_current_user)) -> dict:
    return user