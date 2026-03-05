# SOP Creator Tool — Design Doc

## Overview
Web-based tool for a small team (2-10 people) to create, manage, approve, and export Standard Operating Procedures with AI assistance.

## Stack
- **Backend**: FastAPI + SQLAlchemy async + PostgreSQL (Supabase free tier)
- **Frontend**: Jinja2 + HTMX + Tailwind CDN
- **AI**: Claude API for SOP drafting
- **Auth**: bcrypt + itsdangerous sessions
- **Deploy**: Render.com (free tier)
- **Export**: PDF (weasyprint) + Markdown + Google Drive (Phase 2)

## Data Model

| Table | Key Fields |
|-------|-----------|
| users | id, email, name, password_hash, role (admin/editor/viewer), created_at |
| departments | id, name, slug, sort_order |
| sops | id, title, department_id, author_id, status (draft/pending/published/archived), current_version, created_at, updated_at |
| sop_versions | id, sop_id, version_number, content (JSON), created_by, change_summary, created_at |
| approvals | id, sop_version_id, reviewer_id, status (pending/approved/rejected), comment, decided_at |
| comments | id, sop_id, user_id, body, type (comment/suggestion), resolved, created_at |

SOP content JSON follows the sop-creator skill format: purpose, audience, tools, prerequisites, steps (with expected results and warnings), quality checks, common problems.

## Pages (6)
1. **SOP List** — department sidebar, status badges, search
2. **SOP View** — content + comments tab + history tab
3. **SOP Create** — manual form OR AI draft (describe process, Claude generates)
4. **SOP Edit** — edit sections, save creates new version, submit for approval
5. **Approval Queue** — admin/editors review pending SOPs
6. **Team Settings** — admin manages users and departments

## User Roles
- **Admin**: full access, manage team, approve SOPs, manage departments
- **Editor**: create/edit SOPs, approve SOPs, comment
- **Viewer**: read SOPs, add comments/suggestions

## Auth Flow
- Admin creates user accounts manually (MVP, no email invites)
- Session-based auth with bcrypt password hashing

## Phases
### Phase 1 (MVP)
- Auth + user management
- SOP CRUD with manual + AI drafting
- Departments with sidebar nav
- Version history
- Approval workflow (draft -> pending -> published)
- Comments/suggestions
- PDF + Markdown download

### Phase 2
- Email invites (SendGrid)
- Google Drive export on publish
- Migration importer (Google Docs, Sheets, Word, PDF)
- Custom domain
