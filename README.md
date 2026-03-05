# SOP Creator Tool

A web-based tool for quickly creating, managing, and exporting Standard Operating Procedures (SOPs) for your company.

## Features
- AI-assisted SOP generation
- Structured templates by department/category
- Step-by-step procedure builder
- Export to PDF / Markdown / Google Docs
- Version history and approval workflow

## Stack
- FastAPI + Jinja2 + HTMX
- SQLAlchemy async + PostgreSQL (Supabase)
- Tailwind CSS (CDN)
- Claude AI for SOP drafting

## Getting Started

```bash
cd platform
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
