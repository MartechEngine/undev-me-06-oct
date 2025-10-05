"""
AI Cost Optimization Service for monitoring and optimizing AI usage costs.
Tracks Vertex AI API usage, implements cost controls, and provides optimization recommendations.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_

from app.db.session import get_db
from app.models.external_api_payload import ExternalApiPayload
from app.models.credit import CreditLedger
from app.services.notification_service import NotificationService
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class AICostOptimizationService:
    """Service for AI cost monitoring and optimization."""
    
    def __init__(self, db: Session = None):
        self.db = db or next(get_db())
        self.notification_service = NotificationService(db)
    
    def get_ai_usage_stats(
        self,
        user_id: int,
        project_id: Optional[int] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get AI usage statistics for cost analysis.
        
        Args:
            user_id: User ID
            project_id: Optional project filter
            days: Number of days to analyze
        
        Returns:
            Dictionary with usage stats and cost breakdown
        """
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Query AI-related API calls from external_api_payloads
            query = self.db.query(ExternalApiPayload).filter(
                and_(
                    ExternalApiPayload.created_at >= start_date,
                    ExternalApiPayload.provider.in_(['vertex_ai', 'openai', 'anthropic'])
                )
            )
            
            if project_id:
                # Filter by project if specified (assuming project context in metadata)
                query = query.filter(
                    ExternalApiPayload.params_hash.contains(f'"project_id":{project_id}')
                )
            
            ai_calls = query.all()
            
            # Analyze usage patterns
            usage_by_provider = {}
            usage_by_day = {}
            total_tokens = 0
            total_cost_estimate = 0.0
            
            for call in ai_calls:
                provider = call.provider
                call_date = call.created_at.date()
                
                # Initialize provider stats
                if provider not in usage_by_provider:
                    usage_by_provider[provider] = {
                        'calls': 0,
                        'tokens': 0,
                        'cost_estimate': 0.0
                    }
                
                # Initialize daily stats
                if call_date not in usage_by_day:
                    usage_by_day[call_date] = {
                        'calls': 0,
                        'tokens': 0,
                        'cost_estimate': 0.0
                    }
                
                # Extract token usage from response metadata
                tokens_used = self._extract_token_usage(call.response_payload)
                cost_estimate = self._estimate_cost(provider, tokens_used)
                
                # Update stats
                usage_by_provider[provider]['calls'] += 1
                usage_by_provider[provider]['tokens'] += tokens_used
                usage_by_provider[provider]['cost_estimate'] += cost_estimate
                
                usage_by_day[call_date]['calls'] += 1
                usage_by_day[call_date]['tokens'] += tokens_used
                usage_by_day[call_date]['cost_estimate'] += cost_estimate
                
                total_tokens += tokens_used
                total_cost_estimate += cost_estimate
            
            # Get credit usage for comparison
            credit_usage = self._get_credit_usage_stats(user_id, project_id, days)
            
            return {
                'period_days': days,
                'total_ai_calls': len(ai_calls),
                'total_tokens': total_tokens,
                'total_cost_estimate': total_cost_estimate,
                'usage_by_provider': usage_by_provider,
                'daily_usage': [
                    {
                        'date': date.isoformat(),
                        'calls': stats['calls'],
                        'tokens': stats['tokens'],
                        'cost_estimate': stats['cost_estimate']
                    }
                    for date, stats in sorted(usage_by_day.items())
                ],
                'credit_usage': credit_usage,
                'optimization_recommendations': self._generate_optimization_recommendations(
                    usage_by_provider, total_cost_estimate, days
                )
            }
            
        except Exception as e:
            logger.error(f"Failed to get AI usage stats: {str(e)}")
            raise
    
    def monitor_cost_thresholds(
        self,
        user_id: int,
        project_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Monitor AI cost thresholds and trigger alerts if needed.
        
        Args:
            user_id: User ID
            project_id: Optional project filter
        
        Returns:
            Dictionary with threshold status and alerts
        """
        try:
            # Get current month usage
            current_month_stats = self.get_ai_usage_stats(user_id, project_id, days=30)
            daily_average = current_month_stats['total_cost_estimate'] / 30
            
            # Define cost thresholds (can be made configurable)
            thresholds = {
                'daily_warning': 10.0,   # $10/day
                'daily_critical': 25.0,  # $25/day
                'monthly_warning': 200.0, # $200/month
                'monthly_critical': 500.0 # $500/month
            }
            
            alerts = []
            
            # Check daily average threshold
            if daily_average >= thresholds['daily_critical']:
                alerts.append({
                    'type': 'daily_critical',
                    'message': f"Daily AI cost average (${daily_average:.2f}) exceeds critical threshold",
                    'severity': 'critical'
                })
            elif daily_average >= thresholds['daily_warning']:
                alerts.append({
                    'type': 'daily_warning',
                    'message': f"Daily AI cost average (${daily_average:.2f}) exceeds warning threshold",
                    'severity': 'warning'
                })
            
            # Check monthly projection
            monthly_projection = daily_average * 30
            if monthly_projection >= thresholds['monthly_critical']:
                alerts.append({
                    'type': 'monthly_critical',
                    'message': f"Monthly AI cost projection (${monthly_projection:.2f}) exceeds critical threshold",
                    'severity': 'critical'
                })
            elif monthly_projection >= thresholds['monthly_warning']:
                alerts.append({
                    'type': 'monthly_warning',
                    'message': f"Monthly AI cost projection (${monthly_projection:.2f}) exceeds warning threshold",
                    'severity': 'warning'
                })
            
            # Note: Notification sending would be handled by a background task
            # to avoid blocking the synchronous method
            
            return {
                'thresholds': thresholds,
                'current_stats': {
                    'daily_average': daily_average,
                    'monthly_projection': monthly_projection,
                    'monthly_actual': current_month_stats['total_cost_estimate']
                },
                'alerts': alerts,
                'status': 'critical' if any(a['severity'] == 'critical' for a in alerts) else 
                         'warning' if any(a['severity'] == 'warning' for a in alerts) else 'normal'
            }
            
        except Exception as e:
            logger.error(f"Failed to monitor cost thresholds: {str(e)}")
            raise
    
    def get_cost_optimization_recommendations(
        self,
        user_id: int,
        project_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate AI cost optimization recommendations.
        
        Args:
            user_id: User ID
            project_id: Optional project filter
        
        Returns:
            List of optimization recommendations
        """
        try:
            stats = self.get_ai_usage_stats(user_id, project_id, days=30)
            return stats['optimization_recommendations']
            
        except Exception as e:
            logger.error(f"Failed to get optimization recommendations: {str(e)}")
            raise
    
    def _extract_token_usage(self, response_payload: Dict[str, Any]) -> int:
        """Extract token usage from API response payload."""
        try:
            # Handle different provider response formats
            if 'usage' in response_payload:
                # OpenAI format
                usage = response_payload['usage']
                return usage.get('total_tokens', 0)
            elif 'usageMetadata' in response_payload:
                # Vertex AI format
                usage = response_payload['usageMetadata']
                return (usage.get('promptTokenCount', 0) + 
                       usage.get('candidatesTokenCount', 0))
            else:
                # Fallback: estimate based on content length
                content_length = len(str(response_payload))
                return max(1, content_length // 4)  # Rough token estimate
                
        except Exception:
            return 1  # Fallback to minimal token count
    
    def _estimate_cost(self, provider: str, tokens: int) -> float:
        """Estimate cost based on provider and token usage."""
        # Cost per 1K tokens (approximate rates)
        cost_per_1k_tokens = {
            'vertex_ai': 0.0025,  # Gemini Pro
            'openai': 0.002,      # GPT-3.5 Turbo
            'anthropic': 0.008    # Claude
        }
        
        rate = cost_per_1k_tokens.get(provider, 0.002)
        return (tokens / 1000) * rate
    
    def _get_credit_usage_stats(
        self,
        user_id: int,
        project_id: Optional[int],
        days: int
    ) -> Dict[str, Any]:
        """Get credit usage statistics for comparison."""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            query = self.db.query(CreditLedger).filter(
                and_(
                    CreditLedger.user_id == user_id,
                    CreditLedger.created_at >= start_date,
                    CreditLedger.amount < 0  # Only debits
                )
            )
            
            credit_transactions = query.all()
            total_credits_used = sum(abs(t.amount) for t in credit_transactions)
            
            return {
                'total_credits_used': total_credits_used,
                'transactions': len(credit_transactions),
                'average_per_day': total_credits_used / days if days > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Failed to get credit usage stats: {str(e)}")
            return {'total_credits_used': 0, 'transactions': 0, 'average_per_day': 0}
    
    def _generate_optimization_recommendations(
        self,
        usage_by_provider: Dict[str, Dict],
        total_cost: float,
        days: int
    ) -> List[Dict[str, Any]]:
        """Generate cost optimization recommendations."""
        recommendations = []
        
        # High usage recommendation
        if total_cost > 100:  # $100+ in the period
            recommendations.append({
                'type': 'high_usage',
                'priority': 'high',
                'title': 'High AI Usage Detected',
                'description': f'AI costs of ${total_cost:.2f} over {days} days. Consider implementing caching or reducing API calls.',
                'actions': [
                    'Enable response caching for repeated queries',
                    'Batch similar requests together',
                    'Use smaller models for simple tasks'
                ]
            })
        
        # Provider optimization
        if len(usage_by_provider) > 1:
            # Find most expensive provider
            most_expensive = max(usage_by_provider.items(), key=lambda x: x[1]['cost_estimate'])
            recommendations.append({
                'type': 'provider_optimization',
                'priority': 'medium',
                'title': 'Provider Cost Optimization',
                'description': f'{most_expensive[0]} is your most expensive provider (${most_expensive[1]["cost_estimate"]:.2f})',
                'actions': [
                    'Consider using more cost-effective providers for simple tasks',
                    'Implement provider selection based on query complexity'
                ]
            })
        
        # Token efficiency
        total_tokens = sum(p['tokens'] for p in usage_by_provider.values())
        if total_tokens > 1000000:  # 1M+ tokens
            recommendations.append({
                'type': 'token_efficiency',
                'priority': 'medium',
                'title': 'Token Usage Optimization',
                'description': f'High token usage ({total_tokens:,} tokens). Optimize prompts for efficiency.',
                'actions': [
                    'Shorten prompts and remove unnecessary context',
                    'Use system messages instead of repeating instructions',
                    'Implement prompt templates for common queries'
                ]
            })
        
        return recommendations


# Convenience functions for common cost monitoring tasks
async def check_daily_cost_limits(user_id: int, project_id: Optional[int] = None):
    """Check daily AI cost limits and send alerts if needed."""
    service = AICostOptimizationService()
    return service.monitor_cost_thresholds(user_id, project_id)


async def generate_monthly_cost_report(user_id: int, project_id: Optional[int] = None):
    """Generate monthly AI cost report."""
    service = AICostOptimizationService()
    return service.get_ai_usage_stats(user_id, project_id, days=30)




