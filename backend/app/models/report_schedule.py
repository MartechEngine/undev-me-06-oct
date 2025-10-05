from sqlalchemy import Column, Integer, String, JSON, ForeignKey
from app.db.base import Base


class ReportSchedule(Base):
    __tablename__ = "report_schedules"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    report_template_id = Column(Integer, ForeignKey("report_templates.id"), nullable=False)
    recipients = Column(JSON, nullable=False)
    frequency = Column(String, nullable=False)
    day_of_week = Column(Integer, nullable=True)
    day_of_month = Column(Integer, nullable=True)





