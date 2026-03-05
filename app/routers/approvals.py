from datetime import datetime, timezone

from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.auth import get_current_user
from app.models.sop import Approval, SOP, SOPVersion, Department

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/approvals", response_class=HTMLResponse)
async def approval_queue(request: Request, db: AsyncSession = Depends(get_db)):
    user = await get_current_user(request)
    if user.role == "viewer":
        return RedirectResponse(url="/", status_code=303)

    result = await db.execute(select(Department).order_by(Department.sort_order))
    departments = result.scalars().all()

    result = await db.execute(
        select(Approval)
        .where(Approval.status == "pending")
        .options(
            selectinload(Approval.sop_version).selectinload(SOPVersion.sop).selectinload(SOP.department),
            selectinload(Approval.sop_version).selectinload(SOPVersion.creator),
        )
        .order_by(Approval.id.desc())
    )
    pending = result.scalars().all()

    return templates.TemplateResponse("sops/approvals.html", {
        "request": request,
        "user": user,
        "pending": pending,
        "departments": departments,
    })


@router.post("/approvals/{approval_id}")
async def decide_approval(
    request: Request,
    approval_id: int,
    decision: str = Form(...),
    comment: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    user = await get_current_user(request)
    if user.role == "viewer":
        return RedirectResponse(url="/", status_code=303)

    result = await db.execute(
        select(Approval)
        .options(selectinload(Approval.sop_version).selectinload(SOPVersion.sop))
        .where(Approval.id == approval_id)
    )
    approval = result.scalar_one_or_none()
    if not approval:
        return RedirectResponse(url="/approvals", status_code=303)

    approval.status = decision  # "approved" or "rejected"
    approval.reviewer_id = user.id
    approval.comment = comment or None
    approval.decided_at = datetime.now(timezone.utc)

    sop = approval.sop_version.sop
    if decision == "approved":
        sop.status = "published"
    elif decision == "rejected":
        sop.status = "draft"

    await db.commit()
    return RedirectResponse(url="/approvals", status_code=303)
