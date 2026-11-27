from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db.database import SessionLocal
from app.db.models import Customer

from app.services.auth_service import (
    hash_password,
    verify_password,
)

from app.services.jwt_service import (
    create_access_token,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=6, max_length=100)


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/register")
def register(request: RegisterRequest):

    db = SessionLocal()

    try:
        existing_customer = (
            db.query(Customer)
            .filter(Customer.email == request.email)
            .first()
        )

        if existing_customer:
            raise HTTPException(
                status_code=400,
                detail="Email already registered.",
            )

        customer = Customer(
            name=request.name,
            email=request.email,
            password_hash=hash_password(
                request.password
            ),
        )

        db.add(customer)
        db.commit()
        db.refresh(customer)

        return {
            "message": "Customer registered successfully.",
            "customer_id": customer.id,
        }

    finally:
        db.close()


@router.post("/login")
def login(request: LoginRequest):

    db = SessionLocal()

    try:
        customer = (
            db.query(Customer)
            .filter(Customer.email == request.email)
            .first()
        )

        if not customer:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password.",
            )

        if not verify_password(
            request.password,
            customer.password_hash,
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password.",
            )

        token = create_access_token(
            customer.id
        )

        return {
            "access_token": token,
            "token_type": "bearer",
            "customer_id": customer.id,
        }

    finally:
        db.close()