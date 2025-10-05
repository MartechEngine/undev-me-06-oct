from sqlalchemy.orm import Session
from ..schemas.competitor import CompetitorInsight

# Mock data for demonstration purposes
MOCK_COMPETITORS = [
    {"name": "competitor-a.com", "overlap": 82, "keywords": 1500, "backlinks": 4200},
    {"name": "competitor-b.com", "overlap": 71, "keywords": 1100, "backlinks": 3100},
    {"name": "competitor-c.com", "overlap": 55, "keywords": 1800, "backlinks": 6000},
]

def get_competitor_insights(db: Session, project_id: int, limit: int = 3) -> list[CompetitorInsight]:
    # In a real implementation, this would fetch and analyze data
    # from a database based on the project_id.
    return [CompetitorInsight(**data) for data in MOCK_COMPETITORS[:limit]]


class CRUDCompetitor:
    def get_competitor_insights(self, db: Session, project_id: int, limit: int = 3) -> list[CompetitorInsight]:
        return get_competitor_insights(db=db, project_id=project_id, limit=limit)

competitor = CRUDCompetitor()




