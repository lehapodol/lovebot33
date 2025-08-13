from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from ..states.report import ReportFlow
from ..db.session import get_sessionmaker
from ..config import Config
from ..repositories.reports import ReportRepo
from ..db.models import User, ReportStatus
from ..keyboards.inline import admin_report_actions

router = Router()

@router.callback_query(F.data.startswith("report:"))
async def start_report(cq: CallbackQuery, state: FSMContext):
    target_id = int(cq.data.split(":")[1])
    await state.set_state(ReportFlow.waiting_reason)
    await state.update_data(target_id=target_id)
    await cq.message.answer("Коротко опишите причину жалобы (до 400 символов).")
    await cq.answer()

@router.message(ReportFlow.waiting_reason)
async def receive_reason(m: Message, state: FSMContext):
    reason = (m.text or "").strip()
    if not reason:
        await m.answer("Пожалуйста, напишите текст причины.")
        return
    if len(reason) > 400:
        reason = reason[:400]

    cfg = Config.from_env()
    Session = get_sessionmaker(cfg.DATABASE_URL)
    data = await state.get_data()
    target_id = int(data.get("target_id"))

    async with Session() as s:
        rr = ReportRepo(s)
        rep = await rr.create(reporter_id=m.from_user.id, reported_id=target_id, reason=reason)
        # Confirm to reporter
        await m.answer("Спасибо! Жалоба отправлена на проверку модератору.")

        # Notify admins
        target_user = await s.get(User, target_id)
        reporter = await s.get(User, m.from_user.id)

    txt = (f"🚩 <b>Новая жалоба #{rep.id}</b>\n"
           f"От: {reporter.name if reporter else m.from_user.id} (id={m.from_user.id})\n"
           f"На: {target_user.name if target_user else target_id} (id={target_id})\n"
           f"Причина: {reason}")
    for admin_id in cfg.ADMIN_IDS:
        try:
            await m.bot.send_message(admin_id, txt, parse_mode="HTML",
                                     reply_markup=admin_report_actions(rep.id, target_id))
        except Exception:
            pass

    await state.clear()

@router.callback_query(F.data.startswith("admin:"))
async def admin_actions(cq: CallbackQuery):
    cfg = Config.from_env()
    if cq.from_user.id not in cfg.ADMIN_IDS:
        await cq.answer("Недостаточно прав.", show_alert=True)
        return

    parts = cq.data.split(":")
    action = parts[1]
    user_id = int(parts[2])
    report_id = int(parts[3])

    Session = get_sessionmaker(cfg.DATABASE_URL)
    async with Session() as s:
        user = await s.get(User, user_id)
        if not user:
            await cq.answer("Пользователь не найден.", show_alert=True)
            return
        if action == "ban":
            user.is_active = False
            await s.commit()
            await cq.message.edit_text(cq.message.text + "\n\n✅ Пользователь забанен.")
        elif action == "unban":
            user.is_active = True
            await s.commit()
            await cq.message.edit_text(cq.message.text + "\n\n♻️ Пользователь разбанен.")

        rr = ReportRepo(s)
        await rr.set_status(report_id, ReportStatus.closed.value)

    await cq.answer()
