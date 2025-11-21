from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, EmailStr
from database import SessionLocal
from typing import Annotated
from sqlalchemy.orm import Session
from models import User
from passlib.context import CryptContext
from jose import jwt
from datetime import timedelta, datetime, timezone

router = APIRouter(prefix="/auth", tags=["auth"])

SECRET_KEY = "8c72357d2fb6efcec9880cb6bbb20a62eacda6bd359e8dd2df68c7e5515cae96"
ALGORITHM = "HS256"

# Configuración del contexto de hasheo
bcryp_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# Función para hashear una contraseña
def hash_password(password: str) -> str:
    return bcryp_context.hash(password)


# Función para verificar una contraseña
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcryp_context.verify(plain_password, hashed_password)


def authenticate_user(username: str, password: str, db):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return False
    if not bcryp_context.verify(password, user.hashed_password):
        return False

    return user


def create_access_token(username: str, user_id: int, expires_delta: timedelta):
    encode = {"sub": username, "id": user_id}
    expires = datetime.now(timezone.utc) + expires_delta
    encode.update({"exp": expires})
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


class AuthRequest(BaseModel):
    email: EmailStr
    username: str = Field(max_length=120)
    first_name: str = Field(max_length=120)
    last_name: str = Field(max_length=120)
    password: str = Field(min_length=8, max_length=72)
    role: str = Field()


class Token(BaseModel):
    access_token: str
    token_type: str


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_user(db: db_dependency, body: AuthRequest):
    user = User(
        email=body.email,
        username=body.username,
        first_name=body.first_name,
        last_name=body.last_name,
        hashed_password=hash_password(body.password),
        role=body.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("")
async def get_users(db: db_dependency):
    users = db.query(User).all()
    return users


@router.post("/token", response_model=Token)
async def login_for_access_token(
    db: db_dependency, form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
):
    user = authenticate_user(form_data.username, form_data.password, db=db)
    if not user:
        return "Failed Authentication"

    token = create_access_token(user.username, user.id, timedelta(minutes=20))

    return {"access_token": token, "token_type": "bearer"}
