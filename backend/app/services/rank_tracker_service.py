"""
Rank Tracker Service

Manages keyword tracking subscriptions, ranking data collection, and SERP monitoring.
Provides subscription fulfillment, ranking analysis, and competitive intelligence.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc, func
import asyncio
from app.core.logging import get_logger

from app.models.rank_tracker import TrackedKeyword, RankingHistory, SERPFeature, LocalRanking
from app.models.project import Project
from app.services.external_api_gateway import ExternalAPIGateway
from app.services.credit_service import CreditService
from app.services.gateway_service import call_provider_internal
from app.models.user import User

logger = get_logger(__name__)


class RankTrackerService:
    """
    Service for managing keyword rank tracking and SERP monitoring.
    
    Handles subscription management, daily rank checks, historical analysis,
    and competitive intelligence for SEO keyword tracking.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.api_gateway = ExternalAPIGateway()
        self.credit_service = CreditService(db)
    
    # Subscription Management
    
    async def start_tracking_keyword(
        self,
        project_id: int,
        user_id: int,
        keyword: str,
        target_url: Optional[str] = None,
        location: Optional[str] = None,
        search_engine: str = "google",
        device: str = "desktop",
        check_frequency: str = "daily"
    ) -> Dict[str, Any]:
        """Start tracking a new keyword for ranking positions."""
        
        # Check if keyword is already being tracked
        existing = self.db.query(TrackedKeyword).filter(
            and_(
                TrackedKeyword.project_id == project_id,
                TrackedKeyword.keyword == keyword,
                TrackedKeyword.location == location,
                TrackedKeyword.search_engine == search_engine,
                TrackedKeyword.device == device
            )
        ).first()
        
        if existing:
            if existing.status == "stopped":
                # Reactivate stopped keyword
                existing.status = "active"
                existing.updated_at = datetime.now(timezone.utc)
                existing.next_check = self._calculate_next_check(check_frequency)
                self.db.commit()
                return {"message": "Keyword tracking reactivated", "keyword_id": existing.id}
            else:
                return {"error": "Keyword is already being tracked", "keyword_id": existing.id}
        
        # Calculate cost and check credits
        cost_per_check = self._calculate_check_cost(search_engine, location is not None)
        
        # Check if user has sufficient credits for at least 7 days
        min_credits_needed = cost_per_check * 7
        if not await self.credit_service.check_sufficient_credits(user_id, min_credits_needed):
            return {"error": "Insufficient credits for keyword tracking", "credits_needed": min_credits_needed}
        
        # Create tracked keyword
        tracked_keyword = TrackedKeyword(
            project_id=project_id,
            keyword=keyword,
            target_url=target_url,
            status="active",
            search_engine=search_engine,
            location=location,
            device=device,
            check_frequency=check_frequency,
            cost_per_check=cost_per_check,
            next_check=self._calculate_next_check(check_frequency)
        )
        
        self.db.add(tracked_keyword)
        self.db.commit()
        self.db.refresh(tracked_keyword)
        
        # Perform initial rank check
        try:
            await self._perform_rank_check(tracked_keyword, user_id)
        except Exception as e:
            logger.error("Initial rank check failed", keyword=keyword, exc_info=e)
        
        return {
            "message": "Keyword tracking started successfully",
            "keyword_id": tracked_keyword.id,
            "cost_per_check": cost_per_check,
            "next_check": tracked_keyword.next_check.isoformat()
        }
    
    async def pause_tracking_keyword(self, keyword_id: int, user_id: int) -> Dict[str, Any]:
        """Pause tracking for a keyword."""
        
        tracked_keyword = self.db.query(TrackedKeyword).filter(
            TrackedKeyword.id == keyword_id
        ).first()
        
        if not tracked_keyword:
            return {"error": "Tracked keyword not found"}
        
        if tracked_keyword.status != "active":
            return {"error": "Keyword is not currently active"}
        
        tracked_keyword.status = "paused"
        tracked_keyword.updated_at = datetime.now(timezone.utc)
        tracked_keyword.next_check = None
        
        self.db.commit()
        
        return {"message": "Keyword tracking paused successfully"}
    
    async def resume_tracking_keyword(self, keyword_id: int, user_id: int) -> Dict[str, Any]:
        """Resume tracking for a paused keyword."""
        
        tracked_keyword = self.db.query(TrackedKeyword).filter(
            TrackedKeyword.id == keyword_id
        ).first()
        
        if not tracked_keyword:
            return {"error": "Tracked keyword not found"}
        
        if tracked_keyword.status != "paused":
            return {"error": "Keyword is not currently paused"}
        
        # Check credits before resuming
        min_credits_needed = tracked_keyword.cost_per_check * 7
        if not await self.credit_service.check_sufficient_credits(user_id, min_credits_needed):
            return {"error": "Insufficient credits to resume tracking", "credits_needed": min_credits_needed}
        
        tracked_keyword.status = "active"
        tracked_keyword.updated_at = datetime.now(timezone.utc)
        tracked_keyword.next_check = self._calculate_next_check(tracked_keyword.check_frequency)
        
        self.db.commit()
        
        return {"message": "Keyword tracking resumed successfully"}
    
    async def stop_tracking_keyword(self, keyword_id: int, user_id: int) -> Dict[str, Any]:
        """Stop tracking a keyword permanently."""
        
        tracked_keyword = self.db.query(TrackedKeyword).filter(
            TrackedKeyword.id == keyword_id
        ).first()
        
        if not tracked_keyword:
            return {"error": "Tracked keyword not found"}
        
        tracked_keyword.status = "stopped"
        tracked_keyword.updated_at = datetime.now(timezone.utc)
        tracked_keyword.next_check = None
        
        self.db.commit()
        
        return {"message": "Keyword tracking stopped successfully"}
    
    # Rank Checking and Data Collection
    
    async def _perform_rank_check(self, tracked_keyword: TrackedKeyword, user_id: int) -> Dict[str, Any]:
        """Perform a single rank check for a tracked keyword."""
        
        try:
            # Unify to gateway: apply RL/TTL/budgets around SERP provider
            user = self.db.get(User, user_id)
            payload, ttl_headers, source_uri, rkey = call_provider_internal(
                self.db,
                current_user=user,
                provider="serp",
                endpoint="serp",
                project_id=tracked_keyword.project_id,
                envelope_id=f"rank:{tracked_keyword.project_id}:{tracked_keyword.id}",
                params={
                    "q": tracked_keyword.keyword,
                    "engine": tracked_keyword.search_engine,
                    "location": tracked_keyword.location or "US",
                    "device": tracked_keyword.device,
                    "target_domain": self._extract_domain(tracked_keyword.target_url) if tracked_keyword.target_url else None,
                },
                purpose="rank_check",
                idempotency_key=f"rankcheck:{tracked_keyword.id}",
                force_refresh=True,
            )
            ranking_data = payload or {}
            
            # Get previous ranking for change calculation
            previous_ranking = self.db.query(RankingHistory).filter(
                RankingHistory.tracked_keyword_id == tracked_keyword.id
            ).order_by(desc(RankingHistory.check_date)).first()
            
            previous_position = previous_ranking.position if previous_ranking else None
            current_position = ranking_data.get("position")
            position_change = None
            
            if previous_position is not None and current_position is not None:
                position_change = previous_position - current_position  # Positive = improvement
            
            # Create ranking history record
            ranking_history = RankingHistory(
                tracked_keyword_id=tracked_keyword.id,
                check_date=datetime.now(timezone.utc),
                position=current_position,
                previous_position=previous_position,
                position_change=position_change,
                serp_features=ranking_data.get("serp_features", {}),
                competitor_positions=ranking_data.get("competitors", {}),
                search_volume=ranking_data.get("search_volume"),
                cpc=ranking_data.get("cpc"),
                competition=ranking_data.get("competition"),
                ranking_url=ranking_data.get("ranking_url"),
                title=ranking_data.get("title"),
                description=ranking_data.get("description"),
                click_through_rate=self._calculate_ctr(current_position),
                search_visibility=self._calculate_visibility(current_position, ranking_data.get("search_volume", 0)),
                data_source=ranking_data.get("source", "DataForSEO"),
                cost=tracked_keyword.cost_per_check,
                credits_used=1
            )
            
            self.db.add(ranking_history)
            
            # Update tracked keyword stats
            tracked_keyword.last_checked = datetime.now(timezone.utc)
            tracked_keyword.next_check = self._calculate_next_check(tracked_keyword.check_frequency)
            tracked_keyword.total_checks += 1
            tracked_keyword.total_cost += tracked_keyword.cost_per_check
            
            # Save data (budget commit handled by gateway)
            self.db.commit()
            
            return {
                "success": True,
                "position": current_position,
                "position_change": position_change,
                "serp_features": ranking_data.get("serp_features", {}),
                "cost": tracked_keyword.cost_per_check
            }
            
        except Exception as e:
            logger.error("Rank check failed", keyword=tracked_keyword.keyword, exc_info=e)
            return {"success": False, "error": str(e)}
    
    async def get_keywords_due_for_check(self) -> List[TrackedKeyword]:
        """Get all keywords that are due for their next rank check."""
        
        now = datetime.now(timezone.utc)
        
        keywords = self.db.query(TrackedKeyword).filter(
            and_(
                TrackedKeyword.status == "active",
                TrackedKeyword.next_check <= now
            )
        ).all()
        
        return keywords
    
    # Data Retrieval and Analysis
    
    async def get_tracked_keywords(
        self,
        project_id: int,
        status: Optional[str] = None,
        search_engine: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Get tracked keywords for a project with filtering."""
        
        query = self.db.query(TrackedKeyword).filter(
            TrackedKeyword.project_id == project_id
        )
        
        if status:
            query = query.filter(TrackedKeyword.status == status)
        
        if search_engine:
            query = query.filter(TrackedKeyword.search_engine == search_engine)
        
        total = query.count()
        keywords = query.order_by(desc(TrackedKeyword.created_at)).offset(offset).limit(limit).all()
        
        # Get latest rankings for each keyword
        keyword_data = []
        for keyword in keywords:
            latest_ranking = self.db.query(RankingHistory).filter(
                RankingHistory.tracked_keyword_id == keyword.id
            ).order_by(desc(RankingHistory.check_date)).first()
            
            keyword_data.append({
                "id": keyword.id,
                "keyword": keyword.keyword,
                "target_url": keyword.target_url,
                "status": keyword.status,
                "search_engine": keyword.search_engine,
                "location": keyword.location,
                "device": keyword.device,
                "check_frequency": keyword.check_frequency,
                "last_checked": keyword.last_checked.isoformat() if keyword.last_checked else None,
                "next_check": keyword.next_check.isoformat() if keyword.next_check else None,
                "total_checks": keyword.total_checks,
                "total_cost": keyword.total_cost,
                "current_position": latest_ranking.position if latest_ranking else None,
                "position_change": latest_ranking.position_change if latest_ranking else None,
                "search_volume": latest_ranking.search_volume if latest_ranking else None,
                "created_at": keyword.created_at.isoformat()
            })
        
        return {
            "keywords": keyword_data,
            "total": total,
            "limit": limit,
            "offset": offset
        }
    
    async def get_ranking_history(
        self,
        keyword_id: int,
        days: int = 30,
        include_competitors: bool = False
    ) -> Dict[str, Any]:
        """Get ranking history for a tracked keyword."""
        
        start_date = datetime.now(timezone.utc) - timedelta(days=days)
        
        rankings = self.db.query(RankingHistory).filter(
            and_(
                RankingHistory.tracked_keyword_id == keyword_id,
                RankingHistory.check_date >= start_date
            )
        ).order_by(asc(RankingHistory.check_date)).all()
        
        history_data = []
        for ranking in rankings:
            data = {
                "date": ranking.check_date.isoformat(),
                "position": ranking.position,
                "position_change": ranking.position_change,
                "search_volume": ranking.search_volume,
                "cpc": ranking.cpc,
                "competition": ranking.competition,
                "ranking_url": ranking.ranking_url,
                "title": ranking.title,
                "description": ranking.description,
                "click_through_rate": ranking.click_through_rate,
                "search_visibility": ranking.search_visibility,
                "serp_features": ranking.serp_features
            }
            
            if include_competitors:
                data["competitor_positions"] = ranking.competitor_positions
            
            history_data.append(data)
        
        # Calculate summary statistics
        positions = [r.position for r in rankings if r.position is not None]
        
        summary = {
            "total_checks": len(rankings),
            "average_position": sum(positions) / len(positions) if positions else None,
            "best_position": min(positions) if positions else None,
            "worst_position": max(positions) if positions else None,
            "current_position": rankings[-1].position if rankings else None,
            "position_trend": self._calculate_trend(positions) if len(positions) >= 2 else None
        }
        
        return {
            "history": history_data,
            "summary": summary,
            "keyword_id": keyword_id,
            "days": days
        }
    
    # Utility Methods
    
    def _calculate_next_check(self, frequency: str) -> datetime:
        """Calculate the next check time based on frequency."""
        now = datetime.now(timezone.utc)
        
        if frequency == "daily":
            return now + timedelta(days=1)
        elif frequency == "weekly":
            return now + timedelta(weeks=1)
        elif frequency == "monthly":
            return now + timedelta(days=30)
        else:
            return now + timedelta(days=1)  # Default to daily
    
    def _calculate_check_cost(self, search_engine: str, is_local: bool) -> float:
        """Calculate the cost per rank check based on parameters."""
        base_cost = 1.0
        
        if search_engine == "google":
            base_cost = 1.0
        elif search_engine == "bing":
            base_cost = 0.8
        elif search_engine == "yahoo":
            base_cost = 0.8
        
        if is_local:
            base_cost *= 1.5  # Local searches cost more
        
        return base_cost
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        if not url:
            return ""
        
        if "://" in url:
            url = url.split("://")[1]
        
        return url.split("/")[0].lower()
    
    def _calculate_ctr(self, position: Optional[int]) -> Optional[float]:
        """Calculate estimated click-through rate based on position."""
        if position is None:
            return None
        
        # CTR estimates based on industry averages
        ctr_map = {
            1: 0.284, 2: 0.147, 3: 0.103, 4: 0.073, 5: 0.053,
            6: 0.041, 7: 0.032, 8: 0.026, 9: 0.022, 10: 0.019
        }
        
        if position <= 10:
            return ctr_map.get(position, 0.01)
        elif position <= 20:
            return 0.01
        else:
            return 0.005
    
    def _calculate_visibility(self, position: Optional[int], search_volume: int) -> Optional[float]:
        """Calculate search visibility score."""
        if position is None or search_volume is None:
            return None
        
        ctr = self._calculate_ctr(position)
        if ctr is None:
            return None
        
        return (search_volume * ctr) / 100  # Visibility score
    
    def _calculate_trend(self, positions: List[int]) -> str:
        """Calculate position trend (improving, declining, stable)."""
        if len(positions) < 2:
            return "stable"
        
        recent_avg = sum(positions[-7:]) / len(positions[-7:])  # Last 7 checks
        older_avg = sum(positions[:-7]) / len(positions[:-7]) if len(positions) > 7 else sum(positions[:-3]) / len(positions[:-3])
        
        diff = older_avg - recent_avg  # Positive = improvement (lower position number)
        
        if diff > 2:
            return "improving"
        elif diff < -2:
            return "declining"
        else:
            return "stable"




