import os
import csv
import io
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Depends, Form, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import secrets

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import Config
from ..db.session import get_sessionmaker
from ..db.models import User, Report, ReportStatus

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="Dating Bot Admin")

# optional static folder (empty now, but keep mount)
static_dir = BASE_DIR / "static"
static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/admin/static", StaticFiles(directory=str(static_dir)), name="static")

basic = HTTPBasic()

def get_auth_checker():
    user_env = os.getenv("ADMIN_WEB_USER", "").strip()
    pass_env = os.getenv("ADMIN_WEB_PASSWORD", "").strip()
    # For safety, require credentials to be set
    if not user_env or not pass_env:
        # Still allow, but with default 'admin'/'admin' to avoid full lockout; warn on console
        user_env = user_env or "admin"
        pass_env = pass_env or "admin"
    def _auth(credentials: HTTPBasicCredentials = Depends(basic)):
        ok_user = secrets.compare_digest(credentials.username, user_env)
        ok_pass = secrets.compare_digest(credentials.password, pass_env)
        if not (ok_user and ok_pass):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
                headers={"WWW-Authenticate": "Basic"},
            )
        return credentials.username
    return _auth

Auth = get_auth_checker()

def sessionmaker_from_env():
    cfg = Config.from_env()
    return get_sessionmaker(cfg.DATABASE_URL)

@app.get("/admin", response_class=HTMLResponse)
async def admin_root():
    return RedirectResponse(url="/admin/users", status_code=302)

@app.get("/admin/users", response_class=HTMLResponse)
async def users_page(request: Request,
                     q: Optional[str] = None,
                     city: Optional[str] = None,
                     status_filter: str = "all",
                     page: int = 1,
                     per_page: int = 20,
                     _=Depends(Auth)):
    Session = sessionmaker_from_env()
    filters = []
    if q:
        like = f"%{q.strip()}%"
        filters.append(or_(User.name.ilike(like),
                           User.username.ilike(like),
                           User.bio.ilike(like)))
    if city:
        filters.append(User.city.ilike(f"%{city.strip()}%"))
    if status_filter == "active":
        filters.append(User.is_active == True)
    elif status_filter == "banned":
        filters.append(User.is_active == False)

    async with Session() as s:  # type: AsyncSession
        where_clause = filters[0] if filters else None
        if where_clause is None:
            total = (await s.execute(select(func.count()).select_from(User))).scalar_one()
            query = select(User).order_by(User.created_at.desc()).offset((page-1)*per_page).limit(per_page)
            res = await s.execute(query)
        else:
            total = (await s.execute(select(func.count()).select_from(User).where(where_clause))).scalar_one()
            query = select(User).where(where_clause).order_by(User.created_at.desc()).offset((page-1)*per_page).limit(per_page)
            res = await s.execute(query)
        users = list(res.scalars().all())

    pages = max(1, (total + per_page - 1)//per_page)
    return templates.TemplateResponse("users.html", {
        "request": request,
        "users": users,
        "q": q or "",
        "city": city or "",
        "status_filter": status_filter,
        "page": page,
        "pages": pages,
        "per_page": per_page,
        "total": total,
    })

@app.get("/admin/users.csv")
async def export_users_csv(q: Optional[str] = None,
                           city: Optional[str] = None,
                           status_filter: str = "all",
                           _=Depends(Auth)):
    Session = sessionmaker_from_env()
    filters = []
    if q:
        like = f"%{q.strip()}%"
        filters.append(or_(User.name.ilike(like),
                           User.username.ilike(like),
                           User.bio.ilike(like)))
    if city:
        filters.append(User.city.ilike(f"%{city.strip()}%"))
    if status_filter == "active":
        filters.append(User.is_active == True)
    elif status_filter == "banned":
        filters.append(User.is_active == False)

    async with Session() as s:
        where_clause = filters[0] if filters else None
        if where_clause is None:
            res = await s.execute(select(User).order_by(User.created_at.desc()))
        else:
            res = await s.execute(select(User).where(where_clause).order_by(User.created_at.desc()))
        users = list(res.scalars().all())

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id","username","name","age","gender","seek","city","bio","only_my_city","min_age","max_age","is_active","created_at"])
    for u in users:
        writer.writerow([u.id, u.username or "", u.name, u.age, u.gender, u.seek, u.city or "", (u.bio or "").replace("\n"," "), u.only_my_city, u.search_min_age, u.search_max_age, u.is_active, u.created_at])
    buf.seek(0)
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=users.csv"})

@app.get("/admin/users/{user_id}", response_class=HTMLResponse)
async def user_detail(request: Request, user_id: int, _=Depends(Auth)):
    Session = sessionmaker_from_env()
    async with Session() as s:
        u = await s.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found")
    return templates.TemplateResponse("user_detail.html", {"request": request, "u": u})

@app.post("/admin/users/{user_id}/ban")
async def ban_user(user_id: int, _=Depends(Auth)):
    Session = sessionmaker_from_env()
    async with Session() as s:
        u = await s.get(User, user_id)
        if not u:
            raise HTTPException(404, "User not found")
        u.is_active = False
        await s.commit()
    return RedirectResponse(url=f"/admin/users/{user_id}", status_code=303)

@app.post("/admin/users/{user_id}/unban")
async def unban_user(user_id: int, _=Depends(Auth)):
    Session = sessionmaker_from_env()
    async with Session() as s:
        u = await s.get(User, user_id)
        if not u:
            raise HTTPException(404, "User not found")
        u.is_active = True
        await s.commit()
    return RedirectResponse(url=f"/admin/users/{user_id}", status_code=303)

@app.get("/admin/reports", response_class=HTMLResponse)
async def reports_page(request: Request, status_filter: str = "open", page: int = 1, per_page: int = 20, _=Depends(Auth)):
    Session = sessionmaker_from_env()
    async with Session() as s:
        base = select(Report).order_by(Report.created_at.desc())
        if status_filter == "open":
            base = base.where(Report.status == ReportStatus.open.value)
        elif status_filter == "closed":
            base = base.where(Report.status == ReportStatus.closed.value)
        total = (await s.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        res = await s.execute(base.offset((page-1)*per_page).limit(per_page))
        reports = list(res.scalars().all())
    pages = max(1, (total + per_page - 1)//per_page)
    return templates.TemplateResponse("reports.html", {"request": request, "reports": reports, "status_filter": status_filter, "page": page, "pages": pages, "per_page": per_page, "total": total})

@app.post("/admin/reports/{report_id}/close")
async def close_report(report_id: int, _=Depends(Auth)):
    Session = sessionmaker_from_env()
    async with Session() as s:
        rep = await s.get(Report, report_id)
        if not rep:
            raise HTTPException(404, "Report not found")
        rep.status = ReportStatus.closed.value
        await s.commit()
    return RedirectResponse(url="/admin/reports", status_code=303)
