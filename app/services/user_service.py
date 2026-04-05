from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import Role, User
from app.schemas.user import UserCreate, UserUpdate
from app.security import hash_password


class UserServiceError(Exception):
    def __init__(self, message: str, code: str = "user_error"):
        super().__init__(message)
        self.message = message
        self.code = code


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def create_user(db: Session, data: UserCreate) -> User:
    if get_by_email(db, str(data.email)):
        raise UserServiceError("Email already registered", "email_taken")
    user = User(
        email=str(data.email).lower(),
        hashed_password=hash_password(data.password),
        role=data.role,
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise UserServiceError("Email already registered", "email_taken")
    db.refresh(user)
    return user


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)).all())


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def update_user(db: Session, user: User, data: UserUpdate, actor: User) -> User:
    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        if user.id == actor.id and not data.is_active:
            raise UserServiceError("Cannot deactivate your own account", "invalid_state")
        user.is_active = data.is_active
    if data.password is not None:
        user.hashed_password = hash_password(data.password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def ensure_seed_admin(db: Session, email: str, password: str) -> None:
    if db.scalar(select(User).limit(1)) is not None:
        return
    user = User(
        email=email.lower(),
        hashed_password=hash_password(password),
        role=Role.ADMIN,
        is_active=True,
    )
    db.add(user)
    db.commit()
