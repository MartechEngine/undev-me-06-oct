from typing import Any, Dict, Optional, Union

from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.report_template import ReportTemplate
from app.schemas.report_template import ReportTemplateCreate, ReportTemplateUpdate


class CRUDReportTemplate(CRUDBase[ReportTemplate, ReportTemplateCreate, ReportTemplateUpdate]):
    pass


report_template = CRUDReportTemplate(ReportTemplate)




