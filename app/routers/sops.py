import json

from fastapi import APIRouter, Request, Depends, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.models.sop import SOP, SOPVersion, Department, Comment, Approval
from app.services.ai_drafter import draft_sop
from app.services.export import sop_to_markdown, sop_to_pdf

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


async def _sidebar_context(db: AsyncSession):
    result = await db.execute(select(Department).order_by(Department.sort_order))
    return result.scalars().all()


@router.get("/", response_class=HTMLResponse)
async def sop_list(
    request: Request,
    department: str | None = None,
    q: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    departments = await _sidebar_context(db)

    query = select(SOP).options(selectinload(SOP.department), selectinload(SOP.author))

    if department:
        query = query.join(Department).where(Department.slug == department)
    if q:
        query = query.where(SOP.title.ilike(f"%{q}%"))

    query = query.order_by(SOP.updated_at.desc())
    result = await db.execute(query)
    sops = result.scalars().all()

    return templates.TemplateResponse("sops/list.html", {
        "request": request,
        "user": user,
        "sops": sops,
        "departments": departments,
        "current_dept": department,
        "search_query": q or "",
    })


@router.get("/sops/new", response_class=HTMLResponse)
async def create_sop_page(request: Request, db: AsyncSession = Depends(get_db)):
    user = await get_current_user(request)
    if user.role == "viewer":
        return RedirectResponse(url="/", status_code=303)
    departments = await _sidebar_context(db)
    return templates.TemplateResponse("sops/create.html", {
        "request": request,
        "user": user,
        "departments": departments,
    })


@router.post("/sops/new")
async def create_sop(
    request: Request,
    title: str = Form(...),
    department_id: int = Form(...),
    content_json: str = Form("{}"),
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    if user.role == "viewer":
        return RedirectResponse(url="/", status_code=303)

    content = json.loads(content_json) if content_json else {}

    sop = SOP(title=title, department_id=department_id, author_id=user.id, status="draft", current_version=1)
    db.add(sop)
    await db.flush()

    version = SOPVersion(sop_id=sop.id, version_number=1, content=content, created_by=user.id, change_summary="Initial draft")
    db.add(version)
    await db.commit()

    return RedirectResponse(url=f"/sops/{sop.id}", status_code=303)


@router.post("/sops/ai-draft")
async def ai_draft(
    request: Request,
    title: str = Form(""),
    description: str = Form(...),
):
    user = await get_current_user(request)
    content = await draft_sop(description, title)
    return templates.TemplateResponse("sops/_content_form.html", {
        "request": request,
        "content": content,
        "user": user,
    })


@router.get("/sops/{sop_id}", response_class=HTMLResponse)
async def view_sop(
    request: Request,
    sop_id: int,
    version: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    departments = await _sidebar_context(db)

    result = await db.execute(
        select(SOP)
        .options(selectinload(SOP.department), selectinload(SOP.author), selectinload(SOP.versions), selectinload(SOP.comments).selectinload(Comment.user))
        .where(SOP.id == sop_id)
    )
    sop = result.scalar_one_or_none()
    if not sop:
        return RedirectResponse(url="/", status_code=303)

    if version:
        ver = next((v for v in sop.versions if v.version_number == version), sop.versions[0])
    else:
        ver = sop.versions[0] if sop.versions else None

    return templates.TemplateResponse("sops/view.html", {
        "request": request,
        "user": user,
        "sop": sop,
        "version": ver,
        "departments": departments,
    })


@router.get("/sops/{sop_id}/edit", response_class=HTMLResponse)
async def edit_sop_page(
    request: Request,
    sop_id: int,
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    if user.role == "viewer":
        return RedirectResponse(url=f"/sops/{sop_id}", status_code=303)

    departments = await _sidebar_context(db)
    result = await db.execute(
        select(SOP).options(selectinload(SOP.versions)).where(SOP.id == sop_id)
    )
    sop = result.scalar_one_or_none()
    if not sop:
        return RedirectResponse(url="/", status_code=303)

    current_ver = sop.versions[0] if sop.versions else None

    return templates.TemplateResponse("sops/edit.html", {
        "request": request,
        "user": user,
        "sop": sop,
        "content": current_ver.content if current_ver else {},
        "departments": departments,
    })


@router.post("/sops/{sop_id}/edit")
async def save_sop_edit(
    request: Request,
    sop_id: int,
    title: str = Form(...),
    department_id: int = Form(...),
    content_json: str = Form("{}"),
    change_summary: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    if user.role == "viewer":
        return RedirectResponse(url=f"/sops/{sop_id}", status_code=303)

    result = await db.execute(select(SOP).where(SOP.id == sop_id))
    sop = result.scalar_one_or_none()
    if not sop:
        return RedirectResponse(url="/", status_code=303)

    content = json.loads(content_json)
    new_version_num = sop.current_version + 1

    version = SOPVersion(
        sop_id=sop.id,
        version_number=new_version_num,
        content=content,
        created_by=user.id,
        change_summary=change_summary or f"Version {new_version_num}",
    )
    db.add(version)

    sop.title = title
    sop.department_id = department_id
    sop.current_version = new_version_num
    await db.commit()

    return RedirectResponse(url=f"/sops/{sop_id}", status_code=303)


@router.post("/sops/{sop_id}/submit")
async def submit_for_approval(
    request: Request,
    sop_id: int,
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    result = await db.execute(
        select(SOP).options(selectinload(SOP.versions)).where(SOP.id == sop_id)
    )
    sop = result.scalar_one_or_none()
    if not sop:
        return RedirectResponse(url="/", status_code=303)

    sop.status = "pending"
    latest = sop.versions[0] if sop.versions else None
    if latest:
        approval = Approval(sop_version_id=latest.id, status="pending")
        db.add(approval)

    await db.commit()
    return RedirectResponse(url=f"/sops/{sop_id}", status_code=303)


@router.post("/sops/{sop_id}/comments")
async def add_comment(
    request: Request,
    sop_id: int,
    body: str = Form(...),
    comment_type: str = Form("comment"),
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    comment = Comment(sop_id=sop_id, user_id=user.id, body=body, comment_type=comment_type)
    db.add(comment)
    await db.commit()
    return RedirectResponse(url=f"/sops/{sop_id}", status_code=303)


@router.get("/sops/{sop_id}/export/{fmt}")
async def export_sop(
    request: Request,
    sop_id: int,
    fmt: str,
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    result = await db.execute(
        select(SOP).options(selectinload(SOP.versions)).where(SOP.id == sop_id)
    )
    sop = result.scalar_one_or_none()
    if not sop or not sop.versions:
        return RedirectResponse(url="/", status_code=303)

    ver = sop.versions[0]

    if fmt == "md":
        text = sop_to_markdown(sop.title, ver.content, ver.version_number)
        return Response(content=text, media_type="text/markdown",
                        headers={"Content-Disposition": f'attachment; filename="{sop.title}.md"'})
    elif fmt == "pdf":
        pdf_bytes = sop_to_pdf(sop.title, ver.content, ver.version_number)
        return Response(content=pdf_bytes, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{sop.title}.pdf"'})

    return RedirectResponse(url=f"/sops/{sop_id}", status_code=303)
