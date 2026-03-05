from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.auth import get_current_user, hash_password
from app.models.user import User
from app.models.sop import Department

router = APIRouter(prefix="/admin")
templates = Jinja2Templates(directory="app/templates")


async def _require_admin(request: Request):
    user = await get_current_user(request)
    if user.role != "admin":
        raise RedirectResponse(url="/", status_code=303)
    return user


@router.get("/team", response_class=HTMLResponse)
async def team_page(request: Request, db: AsyncSession = Depends(get_db)):
    user = await _require_admin(request)
    result = await db.execute(select(User).order_by(User.created_at))
    users = result.scalars().all()
    result = await db.execute(select(Department).order_by(Department.sort_order))
    departments = result.scalars().all()

    return templates.TemplateResponse("admin/team.html", {
        "request": request,
        "user": user,
        "users": users,
        "departments": departments,
    })


@router.post("/team/add-user")
async def add_user(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    role: str = Form("editor"),
    db: AsyncSession = Depends(get_db),
):
    await _require_admin(request)

    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none():
        return RedirectResponse(url="/admin/team?error=email_exists", status_code=303)

    new_user = User(name=name, email=email, password_hash=hash_password(password), role=role)
    db.add(new_user)
    await db.commit()
    return RedirectResponse(url="/admin/team", status_code=303)


@router.post("/team/delete-user/{user_id}")
async def delete_user(
    request: Request,
    user_id: int,
    db: AsyncSession = Depends(get_db),
):
    admin = await _require_admin(request)
    if admin.id == user_id:
        return RedirectResponse(url="/admin/team?error=self_delete", status_code=303)

    result = await db.execute(select(User).where(User.id == user_id))
    target = result.scalar_one_or_none()
    if target:
        await db.delete(target)
        await db.commit()
    return RedirectResponse(url="/admin/team", status_code=303)


@router.post("/departments/add")
async def add_department(
    request: Request,
    name: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    await _require_admin(request)
    slug = name.lower().replace(" ", "-")
    dept = Department(name=name, slug=slug)
    db.add(dept)
    await db.commit()
    return RedirectResponse(url="/admin/team", status_code=303)


@router.post("/departments/delete/{dept_id}")
async def delete_department(
    request: Request,
    dept_id: int,
    db: AsyncSession = Depends(get_db),
):
    await _require_admin(request)
    result = await db.execute(select(Department).where(Department.id == dept_id))
    dept = result.scalar_one_or_none()
    if dept:
        await db.delete(dept)
        await db.commit()
    return RedirectResponse(url="/admin/team", status_code=303)
