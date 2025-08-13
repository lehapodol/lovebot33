from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, func, or_
from typing import Dict, Any

from ..config import Config
from ..db.session import get_sessionmaker
from ..db.models import User, Report, ReportStatus
from ..states.admin_panel import AdminPanel

router = Router()
# этот роутер обрабатывает только админов
router.message.filter(lambda m: m.from_user and m.from_user.id in Config.from_env().ADMIN_IDS)
print("[admin_panel] router loaded")

# ---- helpers ----
def is_admin(uid: int) -> bool:
    return uid in Config.from_env().ADMIN_IDS

def sessionmaker():
    return get_sessionmaker(Config.from_env().DATABASE_URL)

async def get_filters(state: FSMContext) -> Dict[str, Any]:
    data = await state.get_data()
    return {
        "q": data.get("q", ""),
        "status": data.get("status", "all"),  # all|active|banned
        "page": int(data.get("page", 1)),
        "per_page": int(data.get("per_page", 10)),
    }

async def set_filters(state: FSMContext, **kwargs):
    cur = await get_filters(state)
    cur.update({k: v for k, v in kwargs.items() if v is not None})
    await state.update_data(**cur)

# ---- DASHBOARD (/report) ----
def dashboard_kb() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="👥 Все пользователи", callback_data="adm:dash:all")
    kb.button(text="⛔️ Заблокированные", callback_data="adm:dash:banned")
    kb.button(text="🔎 Поиск", callback_data="adm:dash:search")
    kb.button(text="📄 CSV", callback_data="adm:dash:csv")
    kb.button(text="🚩 Жалобы", callback_data="adm:dash:reports")
    kb.adjust(2, 2, 1)
    return kb

async def show_dashboard(target):
    text = "<b>Админ-панель</b>\nВыберите раздел:"
    kb = dashboard_kb().as_markup()
    if isinstance(target, Message):
        await target.answer(text, parse_mode="HTML", reply_markup=kb)
    else:
        await target.message.edit_text(text, parse_mode="HTML", reply_markup=kb)

@router.message(Command("report"))
async def admin_report_menu(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        await m.answer("Недостаточно прав.")
        return
    await set_filters(state, q="", status="all", page=1, per_page=10)
    await show_dashboard(m)

@router.callback_query(F.data == "adm:dash")
async def cb_dash(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await show_dashboard(cq)
    await cq.answer()

@router.callback_query(F.data == "adm:dash:all")
async def cb_dash_all(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await set_filters(state, status="all", q="", page=1)
    await send_users_list(cq, state)
    await cq.answer()

@router.callback_query(F.data == "adm:dash:banned")
async def cb_dash_banned(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await set_filters(state, status="banned", q="", page=1)
    await send_users_list(cq, state)
    await cq.answer()

@router.callback_query(F.data == "adm:dash:search")
async def cb_dash_search(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await state.set_state(AdminPanel.waiting_search)
    await cq.message.answer("Введите строку поиска (имя/username/био). Пустое — сброс.")
    await cq.answer()

@router.callback_query(F.data == "adm:dash:csv")
async def cb_dash_csv(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await export_csv(cq.message, state)
    await cq.answer()

@router.callback_query(F.data == "adm:dash:reports")
async def cb_dash_reports(cq: CallbackQuery):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await send_reports_list(cq, page=1)
    await cq.answer()

# ---- USERS LIST ----
def users_kb(total_pages: int, page: int) -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="🔎 Поиск", callback_data="adm:users:search")
    kb.button(text="🔄 Сброс",  callback_data="adm:users:reset")
    kb.button(text="📄 CSV",    callback_data="adm:users:csv")
    kb.button(text="🚩 Жалобы", callback_data="adm:reports")
    kb.button(text="⬅ Меню",    callback_data="adm:dash")
    kb.adjust(3, 2)

    nav = InlineKeyboardBuilder()
    if page > 1:
        nav.button(text="◀️ Пред", callback_data=f"adm:users:page:{page-1}")
    if page < total_pages:
        nav.button(text="След ▶️", callback_data=f"adm:users:page:{page+1}")
    nav.adjust(2)

    kb.attach(nav)
    return kb

async def send_users_list(target, state: FSMContext):
    flt = await get_filters(state)
    q = flt["q"].strip()
    status = flt["status"]
    page = max(1, flt["page"])
    per_page = min(50, max(5, flt["per_page"]))

    where = []
    if q:
        like = f"%{q}%"
        where.append(or_(User.name.ilike(like), User.username.ilike(like), User.bio.ilike(like)))
    if status == "active":
        where.append(User.is_active == True)
    elif status == "banned":
        where.append(User.is_active == False)

    Session = sessionmaker()
    async with Session() as s:
        base = select(User)
        for cond in where:
            base = base.where(cond)
        total = (await s.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        res = await s.execute(
            base.order_by(User.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
        )
        users = list(res.scalars().all())

    pages = max(1, (total + per_page - 1) // per_page)
    text_lines = [f"<b>Пользователи</b> ({total})"]
    if q:
        text_lines.append(f"Фильтр: <code>{q}</code>")
    text_lines.append(f"Стр. {page}/{pages}\n")

    kb = users_kb(pages, page)
    for u in users:
        label = f"👤 {u.name}, {u.age} • {u.city or '-'} • id={u.id} • {'активен' if u.is_active else 'бан'}"
        kb.button(text=label[:64], callback_data=f"adm:user:{u.id}")
    kb.adjust(1)

    txt = "\n".join(text_lines)
    if isinstance(target, Message):
        await target.answer(txt, parse_mode="HTML", reply_markup=kb.as_markup())
    else:
        await target.message.edit_text(txt, parse_mode="HTML", reply_markup=kb.as_markup())

# ---- USER DETAIL ----
def user_actions_kb(user_id: int, is_active: bool) -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    if is_active:
        kb.button(text="🔒 Забанить", callback_data=f"adm:ban:{user_id}")
    else:
        kb.button(text="✅ Разбанить", callback_data=f"adm:unban:{user_id}")
    kb.button(text="⬅ Назад к списку", callback_data="adm:users")
    kb.button(text="⬅ Меню", callback_data="adm:dash")
    kb.adjust(2, 1)
    return kb

async def send_user_detail(cq: CallbackQuery, user_id: int):
    Session = sessionmaker()
    async with Session() as s:
        u = await s.get(User, user_id)
    if not u:
        await cq.answer("Пользователь не найден.", show_alert=True)
        return
    text = (f"👤 <b>{u.name}</b>, {u.age}\n"
            f"ID: <code>{u.id}</code>\n"
            f"Username: @{u.username or '-'}\n"
            f"Пол/ищу: {u.gender} / {u.seek}\n"
            f"Город: {u.city or '-'}\n"
            f"Диапазон: {u.search_min_age}-{u.search_max_age}\n"
            f"Только мой город: {'Да' if u.only_my_city else 'Нет'}\n"
            f"Статус: {'активен' if u.is_active else 'бан'}\n\n"
            f"{u.bio or ''}")
    kb = user_actions_kb(u.id, u.is_active)
    await cq.message.edit_text(text, parse_mode="HTML", reply_markup=kb.as_markup())

# ---- CSV ----
async def export_csv(message: Message, state: FSMContext):
    flt = await get_filters(state)
    q = flt["q"].strip()
    status = flt["status"]

    where = []
    if q:
        like = f"%{q}%"
        where.append(or_(User.name.ilike(like), User.username.ilike(like), User.bio.ilike(like)))
    if status == "active":
        where.append(User.is_active == True)
    elif status == "banned":
        where.append(User.is_active == False)

    Session = sessionmaker()
    async with Session() as s:
        base = select(User)
        for cond in where:
            base = base.where(cond)
        res = await s.execute(base.order_by(User.created_at.desc()))
        users = list(res.scalars().all())

    rows = ["id,username,name,age,gender,seek,city,bio,only_my_city,min_age,max_age,is_active,created_at"]
    for u in users:
        row = [
            str(u.id),
            (u.username or "").replace(",", " "),
            u.name.replace(",", " "),
            str(u.age),
            u.gender, u.seek,
            (u.city or "").replace(",", " "),
            (u.bio or "").replace("\n", " ").replace(",", " "),
            "1" if u.only_my_city else "0",
            str(u.search_min_age), str(u.search_max_age),
            "1" if u.is_active else "0",
            str(u.created_at),
        ]
        rows.append(",".join(row))
    data = "\n".join(rows).encode("utf-8")
    await message.answer_document(BufferedInputFile(data, filename="users.csv"))

# ---- REPORTS ----
async def send_reports_list(target, page: int = 1, per_page: int = 10, status_filter: str = "open"):
    Session = sessionmaker()
    async with Session() as s:
        base = select(Report).order_by(Report.created_at.desc())
        if status_filter == "open":
            base = base.where(Report.status == ReportStatus.open.value)
        elif status_filter == "closed":
            base = base.where(Report.status == ReportStatus.closed.value)
        total = (await s.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        res = await s.execute(base.offset((page - 1) * per_page).limit(per_page))
        reports = list(res.scalars().all())

    pages = max(1, (total + per_page - 1) // per_page)
    text = [f"<b>Жалобы</b> ({total})", f"Стр. {page}/{pages}", ""]
    for r in reports:
        text.append(f"#{r.id}: от <code>{r.reporter_id}</code> на <code>{r.reported_id}</code>\nПричина: {r.reason}\n")

    kb = InlineKeyboardBuilder()
    if page > 1:
        kb.button(text="◀️ Пред", callback_data=f"adm:reports:page:{page-1}")
    if page < pages:
        kb.button(text="След ▶️", callback_data=f"adm:reports:page:{page+1}")
    kb.button(text="⬅ Меню", callback_data="adm:dash")
    kb.adjust(2, 1)

    txt = "\n".join(text)
    if isinstance(target, Message):
        await target.answer(txt, parse_mode="HTML", reply_markup=kb.as_markup())
    else:
        await target.message.edit_text(txt, parse_mode="HTML", reply_markup=kb.as_markup())

# ---- handlers (users/reports) ----
@router.message(Command("admin"))
async def admin_entry(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        await m.answer("Недостаточно прав.")
        return
    await set_filters(state, q="", status="all", page=1, per_page=10)
    await send_users_list(m, state)

@router.message(Command("admin"))
async def admin_entry_alias(m: Message, state: FSMContext):
    # запасной вариант, если Command не сработал
    if (m.text or "").strip().lower().startswith("/admin"):
        return await admin_entry(m, state)

@router.callback_query(F.data == "adm:users")
async def cb_users_root(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await set_filters(state, page=1)
    await send_users_list(cq, state)
    await cq.answer()

@router.callback_query(F.data.startswith("adm:users:page:"))
async def cb_users_page(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    page = int(cq.data.split(":")[-1])
    await set_filters(state, page=page)
    await send_users_list(cq, state)
    await cq.answer()

@router.callback_query(F.data == "adm:users:search")
async def cb_users_search(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await state.set_state(AdminPanel.waiting_search)
    await cq.message.answer("Введите строку поиска (имя/username/био). Для сброса отправьте пустое.")
    await cq.answer()

@router.message(AdminPanel.waiting_search)
async def on_search_text(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        await m.answer("Недостаточно прав."); return
    query = (m.text or "").strip()
    await state.clear()
    await set_filters(state, q=query, page=1)
    await send_users_list(m, state)

@router.callback_query(F.data == "adm:users:reset")
async def cb_users_reset(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await set_filters(state, q="", status="all", page=1)
    await send_users_list(cq, state)
    await cq.answer("Сброшено.")

@router.callback_query(F.data == "adm:users:csv")
async def cb_users_csv(cq: CallbackQuery, state: FSMContext):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await export_csv(cq.message, state)
    await cq.answer()

@router.callback_query(F.data.startswith("adm:user:"))
async def cb_open_user(cq: CallbackQuery):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    user_id = int(cq.data.split(":")[-1])
    await send_user_detail(cq, user_id)
    await cq.answer()

@router.callback_query(F.data.startswith("adm:ban:"))
async def cb_ban(cq: CallbackQuery):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    uid = int(cq.data.split(":")[-1])
    Session = sessionmaker()
    async with Session() as s:
        u = await s.get(User, uid)
        if not u:
            await cq.answer("Не найден.", show_alert=True); return
        u.is_active = False
        await s.commit()
    await send_user_detail(cq, uid)
    await cq.answer("Забанен.")

@router.callback_query(F.data.startswith("adm:unban:"))
async def cb_unban(cq: CallbackQuery):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    uid = int(cq.data.split(":")[-1])
    Session = sessionmaker()
    async with Session() as s:
        u = await s.get(User, uid)
        if not u:
            await cq.answer("Не найден.", show_alert=True); return
        u.is_active = True
        await s.commit()
    await send_user_detail(cq, uid)
    await cq.answer("Разбанен.")

@router.callback_query(F.data == "adm:reports")
async def cb_reports(cq: CallbackQuery):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    await send_reports_list(cq, page=1)
    await cq.answer()

@router.callback_query(F.data.startswith("adm:reports:page:"))
async def cb_reports_page(cq: CallbackQuery):
    if not is_admin(cq.from_user.id):
        await cq.answer("Недостаточно прав.", show_alert=True); return
    page = int(cq.data.split(":")[-1])
    await send_reports_list(cq, page=page)
    await cq.answer()
