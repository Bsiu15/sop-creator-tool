from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import engine, Base
from app.models.user import User
from app.models.sop import Department, SOP, SOPVersion, Approval, Comment
from app.auth import hash_password
from app.routers import auth, sops, approvals, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed admin user if no users exist
    from app.database import async_session
    from sqlalchemy import select, func
    async with async_session() as db:
        result = await db.execute(select(func.count(User.id)))
        count = result.scalar()
        if count == 0:
            admin_user = User(
                email="admin@company.com",
                name="Admin",
                password_hash=hash_password("changeme"),
                role="admin",
            )
            db.add(admin_user)
            await db.commit()

    yield

    await engine.dispose()


app = FastAPI(title="SOP Creator", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth.router)
app.include_router(sops.router)
app.include_router(approvals.router)
app.include_router(admin.router)
