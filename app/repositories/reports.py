from typing import List
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import Report, ReportStatus

class ReportRepo:
    def __init__(self, s: AsyncSession):
        self.s = s

    async def create(self, reporter_id: int, reported_id: int, reason: str) -> Report:
        r = Report(reporter_id=reporter_id, reported_id=reported_id, reason=reason, status=ReportStatus.open.value)
        self.s.add(r)
        await self.s.commit()
        await self.s.refresh(r)
        return r

    async def set_status(self, report_id: int, status: str):
        await self.s.execute(update(Report).where(Report.id == report_id).values(status=status))
        await self.s.commit()

    async def open_reports(self) -> List[Report]:
        res = await self.s.execute(select(Report).where(Report.status == ReportStatus.open.value).order_by(Report.created_at.desc()))
        return list(res.scalars().all())
