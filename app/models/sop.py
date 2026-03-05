from datetime import datetime

from sqlalchemy import String, Integer, DateTime, ForeignKey, Text, JSON, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    sops: Mapped[list["SOP"]] = relationship(back_populates="department")


class SOP(Base):
    __tablename__ = "sops"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft, pending, published, archived
    current_version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    department: Mapped["Department"] = relationship(back_populates="sops")
    author: Mapped["User"] = relationship(foreign_keys=[author_id])
    versions: Mapped[list["SOPVersion"]] = relationship(back_populates="sop", order_by="SOPVersion.version_number.desc()")
    comments: Mapped[list["Comment"]] = relationship(back_populates="sop", order_by="Comment.created_at.desc()")


class SOPVersion(Base):
    __tablename__ = "sop_versions"

    id: Mapped[int] = mapped_column(primary_key=True)
    sop_id: Mapped[int] = mapped_column(ForeignKey("sops.id"))
    version_number: Mapped[int] = mapped_column(Integer)
    content: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sop: Mapped["SOP"] = relationship(back_populates="versions")
    creator: Mapped["User"] = relationship(foreign_keys=[created_by])
    approval: Mapped["Approval | None"] = relationship(back_populates="sop_version", uselist=False)


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    sop_version_id: Mapped[int] = mapped_column(ForeignKey("sop_versions.id"))
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, approved, rejected
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sop_version: Mapped["SOPVersion"] = relationship(back_populates="approval")
    reviewer: Mapped["User | None"] = relationship(foreign_keys=[reviewer_id])


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    sop_id: Mapped[int] = mapped_column(ForeignKey("sops.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(Text)
    comment_type: Mapped[str] = mapped_column(String(20), default="comment")  # comment, suggestion
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sop: Mapped["SOP"] = relationship(back_populates="comments")
    user: Mapped["User"] = relationship(foreign_keys=[user_id])


# Import User here to avoid circular imports
from app.models.user import User  # noqa: E402, F811
