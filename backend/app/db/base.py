from sqlalchemy.orm import declarative_base

Base = declarative_base()

# Import models so they are registered with SQLAlchemy's metadata
# Do not remove these imports; they are required for Base.metadata.create_all()
from app.models import user  # noqa: F401
from app.models import credit  # noqa: F401
from app.models import project  # noqa: F401
from app.models import email_verification  # noqa: F401
from app.models import credit_pack  # noqa: F401
from app.models import credit_reservation  # noqa: F401
from app.models import payment_order  # noqa: F401
from app.models import project_domain  # noqa: F401
from app.models import project_competitor  # noqa: F401
from app.models import ai_competitor_candidate  # noqa: F401
from app.models import import_job  # noqa: F401
from app.models import external_api_payload  # noqa: F401
from app.models import crawl_results  # noqa: F401
from app.models import crawled_page  # noqa: F401
from app.models import page_asset  # noqa: F401
from app.models import scan_result  # noqa: F401
from app.models import gsc_performance  # noqa: F401
from app.models import gsc_sitemaps  # noqa: F401
from app.models import psi_results  # noqa: F401
from app.models import gsc_results  # noqa: F401
from app.models import serp_results  # noqa: F401
from app.models.library_item import LibraryItem  # noqa
from app.models.library_version import LibraryVersion  # noqa
from app.models.scan_summary_history import ScanSummaryHistory  # noqa: F401

# Additional models to ensure complete registration
from app.models import activity  # noqa: F401
from app.models import ai_assistant  # noqa: F401
from app.models import ai_writer_studio  # noqa: F401
from app.models import asset_library  # noqa: F401
from app.models import content  # noqa: F401
from app.models import content_audit  # noqa: F401
from app.models import content_planner  # noqa: F401
from app.models import data_banks  # noqa: F401
from app.models import evidence  # noqa: F401
from app.models import external_api_job  # noqa: F401
from app.models import folder  # noqa: F401
from app.models import invitation  # noqa: F401
from app.models import link_building  # noqa: F401
from app.models import market_explorer  # noqa: F401
from app.models import market_research  # noqa: F401
from app.models import notification  # noqa: F401
from app.models import privacy  # noqa: F401
from app.models import project_memory  # noqa: F401
from app.models import rank_tracker  # noqa: F401
from app.models import rbac  # noqa: F401
from app.models import reporting  # noqa: F401
from app.models import content_repurpose  # noqa: F401
from app.models import scan_issue  # noqa: F401
from app.models import scan_orchestration  # noqa: F401
from app.models import security_audit  # noqa: F401
from app.models import social  # noqa: F401
from app.models import totp  # noqa: F401
from app.models import organization  # noqa: F401




