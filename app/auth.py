from functools import wraps

import bcrypt
from fastapi import Request, HTTPException
from itsdangerous import URLSafeSerializer

from app.config import settings

serializer = URLSafeSerializer(settings.secret_key)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def create_session_token(user_id: int) -> str:
    return serializer.dumps({"user_id": user_id})


def get_user_id_from_token(token: str) -> int | None:
    try:
        data = serializer.loads(token)
        return data["user_id"]
    except Exception:
        return None


async def get_current_user(request: Request):
    from sqlalchemy import select
    from app.database import async_session
    from app.models.user import User

    token = request.cookies.get("session")
    if not token:
        raise HTTPException(status_code=303, headers={"Location": "/login"})

    user_id = get_user_id_from_token(token)
    if not user_id:
        raise HTTPException(status_code=303, headers={"Location": "/login"})

    async with async_session() as db:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=303, headers={"Location": "/login"})

    return user


def require_role(*roles):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            request = kwargs.get("request") or args[0]
            user = await get_current_user(request)
            if user.role not in roles:
                raise HTTPException(status_code=403, detail="Forbidden")
            kwargs["current_user"] = user
            return await func(*args, **kwargs)
        return wrapper
    return decorator
