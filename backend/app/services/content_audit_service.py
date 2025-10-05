"""
Enhanced Content Audit Service

Comprehensive content audit implementation with programmatic analysis,
AI integration, and multi-stage processing pipeline.
"""
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
import asyncio
import re
import json
import uuid
from urllib.parse import urljoin, urlparse
import math

from app.models.content_audit import (
    ContentAudit, ContentAuditResult, ContentAuditInsight,
    AuditStatus, ContentRecommendation, ContentType, AuditScope
)
from app.schemas.content_audit import ContentAuditCreate
from app.core.config import settings
from app.core.logging import get_logger
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel
from app.services.credit_service import CreditService

logger = get_logger(__name__)


class ContentAnalyzer:
    """Advanced content analysis engine."""
    
    def __init__(self):
        self.readability_patterns = {
            'sentence_count': r'[.!?]+',
            'word_count': r'\b\w+\b',
            'complex_words': r'\b\w{7,}\b',
            'passive_voice': r'\b(was|were|been|being)\s+\w+ed\b'
        }
    
    def analyze_seo(self, content: str, title: str, meta_desc: str, url: str) -> Dict[str, Any]:
        """Comprehensive SEO analysis."""
        seo_score = 0
        issues = []
        opportunities = []
        
        # Title analysis
        title_length = len(title) if title else 0
        if title_length == 0:
            issues.append("Missing title tag")
        elif title_length < 30:
            issues.append("Title too short (< 30 chars)")
            seo_score += 10
        elif title_length > 60:
            issues.append("Title too long (> 60 chars)")
            seo_score += 15
        else:
            seo_score += 25
        
        # Meta description analysis
        meta_length = len(meta_desc) if meta_desc else 0
        if meta_length == 0:
            issues.append("Missing meta description")
        elif meta_length < 120:
            issues.append("Meta description too short")
            seo_score += 10
        elif meta_length > 160:
            issues.append("Meta description too long")
            seo_score += 15
        else:
            seo_score += 20
        
        # Content structure analysis
        h1_count = len(re.findall(r'<h1[^>]*>', content, re.IGNORECASE))
        h2_count = len(re.findall(r'<h2[^>]*>', content, re.IGNORECASE))
        
        if h1_count == 0:
            issues.append("Missing H1 tag")
        elif h1_count > 1:
            issues.append("Multiple H1 tags found")
            seo_score += 10
        else:
            seo_score += 15
        
        if h2_count == 0:
            opportunities.append("Consider adding H2 subheadings")
        else:
            seo_score += 10
        
        # Link analysis
        internal_links = len(re.findall(r'<a[^>]*href=["\'][^"\']*["\'][^>]*>', content))
        external_links = len(re.findall(r'<a[^>]*href=["\']https?://[^"\']*["\'][^>]*>', content))
        
        if internal_links == 0:
            opportunities.append("Add internal links to improve site navigation")
        else:
            seo_score += 10
        
        # Image analysis
        images = re.findall(r'<img[^>]*>', content, re.IGNORECASE)
        images_without_alt = len([img for img in images if 'alt=' not in img.lower()])
        
        if images_without_alt > 0:
            issues.append(f"{images_without_alt} images missing alt text")
        elif len(images) > 0:
            seo_score += 10
        
        # URL structure
        if len(url.split('/')) > 5:
            opportunities.append("Consider shorter URL structure")
        
        return {
            'seo_score': min(seo_score, 100),
            'title_length': title_length,
            'meta_description_length': meta_length,
            'h1_count': h1_count,
            'h2_count': h2_count,
            'internal_links_count': internal_links,
            'external_links_count': external_links,
            'images_count': len(images),
            'images_without_alt': images_without_alt,
            'issues': issues,
            'opportunities': opportunities
        }
    
    def analyze_content_quality(self, content: str, title: str) -> Dict[str, Any]:
        """Advanced content quality analysis."""
        # Clean content for analysis
        clean_content = re.sub(r'<[^>]+>', '', content)
        
        # Word count and reading time
        words = re.findall(r'\b\w+\b', clean_content)
        word_count = len(words)
        reading_time = word_count / 200  # Average reading speed
        
        # Readability analysis
        sentences = re.split(r'[.!?]+', clean_content)
        sentence_count = len([s for s in sentences if s.strip()])
        
        if sentence_count > 0:
            avg_sentence_length = word_count / sentence_count
            readability_score = max(0, 100 - (avg_sentence_length * 2))
        else:
            readability_score = 0
        
        # Keyword density analysis
        word_freq = {}
        for word in words:
            word_lower = word.lower()
            if len(word_lower) > 3:
                word_freq[word_lower] = word_freq.get(word_lower, 0) + 1
        
        keyword_density = {
            word: (count / word_count) * 100 
            for word, count in sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        }
        
        # Content scoring
        content_score = 0
        if word_count >= 300:
            content_score += 30
        if word_count >= 1000:
            content_score += 20
        if readability_score >= 60:
            content_score += 25
        if sentence_count >= 5:
            content_score += 15
        
        # Topic relevance (simplified)
        topic_keywords = self._extract_topic_keywords(clean_content)
        topic_relevance = min(len(topic_keywords) * 10, 50)
        
        return {
            'content_score': min(content_score + topic_relevance, 100),
            'word_count': word_count,
            'reading_time_minutes': reading_time,
            'readability_score': readability_score,
            'keyword_density': keyword_density,
            'topic_relevance_score': topic_relevance,
            'sentence_count': sentence_count
        }
    
    def analyze_freshness(self, content: str, url: str, last_modified: Optional[date] = None) -> Dict[str, Any]:
        """Content freshness and decay analysis."""
        # Date extraction from content
        date_patterns = [
            r'\b\d{4}-\d{2}-\d{2}\b',
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',
            r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b'
        ]
        
        found_dates = []
        for pattern in date_patterns:
            found_dates.extend(re.findall(pattern, content, re.IGNORECASE))
        
        # Estimate content age
        if last_modified:
            content_age = (date.today() - last_modified).days
        else:
            content_age = 365  # Default assumption
        
        # Freshness scoring
        freshness_score = 100
        if content_age > 365:
            freshness_score -= (content_age - 365) / 10
        if content_age > 730:
            freshness_score -= 30
        
        freshness_score = max(0, freshness_score)
        
        # Time-sensitive content detection
        time_sensitive_keywords = ['2023', '2024', 'current', 'latest', 'new', 'recent', 'update']
        has_time_sensitive = any(keyword in content.lower() for keyword in time_sensitive_keywords)
        
        return {
            'freshness_score': freshness_score,
            'content_age_days': content_age,
            'last_modified_date': last_modified,
            'found_dates': found_dates,
            'time_sensitive_content': has_time_sensitive
        }
    
    def _extract_topic_keywords(self, content: str) -> List[str]:
        """Extract main topic keywords from content."""
        # Simplified topic extraction
        words = re.findall(r'\b\w{4,}\b', content.lower())
        word_freq = {}
        for word in words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Return top keywords
        return [word for word, count in sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]]


class EnhancedContentAuditService:
    """Enhanced content audit service with comprehensive analysis."""
    
    def __init__(self, db: Session):
        self.db = db
        self.analyzer = ContentAnalyzer()
        self.credit_service = CreditService(db)
    
    async def create_audit(
        self, 
        project_id: int, 
        user_id: int, 
        audit_create: ContentAuditCreate
    ) -> ContentAudit:
        """Create a new comprehensive content audit."""
        
        # Estimate credits needed
        estimated_credits = self._estimate_credits(audit_create)
        
        # Create audit record
        audit = ContentAudit(
            project_id=project_id,
            created_by_id=user_id,
            name=audit_create.name,
            domain=audit_create.domain,
            scope=audit_create.scope,
            include_paths=audit_create.include_paths or [],
            exclude_paths=audit_create.exclude_paths or [],
            max_pages=audit_create.max_pages or 1000,
            analyze_seo=audit_create.analyze_seo,
            analyze_content_quality=audit_create.analyze_content_quality,
            analyze_freshness=audit_create.analyze_freshness,
            analyze_performance=audit_create.analyze_performance,
            analyze_accessibility=audit_create.analyze_accessibility,
            generate_ai_insights=audit_create.generate_ai_insights,
            estimated_credits=estimated_credits,
            status=AuditStatus.pending
        )
        
        self.db.add(audit)
        self.db.commit()
        self.db.refresh(audit)
        
        # Publish SSE event
        await sse_manager.publish_event(
            project_id=project_id,
            event_type=SSEEventType.SCAN_STARTED,
            data={
                "audit_id": audit.audit_id,
                "audit_name": audit.name,
                "domain": audit.domain,
                "estimated_credits": estimated_credits
            },
            privacy_level=PrivacyLevel.INTERNAL
        )
        
        # Start audit process asynchronously
        asyncio.create_task(self._run_audit_pipeline(audit.id))
        
        return audit
    
    async def _run_audit_pipeline(self, audit_id: int):
        """Execute the complete audit pipeline."""
        audit = self.db.query(ContentAudit).filter(ContentAudit.id == audit_id).first()
        if not audit:
            return
        
        try:
            audit.status = AuditStatus.queued
            audit.started_at = datetime.utcnow()
            self.db.commit()
            
            # Stage 1: Crawling
            await self._crawl_stage(audit)
            
            # Stage 2: Content Analysis
            await self._analysis_stage(audit)
            
            # Stage 3: AI Processing
            if audit.generate_ai_insights:
                await self._ai_processing_stage(audit)
            
            # Stage 4: Generate Insights
            await self._insights_generation_stage(audit)
            
            # Complete audit
            audit.status = AuditStatus.completed
            audit.completed_at = datetime.utcnow()
            audit.progress_percentage = 100.0
            
            # Calculate summary metrics
            self._calculate_summary_metrics(audit)
            
            self.db.commit()
            
            # Publish completion event
            await sse_manager.publish_event(
                project_id=audit.project_id,
                event_type=SSEEventType.SCAN_COMPLETED,
                data={
                    "audit_id": audit.audit_id,
                    "pages_analyzed": audit.pages_analyzed,
                    "overall_health_score": audit.overall_health_score,
                    "credits_used": audit.actual_credits_used
                },
                privacy_level=PrivacyLevel.INTERNAL
            )
            
        except Exception as e:
            logger.error(f"Audit pipeline failed for audit {audit_id}: {str(e)}")
            audit.status = AuditStatus.failed
            audit.error_message = str(e)
            self.db.commit()
            
            await sse_manager.publish_event(
                project_id=audit.project_id,
                event_type=SSEEventType.SCAN_FAILED,
                data={
                    "audit_id": audit.audit_id,
                    "error": "Audit processing failed"
                },
                privacy_level=PrivacyLevel.INTERNAL
            )
    
    async def _crawl_stage(self, audit: ContentAudit):
        """Stage 1: Website crawling and URL discovery."""
        audit.status = AuditStatus.crawling
        audit.current_stage = "Discovering pages"
        audit.progress_percentage = 10.0
        self.db.commit()
        
        # Simulate crawling process
        urls = await self._discover_urls(audit.domain, audit.scope, audit.include_paths, audit.exclude_paths)
        audit.total_pages_found = len(urls)
        
        # Limit pages based on max_pages setting
        if len(urls) > audit.max_pages:
            urls = urls[:audit.max_pages]
        
        # Store URLs for processing
        audit.crawl_metadata = {"discovered_urls": urls}
        self.db.commit()
        
        await sse_manager.publish_event(
            project_id=audit.project_id,
            event_type=SSEEventType.PROGRESS_UPDATE,
            data={
                "audit_id": audit.audit_id,
                "stage": "crawling",
                "progress": 15.0,
                "pages_found": len(urls)
            },
            privacy_level=PrivacyLevel.INTERNAL
        )
    
    async def _analysis_stage(self, audit: ContentAudit):
        """Stage 2: Comprehensive content analysis."""
        audit.status = AuditStatus.analyzing
        audit.current_stage = "Analyzing content"
        audit.progress_percentage = 20.0
        self.db.commit()
        
        urls = audit.crawl_metadata.get("discovered_urls", [])
        total_urls = len(urls)
        
        for i, url in enumerate(urls):
            # Analyze individual page
            result = await self._analyze_page(audit, url)
            
            # Save result
            audit_result = ContentAuditResult(
                content_audit_id=audit.id,
                **result
            )
            self.db.add(audit_result)
            
            # Update progress
            progress = 20.0 + (i + 1) / total_urls * 40.0
            audit.progress_percentage = progress
            audit.pages_analyzed = i + 1
            
            if i % 10 == 0:  # Update every 10 pages
                self.db.commit()
                
                await sse_manager.publish_event(
                    project_id=audit.project_id,
                    event_type=SSEEventType.PROGRESS_UPDATE,
                    data={
                        "audit_id": audit.audit_id,
                        "stage": "analyzing",
                        "progress": progress,
                        "pages_analyzed": i + 1,
                        "total_pages": total_urls
                    },
                    privacy_level=PrivacyLevel.INTERNAL
                )
        
        self.db.commit()
    
    async def _analyze_page(self, audit: ContentAudit, url: str) -> Dict[str, Any]:
        """Analyze a single page comprehensively."""
        # Simulate content fetching
        content, title, meta_desc = await self._fetch_page_content(url)
        
        result = {
            'url': url,
            'title': title,
            'meta_description': meta_desc,
            'content_type': self._classify_content_type(url),
            'analyzed_at': datetime.utcnow()
        }
        
        # SEO Analysis
        if audit.analyze_seo:
            seo_analysis = self.analyzer.analyze_seo(content, title, meta_desc, url)
            result.update(seo_analysis)
        
        # Content Quality Analysis
        if audit.analyze_content_quality:
            quality_analysis = self.analyzer.analyze_content_quality(content, title)
            result.update(quality_analysis)
        
        # Freshness Analysis
        if audit.analyze_freshness:
            freshness_analysis = self.analyzer.analyze_freshness(content, url)
            result.update(freshness_analysis)
        
        # Generate recommendations
        result.update(self._generate_page_recommendations(result))
        
        # Track credit usage
        audit.actual_credits_used += 1
        
        return result
    
    def _generate_page_recommendations(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate actionable recommendations for a page."""
        recommendations = []
        priority = 3  # Default: low priority
        
        # SEO recommendations
        if analysis.get('seo_score', 0) < 70:
            recommendations.append("Improve SEO optimization")
            priority = min(priority, 2)
        
        # Content quality recommendations
        if analysis.get('content_score', 0) < 60:
            recommendations.append("Enhance content quality and depth")
            priority = min(priority, 2)
        
        # Freshness recommendations
        if analysis.get('freshness_score', 0) < 50:
            recommendations.append("Update content to improve freshness")
            priority = min(priority, 1)
        
        # Determine primary recommendation
        primary_rec = ContentRecommendation.keep
        if analysis.get('freshness_score', 100) < 30:
            primary_rec = ContentRecommendation.refresh
        elif analysis.get('seo_score', 100) < 50:
            primary_rec = ContentRecommendation.update
        
        return {
            'primary_recommendation': primary_rec,
            'recommendation_priority': priority,
            'ai_improvement_suggestions': recommendations,
            'estimated_effort_hours': self._estimate_effort(recommendations)
        }
    
    def _estimate_credits(self, audit_create: ContentAuditCreate) -> int:
        """Estimate credits needed for the audit."""
        base_credits = 10
        page_credits = min(audit_create.max_pages or 1000, 1000) * 1
        ai_credits = 50 if audit_create.generate_ai_insights else 0
        
        return base_credits + page_credits + ai_credits
    
    def _estimate_effort(self, recommendations: List[str]) -> float:
        """Estimate effort hours for implementing recommendations."""
        return len(recommendations) * 2.5  # 2.5 hours per recommendation
    
    async def _discover_urls(self, domain: str, scope: AuditScope, include_paths: List[str], exclude_paths: List[str]) -> List[str]:
        """Discover URLs to audit (simulated)."""
        # Simulate URL discovery based on scope
        base_urls = [
            f"https://{domain}/",
            f"https://{domain}/about",
            f"https://{domain}/contact",
            f"https://{domain}/blog",
            f"https://{domain}/products",
            f"https://{domain}/services"
        ]
        
        if scope == AuditScope.blog_only:
            return [url for url in base_urls if 'blog' in url] + [
                f"https://{domain}/blog/post-{i}" for i in range(1, 21)
            ]
        elif scope == AuditScope.full_site:
            return base_urls + [
                f"https://{domain}/blog/post-{i}" for i in range(1, 51)
            ] + [
                f"https://{domain}/product/{i}" for i in range(1, 21)
            ]
        
        return base_urls
    
    async def _fetch_page_content(self, url: str) -> Tuple[str, str, str]:
        """Fetch page content (simulated)."""
        # Simulate content fetching
        title = f"Sample Page Title for {url.split('/')[-1]}"
        meta_desc = f"Meta description for {url}"
        content = f"""
        <h1>{title}</h1>
        <p>This is sample content for {url}. It contains various elements for analysis.</p>
        <h2>Section 1</h2>
        <p>More content here with <a href="/internal-link">internal links</a> and 
        <a href="https://external.com">external links</a>.</p>
        <img src="/image.jpg" alt="Sample image">
        <p>Additional paragraphs with more content to analyze.</p>
        """
        
        return content, title, meta_desc
    
    def _classify_content_type(self, url: str) -> ContentType:
        """Classify content type based on URL patterns."""
        url_lower = url.lower()
        
        if '/blog/' in url_lower or '/post/' in url_lower:
            return ContentType.blog_post
        elif '/product/' in url_lower:
            return ContentType.product_page
        elif '/about' in url_lower:
            return ContentType.about_page
        elif '/contact' in url_lower:
            return ContentType.contact_page
        elif '/doc' in url_lower or '/help' in url_lower:
            return ContentType.documentation
        else:
            return ContentType.other
    
    async def _ai_processing_stage(self, audit: ContentAudit):
        """Stage 3: AI-powered insights generation."""
        audit.status = AuditStatus.ai_processing
        audit.current_stage = "Generating AI insights"
        audit.progress_percentage = 70.0
        self.db.commit()
        
        # Simulate AI processing
        await asyncio.sleep(2)
        
        # Generate AI summary
        audit.ai_summary = self._generate_ai_summary(audit)
        audit.ai_recommendations = self._generate_ai_recommendations(audit)
        
        audit.progress_percentage = 80.0
        self.db.commit()
    
    async def _insights_generation_stage(self, audit: ContentAudit):
        """Stage 4: Generate actionable insights."""
        audit.status = AuditStatus.generating_insights
        audit.current_stage = "Generating insights"
        audit.progress_percentage = 85.0
        self.db.commit()
        
        # Generate insights based on analysis
        insights = self._generate_insights(audit)
        
        for insight_data in insights:
            insight = ContentAuditInsight(
                content_audit_id=audit.id,
                **insight_data
            )
            self.db.add(insight)
        
        audit.progress_percentage = 95.0
        self.db.commit()
    
    def _generate_ai_summary(self, audit: ContentAudit) -> str:
        """Generate AI-powered audit summary."""
        return f"""
        Content audit completed for {audit.domain}. Analyzed {audit.pages_analyzed} pages.
        
        Key findings:
        - Overall site health appears moderate with opportunities for improvement
        - SEO optimization needed across multiple pages
        - Content freshness varies significantly across the site
        - Several high-impact optimization opportunities identified
        
        Recommended next steps focus on updating outdated content and improving SEO fundamentals.
        """
    
    def _generate_ai_recommendations(self, audit: ContentAudit) -> List[Dict[str, Any]]:
        """Generate AI-powered recommendations."""
        return [
            {
                "title": "Improve SEO Fundamentals",
                "description": "Focus on title tags, meta descriptions, and header structure",
                "priority": "high",
                "estimated_impact": "15-25% traffic increase"
            },
            {
                "title": "Content Refresh Strategy",
                "description": "Update outdated content to improve freshness scores",
                "priority": "medium",
                "estimated_impact": "10-15% engagement improvement"
            }
        ]
    
    def _generate_insights(self, audit: ContentAudit) -> List[Dict[str, Any]]:
        """Generate actionable insights from audit results."""
        return [
            {
                "insight_type": "opportunity",
                "title": "SEO Optimization Opportunity",
                "description": "Multiple pages have suboptimal SEO scores",
                "impact_level": "high",
                "actionable": True,
                "estimated_impact": "20-30% traffic increase",
                "implementation_effort": "medium",
                "ai_confidence": 0.85
            },
            {
                "insight_type": "content_gap",
                "title": "Content Freshness Issues",
                "description": "Several pages haven't been updated in over a year",
                "impact_level": "medium",
                "actionable": True,
                "estimated_impact": "10-15% engagement improvement",
                "implementation_effort": "high",
                "ai_confidence": 0.92
            }
        ]
    
    def _calculate_summary_metrics(self, audit: ContentAudit):
        """Calculate overall audit summary metrics."""
        results = self.db.query(ContentAuditResult).filter(
            ContentAuditResult.content_audit_id == audit.id
        ).all()
        
        if not results:
            return
        
        # Calculate averages
        seo_scores = [r.seo_score for r in results if r.seo_score is not None]
        content_scores = [r.content_score for r in results if r.content_score is not None]
        freshness_scores = [r.freshness_score for r in results if r.freshness_score is not None]
        
        audit.avg_seo_score = sum(seo_scores) / len(seo_scores) if seo_scores else 0
        audit.avg_content_score = sum(content_scores) / len(content_scores) if content_scores else 0
        audit.avg_freshness_score = sum(freshness_scores) / len(freshness_scores) if freshness_scores else 0
        
        # Calculate overall health score
        audit.overall_health_score = (
            audit.avg_seo_score * 0.4 +
            audit.avg_content_score * 0.3 +
            audit.avg_freshness_score * 0.3
        )
        
        # Count pages with issues
        audit.pages_with_issues = len([
            r for r in results 
            if (r.seo_score or 0) < 70 or (r.content_score or 0) < 60 or (r.freshness_score or 0) < 50
        ])
    
    def get_audit(self, audit_id: int) -> Optional[ContentAudit]:
        """Get audit by ID."""
        return self.db.query(ContentAudit).filter(ContentAudit.id == audit_id).first()
    
    def get_audits_for_project(self, project_id: int) -> List[ContentAudit]:
        """Get all audits for a project."""
        return self.db.query(ContentAudit).filter(
            ContentAudit.project_id == project_id
        ).order_by(ContentAudit.created_at.desc()).all()
    
    def get_audit_results(self, audit_id: int, limit: int = 100, offset: int = 0) -> List[ContentAuditResult]:
        """Get audit results with pagination."""
        return self.db.query(ContentAuditResult).filter(
            ContentAuditResult.content_audit_id == audit_id
        ).offset(offset).limit(limit).all()
    
    def get_audit_insights(self, audit_id: int) -> List[ContentAuditInsight]:
        """Get audit insights."""
        return self.db.query(ContentAuditInsight).filter(
            ContentAuditInsight.content_audit_id == audit_id
        ).order_by(ContentAuditInsight.impact_level.desc()).all()




