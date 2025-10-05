"""
Data Estimator
Provides ML-based and algorithmic estimation for missing API data.
"""
import re
import math
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from urllib.parse import urlparse

from app.core.logging import get_logger

logger = get_logger(__name__)


class DataEstimator:
    """Estimates missing data using various algorithmic and ML approaches."""
    
    def __init__(self):
        # Domain age estimation patterns
        self.domain_age_indicators = {
            "gov": 15,     # Government domains tend to be older
            "edu": 12,     # Educational domains
            "org": 8,      # Organizations
            "com": 5,      # Commercial (varies widely)
            "net": 6,      # Network-related
            "info": 3,     # Information sites
            "biz": 2       # Business sites
        }
        
        # Keyword difficulty base scores by competition indicators
        self.competition_indicators = {
            "high_authority_domains": 20,  # .gov, .edu, major brands
            "exact_match_domains": 15,     # Domain matches keyword
            "commercial_intent": 10,       # Buy, purchase, price keywords
            "long_tail": -15,              # 4+ words reduce difficulty
            "local_intent": -10,           # Location-based keywords
            "branded": -20                 # Brand-specific terms
        }
        
        logger.info("Data estimator initialized")
    
    async def estimate_data(self, data_type: str, request_params: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate data based on type and available parameters."""
        
        estimators = {
            "keyword_difficulty": self._estimate_keyword_difficulty,
            "domain_authority": self._estimate_domain_authority,
            "backlink_count": self._estimate_backlink_count,
            "serp_position": self._estimate_serp_position,
            "search_volume": self._estimate_search_volume,
            "page_speed": self._estimate_page_speed,
            "content_score": self._estimate_content_score
        }
        
        estimator = estimators.get(data_type)
        if not estimator:
            raise ValueError(f"No estimator available for data type: {data_type}")
        
        try:
            result = await estimator(request_params)
            logger.info(f"Estimated {data_type} with result: {result}")
            return result
        except Exception as e:
            logger.error(f"Estimation failed for {data_type}: {str(e)}")
            raise
    
    async def _estimate_keyword_difficulty(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate keyword difficulty based on keyword characteristics."""
        
        keyword = params.get("keyword", "").lower()
        domain = params.get("domain", "")
        content_analysis = params.get("content_analysis", {})
        
        # Base difficulty (neutral starting point)
        difficulty = 50
        
        # Keyword length factor
        word_count = len(keyword.split())
        if word_count >= 4:
            difficulty -= 15  # Long-tail keywords are easier
        elif word_count == 1:
            difficulty += 20  # Single words are harder
        
        # Commercial intent indicators
        commercial_terms = ["buy", "purchase", "price", "cost", "cheap", "best", "review", "vs"]
        if any(term in keyword for term in commercial_terms):
            difficulty += self.competition_indicators["commercial_intent"]
        
        # Local intent indicators
        local_terms = ["near me", "local", "in", "city", "location"]
        if any(term in keyword for term in local_terms):
            difficulty += self.competition_indicators["local_intent"]
        
        # Brand-specific terms
        if domain and any(part in keyword for part in domain.split(".")):
            difficulty += self.competition_indicators["branded"]
        
        # Content optimization analysis
        if content_analysis:
            title = content_analysis.get("title", "").lower()
            h1 = content_analysis.get("h1", "").lower()
            
            if keyword in title:
                difficulty -= 10
            if keyword in h1:
                difficulty -= 5
            
            keyword_density = content_analysis.get("keyword_density", 0)
            if keyword_density > 0.02:  # Over-optimization penalty
                difficulty += 10
        
        # Ensure difficulty is within bounds
        difficulty = max(0, min(100, difficulty))
        
        return {
            "keyword": keyword,
            "difficulty": difficulty,
            "factors": {
                "word_count": word_count,
                "commercial_intent": any(term in keyword for term in ["buy", "purchase", "price"]),
                "local_intent": any(term in keyword for term in ["near me", "local"]),
                "content_optimized": keyword in content_analysis.get("title", "").lower()
            },
            "confidence": 0.6,
            "estimation_method": "algorithmic_analysis"
        }
    
    async def _estimate_domain_authority(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate domain authority based on observable factors."""
        
        domain = params.get("domain", "")
        content_analysis = params.get("content_analysis", {})
        technical_seo = params.get("technical_seo", {})
        
        authority_score = 0
        factors = {}
        
        # Domain age estimation (if available)
        domain_age = await self._estimate_domain_age(domain)
        age_score = min(25, domain_age * 2)  # Max 25 points for age
        authority_score += age_score
        factors["domain_age_years"] = domain_age
        factors["age_score"] = age_score
        
        # TLD authority bonus
        tld = domain.split(".")[-1] if "." in domain else ""
        tld_bonus = self.domain_age_indicators.get(tld, 0)
        authority_score += tld_bonus
        factors["tld_bonus"] = tld_bonus
        
        # Content quality indicators
        if content_analysis:
            content_score = content_analysis.get("quality_score", 50)
            content_factor = (content_score - 50) * 0.3  # Scale to authority impact
            authority_score += content_factor
            factors["content_factor"] = content_factor
        
        # Technical SEO indicators
        if technical_seo:
            tech_score = technical_seo.get("overall_score", 50)
            tech_factor = (tech_score - 50) * 0.2  # Scale to authority impact
            authority_score += tech_factor
            factors["tech_factor"] = tech_factor
        
        # Social presence indicators (if available)
        social_signals = params.get("social_signals", {})
        if social_signals:
            social_score = sum(social_signals.values()) / len(social_signals)
            social_factor = min(10, social_score * 0.1)
            authority_score += social_factor
            factors["social_factor"] = social_factor
        
        # Ensure score is within bounds
        authority_score = max(0, min(100, authority_score))
        
        return {
            "domain": domain,
            "authority_score": round(authority_score, 1),
            "factors": factors,
            "confidence": 0.5,
            "estimation_method": "multi_factor_analysis"
        }
    
    async def _estimate_backlink_count(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate backlink count based on domain characteristics."""
        
        domain = params.get("domain", "")
        domain_authority = params.get("domain_authority", 30)
        content_analysis = params.get("content_analysis", {})
        
        # Base estimation from domain authority correlation
        # Rough correlation: DA 30 ≈ 100 backlinks, DA 60 ≈ 1000 backlinks
        base_backlinks = math.exp((domain_authority - 20) * 0.1) * 10
        
        # Content quality multiplier
        content_quality = content_analysis.get("quality_score", 50)
        quality_multiplier = 0.5 + (content_quality / 100)  # 0.5x to 1.5x
        
        # Domain age factor
        domain_age = await self._estimate_domain_age(domain)
        age_multiplier = 1 + (domain_age * 0.1)  # Older domains likely have more links
        
        estimated_backlinks = int(base_backlinks * quality_multiplier * age_multiplier)
        
        # Add some realistic variance
        variance_factor = 0.7 + (hash(domain) % 60) / 100  # 0.7x to 1.3x
        estimated_backlinks = int(estimated_backlinks * variance_factor)
        
        return {
            "domain": domain,
            "estimated_backlinks": estimated_backlinks,
            "referring_domains": max(1, estimated_backlinks // 10),  # Rough ratio
            "factors": {
                "domain_authority": domain_authority,
                "content_quality": content_quality,
                "domain_age": domain_age,
                "base_estimate": int(base_backlinks)
            },
            "confidence": 0.3,  # Low confidence for backlink estimates
            "estimation_method": "authority_correlation"
        }
    
    async def _estimate_serp_position(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate SERP position based on on-page optimization."""
        
        keyword = params.get("keyword", "")
        domain = params.get("domain", "")
        content_analysis = params.get("content_analysis", {})
        technical_seo = params.get("technical_seo", {})
        domain_authority = params.get("domain_authority", 30)
        
        # Start with a baseline position based on domain authority
        if domain_authority >= 70:
            base_position = 15  # Strong domains rank better
        elif domain_authority >= 50:
            base_position = 25
        elif domain_authority >= 30:
            base_position = 40
        else:
            base_position = 60
        
        position_adjustments = 0
        
        # On-page optimization factors
        if content_analysis:
            title = content_analysis.get("title", "").lower()
            h1 = content_analysis.get("h1", "").lower()
            
            if keyword.lower() in title:
                position_adjustments -= 15  # Better ranking
            if keyword.lower() in h1:
                position_adjustments -= 10
            
            keyword_density = content_analysis.get("keyword_density", 0)
            if 0.01 <= keyword_density <= 0.03:  # Optimal range
                position_adjustments -= 5
            elif keyword_density > 0.05:  # Over-optimization
                position_adjustments += 10
        
        # Technical SEO factors
        if technical_seo:
            tech_score = technical_seo.get("overall_score", 50)
            if tech_score >= 80:
                position_adjustments -= 10
            elif tech_score <= 30:
                position_adjustments += 15
        
        estimated_position = max(1, min(100, base_position + position_adjustments))
        
        return {
            "keyword": keyword,
            "domain": domain,
            "estimated_position": estimated_position,
            "factors": {
                "domain_authority": domain_authority,
                "base_position": base_position,
                "adjustments": position_adjustments,
                "title_optimized": keyword.lower() in content_analysis.get("title", "").lower(),
                "h1_optimized": keyword.lower() in content_analysis.get("h1", "").lower()
            },
            "confidence": 0.4,
            "estimation_method": "on_page_correlation"
        }
    
    async def _estimate_search_volume(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate search volume based on keyword characteristics."""
        
        keyword = params.get("keyword", "").lower()
        
        # Base volume estimation by keyword length and type
        word_count = len(keyword.split())
        
        if word_count == 1:
            base_volume = 10000  # Single words tend to have high volume
        elif word_count == 2:
            base_volume = 5000
        elif word_count == 3:
            base_volume = 2000
        else:
            base_volume = 500  # Long-tail keywords
        
        # Commercial intent multiplier
        commercial_terms = ["buy", "purchase", "price", "cost", "cheap", "best"]
        if any(term in keyword for term in commercial_terms):
            base_volume *= 1.5  # Commercial keywords searched more
        
        # Local intent adjustment
        local_terms = ["near me", "local", "in"]
        if any(term in keyword for term in local_terms):
            base_volume *= 0.7  # Local searches are more specific
        
        # Brand terms adjustment
        brand_indicators = ["review", "vs", "alternative", "competitor"]
        if any(term in keyword for term in brand_indicators):
            base_volume *= 0.8
        
        estimated_volume = int(base_volume)
        
        return {
            "keyword": keyword,
            "estimated_monthly_volume": estimated_volume,
            "factors": {
                "word_count": word_count,
                "commercial_intent": any(term in keyword for term in commercial_terms),
                "local_intent": any(term in keyword for term in local_terms),
                "base_volume": int(base_volume)
            },
            "confidence": 0.3,  # Low confidence for volume estimates
            "estimation_method": "keyword_pattern_analysis"
        }
    
    async def _estimate_page_speed(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate page speed based on technical factors."""
        
        domain = params.get("domain", "")
        technical_seo = params.get("technical_seo", {})
        
        # Base speed assumption (average web performance)
        base_speed = 3.5  # seconds
        
        # Adjust based on technical factors
        if technical_seo:
            # Image optimization
            if technical_seo.get("images_optimized", False):
                base_speed -= 0.5
            
            # Minification
            if technical_seo.get("css_minified", False):
                base_speed -= 0.2
            if technical_seo.get("js_minified", False):
                base_speed -= 0.3
            
            # Caching
            if technical_seo.get("caching_enabled", False):
                base_speed -= 0.4
            
            # CDN usage
            if technical_seo.get("cdn_detected", False):
                base_speed -= 0.6
        
        # Domain-based assumptions
        tld = domain.split(".")[-1] if "." in domain else ""
        if tld in ["gov", "edu"]:
            base_speed += 0.5  # Often slower due to legacy systems
        
        estimated_speed = max(0.5, min(10.0, base_speed))
        
        # Convert to performance score (Google-like scale)
        if estimated_speed <= 1.5:
            performance_score = 95
        elif estimated_speed <= 2.5:
            performance_score = 85
        elif estimated_speed <= 4.0:
            performance_score = 70
        else:
            performance_score = 50
        
        return {
            "domain": domain,
            "estimated_load_time": round(estimated_speed, 2),
            "performance_score": performance_score,
            "factors": technical_seo,
            "confidence": 0.6,
            "estimation_method": "technical_factor_analysis"
        }
    
    async def _estimate_content_score(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate content quality score based on available text analysis."""
        
        content_analysis = params.get("content_analysis", {})
        
        if not content_analysis:
            return {
                "content_score": 50,
                "confidence": 0.2,
                "estimation_method": "default_baseline"
            }
        
        score = 50  # Baseline
        factors = {}
        
        # Word count factor
        word_count = content_analysis.get("word_count", 0)
        if word_count >= 1500:
            score += 15
            factors["word_count_bonus"] = 15
        elif word_count >= 800:
            score += 10
            factors["word_count_bonus"] = 10
        elif word_count < 300:
            score -= 10
            factors["word_count_penalty"] = -10
        
        # Readability factor
        readability = content_analysis.get("readability_score", 50)
        readability_factor = (readability - 50) * 0.3
        score += readability_factor
        factors["readability_factor"] = readability_factor
        
        # Structure factor
        has_headings = content_analysis.get("has_headings", False)
        if has_headings:
            score += 10
            factors["structure_bonus"] = 10
        
        # Uniqueness factor
        uniqueness = content_analysis.get("uniqueness_percentage", 80)
        if uniqueness >= 90:
            score += 15
        elif uniqueness >= 70:
            score += 5
        elif uniqueness < 50:
            score -= 20
        
        factors["uniqueness_factor"] = uniqueness
        
        score = max(0, min(100, score))
        
        return {
            "content_score": round(score, 1),
            "factors": factors,
            "confidence": 0.7,
            "estimation_method": "content_analysis"
        }
    
    async def _estimate_domain_age(self, domain: str) -> int:
        """Estimate domain age based on patterns and TLD."""
        
        if not domain:
            return 3  # Default assumption
        
        # TLD-based age estimation
        tld = domain.split(".")[-1] if "." in domain else ""
        base_age = self.domain_age_indicators.get(tld, 5)
        
        # Domain name pattern analysis
        # Shorter domains tend to be older (registered earlier)
        domain_name = domain.split(".")[0] if "." in domain else domain
        if len(domain_name) <= 4:
            base_age += 3
        elif len(domain_name) >= 15:
            base_age -= 2
        
        # Hyphen usage (often indicates newer domains)
        if "-" in domain_name:
            base_age -= 2
        
        # Number usage
        if any(char.isdigit() for char in domain_name):
            base_age -= 1
        
        return max(1, base_age)




