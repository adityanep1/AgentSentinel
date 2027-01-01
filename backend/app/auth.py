import os
from threading import BoundedSemaphore
from datetime import UTC, datetime, timedelta
from backend.app.limits import auth_limit
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.database.session import database
from backend.app.models.entities import Token, User
from backend.app.schemas.contracts import Access, Credentials

router = APIRouter(prefix="/auth")
hasher = PasswordHasher()
hash_slots = BoundedSemaphore(2)
dummy = hasher.hash(token_urlsafe(32))


def digest(raw: str) -> str:
    return sha256(raw.encode()).hexdigest()


def identity(auth: HTTPAuthorizationCredentials = Depends(HTTPBearer(auto_error=False)),
             db: Session = Depends(database)) -> UUID:
    owner = auth and db.scalar(select(Token.user_id).where(
        Token.digest == digest(auth.credentials), Token.expires > func.now()))
    if not owner:
        raise HTTPException(401, "Authentication required")
    return owner


@router.post("/logout", status_code=204)
def logout(owner: UUID = Depends(identity), auth: HTTPAuthorizationCredentials = Depends(HTTPBearer()),
           db: Session = Depends(database)) -> Response:
    db.execute(update(Token).where(Token.user_id == owner, Token.digest == digest(auth.credentials))
               .values(expires=func.now()))
    db.commit()
    return Response(status_code=204)


@router.post("/register", status_code=201, dependencies=[Depends(auth_limit)])
def register(data: Credentials, db: Session = Depends(database)) -> dict[str, UUID]:
    if os.getenv("ALLOW_REGISTRATION", "1") != "1":
        raise HTTPException(403, "Registration disabled")
    with hash_slots:
        user = User(username=data.username, password_hash=hasher.hash(data.password.get_secret_value()))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username unavailable") from None
    return {"id": user.id}


@router.post("/login", dependencies=[Depends(auth_limit)])
def login(data: Credentials, response: Response, db: Session = Depends(database)) -> Access:
    user = db.scalar(select(User).where(User.username == data.username))
    try:
        with hash_slots:
            hasher.verify(user.password_hash if user else dummy, data.password.get_secret_value())
    except VerificationError:
        raise HTTPException(401, "Invalid credentials") from None
    if not user:
        raise HTTPException(401, "Invalid credentials")
    raw = token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(hours=1)
    db.add(Token(user_id=user.id, digest=digest(raw), expires=expires))
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return Access(access_token=raw, expires=expires)
