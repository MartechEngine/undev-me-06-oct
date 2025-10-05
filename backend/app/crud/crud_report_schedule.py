from typing import Any, Dict, Optional, Union

from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.report_schedule import ReportSchedule
from app.schemas.report_schedule import ReportScheduleCreate, ReportScheduleUpdate


class CRUDReportSchedule(CRUDBase[ReportSchedule, ReportScheduleCreate, ReportScheduleUpdate]):
    pass


report_schedule = CRUDReportSchedule(ReportSchedule)




