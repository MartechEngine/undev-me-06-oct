"""
Enhanced Content Repurpose Service

Comprehensive content repurposing with multi-format output generation,
AI-powered optimization, and template-based content creation.
"""
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import asyncio
import re
import json
import uuid
from urllib.parse import urlparse
import math

from app.models.repurpose import (
    ContentRepurposingJob, ContentRepurposeOutput, RepurposeTemplate,
    RepurposingStatus, ContentFormat, ContentTone, ContentLength
)
from app.schemas.repurpose import ContentRepurposingJobCreate
from app.core.config import settings
from app.core.logging import get_logger
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel
from app.services.credit_service import CreditService

logger = get_logger(__name__)


class ContentAnalyzer:
    """Analyzes source content for repurposing optimization."""
    
    def analyze_content(self, content: str, title: str = None) -> Dict[str, Any]:
        """Comprehensive content analysis."""
        # Basic metrics
        word_count = len(content.split())
        char_count = len(content)
        reading_time = word_count / 200  # Average reading speed
        
        # Extract key points
        key_points = self._extract_key_points(content)
        
        # Identify content type and structure
        content_structure = self._analyze_structure(content)
        
        # Extract entities and topics
        entities = self._extract_entities(content)
        topics = self._extract_topics(content)
        
        # Sentiment and tone analysis
        sentiment = self._analyze_sentiment(content)
        
        return {
            "word_count": word_count,
            "character_count": char_count,
            "reading_time_minutes": reading_time,
            "key_points": key_points,
            "content_structure": content_structure,
            "entities": entities,
            "topics": topics,
            "sentiment": sentiment,
            "complexity_score": self._calculate_complexity(content)
        }
    
    def _extract_key_points(self, content: str) -> List[str]:
        """Extract main points from content."""
        # Simplified key point extraction
        sentences = re.split(r'[.!?]+', content)
        key_sentences = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 20 and any(word in sentence.lower() for word in 
                ['important', 'key', 'main', 'significant', 'crucial', 'essential']):
                key_sentences.append(sentence)
        
        return key_sentences[:5]  # Top 5 key points
    
    def _analyze_structure(self, content: str) -> Dict[str, Any]:
        """Analyze content structure."""
        paragraphs = content.split('\n\n')
        headings = re.findall(r'^#+\s+(.+)$', content, re.MULTILINE)
        lists = re.findall(r'^\s*[-*+]\s+(.+)$', content, re.MULTILINE)
        
        return {
            "paragraph_count": len(paragraphs),
            "heading_count": len(headings),
            "list_items": len(lists),
            "has_introduction": len(paragraphs) > 0 and len(paragraphs[0]) > 100,
            "has_conclusion": len(paragraphs) > 1 and any(
                word in paragraphs[-1].lower() for word in ['conclusion', 'summary', 'finally']
            )
        }
    
    def _extract_entities(self, content: str) -> List[str]:
        """Extract named entities (simplified)."""
        # Basic entity extraction - in production, use NLP libraries
        entities = []
        words = content.split()
        
        for word in words:
            if word[0].isupper() and len(word) > 2:
                entities.append(word)
        
        return list(set(entities))[:10]  # Top 10 unique entities
    
    def _extract_topics(self, content: str) -> List[str]:
        """Extract main topics."""
        # Simplified topic extraction
        common_words = ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by']
        words = [word.lower().strip('.,!?;:') for word in content.split()]
        word_freq = {}
        
        for word in words:
            if len(word) > 3 and word not in common_words:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        return [word for word, count in sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]]
    
    def _analyze_sentiment(self, content: str) -> Dict[str, Any]:
        """Basic sentiment analysis."""
        positive_words = ['good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic', 'positive']
        negative_words = ['bad', 'terrible', 'awful', 'horrible', 'negative', 'poor', 'worst']
        
        content_lower = content.lower()
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)
        
        if positive_count > negative_count:
            sentiment = "positive"
        elif negative_count > positive_count:
            sentiment = "negative"
        else:
            sentiment = "neutral"
        
        return {
            "sentiment": sentiment,
            "positive_score": positive_count,
            "negative_score": negative_count,
            "confidence": abs(positive_count - negative_count) / max(positive_count + negative_count, 1)
        }
    
    def _calculate_complexity(self, content: str) -> float:
        """Calculate content complexity score."""
        words = content.split()
        sentences = re.split(r'[.!?]+', content)
        
        if not sentences:
            return 0.0
        
        avg_sentence_length = len(words) / len(sentences)
        complex_words = len([word for word in words if len(word) > 6])
        complexity = (avg_sentence_length + complex_words / len(words) * 100) / 2
        
        return min(complexity, 100.0)


class FormatGenerator:
    """Generates content in various formats."""
    
    def __init__(self, analyzer: ContentAnalyzer):
        self.analyzer = analyzer
        self.format_configs = self._load_format_configs()
    
    def generate_content(
        self, 
        source_content: str, 
        target_format: ContentFormat,
        tone: ContentTone = ContentTone.professional,
        length: ContentLength = ContentLength.medium,
        custom_instructions: str = None
    ) -> Dict[str, Any]:
        """Generate content in target format."""
        
        # Analyze source content
        analysis = self.analyzer.analyze_content(source_content)
        
        # Get format configuration
        format_config = self.format_configs.get(target_format, {})
        
        # Generate based on format
        if target_format == ContentFormat.twitter_thread:
            return self._generate_twitter_thread(source_content, analysis, tone, length)
        elif target_format == ContentFormat.linkedin_post:
            return self._generate_linkedin_post(source_content, analysis, tone, length)
        elif target_format == ContentFormat.blog_post:
            return self._generate_blog_post(source_content, analysis, tone, length)
        elif target_format == ContentFormat.email_campaign:
            return self._generate_email_campaign(source_content, analysis, tone, length)
        elif target_format == ContentFormat.video_script:
            return self._generate_video_script(source_content, analysis, tone, length)
        else:
            return self._generate_generic_format(source_content, analysis, target_format, tone, length)
    
    def _generate_twitter_thread(self, content: str, analysis: Dict, tone: ContentTone, length: ContentLength) -> Dict[str, Any]:
        """Generate Twitter thread."""
        key_points = analysis.get("key_points", [])
        
        # Create thread structure
        thread_tweets = []
        
        # Opening tweet
        opening = f"🧵 Thread: {analysis.get('topics', ['Key insights'])[0] if analysis.get('topics') else 'Key insights'}"
        thread_tweets.append({"tweet_number": 1, "content": opening, "type": "opening"})
        
        # Main content tweets
        for i, point in enumerate(key_points[:5], 2):
            tweet_content = f"{i-1}/{len(key_points)} {point[:240]}"
            thread_tweets.append({"tweet_number": i, "content": tweet_content, "type": "content"})
        
        # Closing tweet
        closing = "That's a wrap! What are your thoughts? 💭"
        thread_tweets.append({"tweet_number": len(thread_tweets) + 1, "content": closing, "type": "closing"})
        
        return {
            "content": thread_tweets,
            "total_tweets": len(thread_tweets),
            "estimated_engagement": self._estimate_engagement("twitter", len(thread_tweets)),
            "hashtags": self._generate_hashtags(analysis.get("topics", []), "twitter"),
            "format_specific_data": {
                "thread_length": len(thread_tweets),
                "character_counts": [len(tweet["content"]) for tweet in thread_tweets]
            }
        }
    
    def _generate_linkedin_post(self, content: str, analysis: Dict, tone: ContentTone, length: ContentLength) -> Dict[str, Any]:
        """Generate LinkedIn post."""
        key_points = analysis.get("key_points", [])
        
        # Create LinkedIn post structure
        hook = f"💡 {key_points[0] if key_points else 'Interesting insight'}"
        
        body_parts = []
        if len(key_points) > 1:
            body_parts.extend(key_points[1:4])
        
        body = "\n\n".join([f"• {point}" for point in body_parts])
        
        cta = "\nWhat's your experience with this? Share in the comments! 👇"
        
        full_content = f"{hook}\n\n{body}{cta}"
        
        return {
            "content": full_content,
            "hook": hook,
            "body": body,
            "call_to_action": cta,
            "estimated_engagement": self._estimate_engagement("linkedin", len(full_content)),
            "hashtags": self._generate_hashtags(analysis.get("topics", []), "linkedin"),
            "format_specific_data": {
                "character_count": len(full_content),
                "estimated_read_time": len(full_content.split()) / 200
            }
        }
    
    def _generate_blog_post(self, content: str, analysis: Dict, tone: ContentTone, length: ContentLength) -> Dict[str, Any]:
        """Generate blog post."""
        topics = analysis.get("topics", [])
        key_points = analysis.get("key_points", [])
        
        # Create blog structure
        title = f"Understanding {topics[0].title() if topics else 'Key Concepts'}"
        
        introduction = f"In this post, we'll explore {', '.join(topics[:3]) if topics else 'important concepts'}."
        
        sections = []
        for i, point in enumerate(key_points[:3], 1):
            sections.append({
                "heading": f"Key Point {i}",
                "content": f"{point}\n\n[Expanded content would go here based on the key point.]"
            })
        
        conclusion = "These insights provide a foundation for understanding the topic better."
        
        return {
            "title": title,
            "introduction": introduction,
            "sections": sections,
            "conclusion": conclusion,
            "estimated_word_count": 800 if length == ContentLength.medium else 1500,
            "seo_keywords": topics[:5],
            "format_specific_data": {
                "section_count": len(sections),
                "estimated_read_time": 4 if length == ContentLength.medium else 7
            }
        }
    
    def _generate_email_campaign(self, content: str, analysis: Dict, tone: ContentTone, length: ContentLength) -> Dict[str, Any]:
        """Generate email campaign."""
        topics = analysis.get("topics", [])
        key_points = analysis.get("key_points", [])
        
        subject_line = f"📧 {topics[0].title() if topics else 'Important Update'}"
        
        preview_text = key_points[0][:100] if key_points else "Don't miss this important information"
        
        body = f"""
Hi there!

{key_points[0] if key_points else 'We have some important information to share.'}

{key_points[1] if len(key_points) > 1 else 'Here are the key details you need to know.'}

Best regards,
The Team
        """.strip()
        
        return {
            "subject_line": subject_line,
            "preview_text": preview_text,
            "body": body,
            "estimated_open_rate": 0.25,
            "estimated_click_rate": 0.05,
            "format_specific_data": {
                "character_count": len(body),
                "subject_length": len(subject_line)
            }
        }
    
    def _generate_video_script(self, content: str, analysis: Dict, tone: ContentTone, length: ContentLength) -> Dict[str, Any]:
        """Generate video script."""
        key_points = analysis.get("key_points", [])
        
        script_sections = [
            {"section": "hook", "content": "Hey everyone! Today we're talking about something really important.", "duration": 5},
            {"section": "introduction", "content": f"We'll cover {len(key_points)} key points that you need to know.", "duration": 10}
        ]
        
        for i, point in enumerate(key_points[:3], 1):
            script_sections.append({
                "section": f"point_{i}",
                "content": f"Point {i}: {point}",
                "duration": 15
            })
        
        script_sections.append({
            "section": "conclusion",
            "content": "That's all for today! Don't forget to like and subscribe!",
            "duration": 5
        })
        
        total_duration = sum(section["duration"] for section in script_sections)
        
        return {
            "script_sections": script_sections,
            "total_duration_seconds": total_duration,
            "estimated_word_count": sum(len(section["content"].split()) for section in script_sections),
            "format_specific_data": {
                "section_count": len(script_sections),
                "pacing": "normal"
            }
        }
    
    def _generate_generic_format(self, content: str, analysis: Dict, target_format: ContentFormat, tone: ContentTone, length: ContentLength) -> Dict[str, Any]:
        """Generate content for other formats."""
        key_points = analysis.get("key_points", [])
        
        if target_format == ContentFormat.summary:
            summary = ". ".join(key_points[:3])
            return {"content": summary, "word_count": len(summary.split())}
        
        elif target_format == ContentFormat.bullet_points:
            bullets = [f"• {point}" for point in key_points]
            return {"content": "\n".join(bullets), "bullet_count": len(bullets)}
        
        else:
            # Generic format
            return {
                "content": f"Repurposed content for {target_format.value}:\n\n" + "\n".join(key_points),
                "format": target_format.value
            }
    
    def _estimate_engagement(self, platform: str, content_length: int) -> float:
        """Estimate engagement based on platform and content."""
        base_rates = {
            "twitter": 0.045,
            "linkedin": 0.054,
            "facebook": 0.063,
            "instagram": 0.083
        }
        
        base_rate = base_rates.get(platform, 0.05)
        
        # Adjust based on content length
        if platform == "twitter" and content_length > 5:  # Thread
            base_rate *= 1.3
        elif content_length > 1000:  # Long form
            base_rate *= 0.8
        
        return round(base_rate, 3)
    
    def _generate_hashtags(self, topics: List[str], platform: str) -> List[str]:
        """Generate relevant hashtags."""
        hashtags = []
        
        for topic in topics[:3]:
            hashtag = f"#{topic.replace(' ', '').lower()}"
            hashtags.append(hashtag)
        
        # Add platform-specific hashtags
        if platform == "linkedin":
            hashtags.extend(["#business", "#professional"])
        elif platform == "twitter":
            hashtags.extend(["#thread", "#insights"])
        
        return hashtags[:5]
    
    def _load_format_configs(self) -> Dict[ContentFormat, Dict]:
        """Load format-specific configurations."""
        return {
            ContentFormat.twitter_thread: {
                "max_tweets": 10,
                "chars_per_tweet": 280,
                "include_numbers": True
            },
            ContentFormat.linkedin_post: {
                "max_chars": 3000,
                "include_hook": True,
                "include_cta": True
            },
            ContentFormat.blog_post: {
                "min_words": 500,
                "include_sections": True,
                "seo_optimized": True
            }
        }


class EnhancedRepurposeService:
    """Enhanced content repurposing service."""
    
    def __init__(self, db: Session):
        self.db = db
        self.analyzer = ContentAnalyzer()
        self.generator = FormatGenerator(self.analyzer)
        self.credit_service = CreditService(db)
    
    async def create_repurpose_job(
        self, 
        project_id: int, 
        user_id: int, 
        job_create: ContentRepurposingJobCreate
    ) -> ContentRepurposingJob:
        """Create and start a content repurposing job."""
        
        # Estimate credits
        estimated_credits = self._estimate_credits(job_create)
        
        # Create job
        job = ContentRepurposingJob(
            project_id=project_id,
            created_by_id=user_id,
            name=job_create.name,
            source_text=job_create.source_text,
            source_url=job_create.source_url,
            source_title=job_create.source_title,
            target_format=job_create.target_format,
            target_tone=job_create.target_tone,
            target_length=job_create.target_length,
            target_audience=job_create.target_audience,
            custom_instructions=job_create.custom_instructions,
            generate_multiple_variants=job_create.generate_multiple_variants,
            variant_count=job_create.variant_count or 1,
            include_hashtags=job_create.include_hashtags,
            include_cta=job_create.include_cta,
            preserve_key_points=job_create.preserve_key_points,
            estimated_credits=estimated_credits,
            status=RepurposingStatus.pending
        )
        
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        # Publish SSE event
        await sse_manager.publish_event(
            project_id=project_id,
            event_type=SSEEventType.CONTENT_GENERATED,
            data={
                "job_id": job.job_id,
                "job_name": job.name,
                "target_format": job.target_format.value,
                "estimated_credits": estimated_credits
            },
            privacy_level=PrivacyLevel.INTERNAL
        )
        
        # Start processing
        asyncio.create_task(self._process_repurpose_job(job.id))
        
        return job
    
    async def _process_repurpose_job(self, job_id: int):
        """Process the repurposing job."""
        job = self.db.query(ContentRepurposingJob).filter(ContentRepurposingJob.id == job_id).first()
        if not job:
            return
        
        try:
            job.status = RepurposingStatus.queued
            job.started_at = datetime.utcnow()
            self.db.commit()
            
            # Stage 1: Content Analysis
            await self._analyze_stage(job)
            
            # Stage 2: Content Generation
            await self._generate_stage(job)
            
            # Stage 3: Optimization
            await self._optimize_stage(job)
            
            # Complete job
            job.status = RepurposingStatus.completed
            job.completed_at = datetime.utcnow()
            job.progress_percentage = 100.0
            
            self.db.commit()
            
            await sse_manager.publish_event(
                project_id=job.project_id,
                event_type=SSEEventType.CONTENT_GENERATED,
                data={
                    "job_id": job.job_id,
                    "status": "completed",
                    "variants_generated": len(job.outputs),
                    "credits_used": job.actual_credits_used
                },
                privacy_level=PrivacyLevel.INTERNAL
            )
            
        except Exception as e:
            logger.error(f"Repurpose job failed for job {job_id}: {str(e)}")
            job.status = RepurposingStatus.failed
            job.error_message = str(e)
            self.db.commit()
    
    async def _analyze_stage(self, job: ContentRepurposingJob):
        """Analyze source content."""
        job.status = RepurposingStatus.analyzing
        job.current_stage = "Analyzing content"
        job.progress_percentage = 20.0
        self.db.commit()
        
        # Analyze content
        analysis = self.analyzer.analyze_content(job.source_text or "", job.source_title)
        job.content_analysis = analysis
        
        job.progress_percentage = 40.0
        self.db.commit()
    
    async def _generate_stage(self, job: ContentRepurposingJob):
        """Generate repurposed content."""
        job.status = RepurposingStatus.generating
        job.current_stage = "Generating content"
        job.progress_percentage = 50.0
        self.db.commit()
        
        # Generate main content
        generated = self.generator.generate_content(
            job.source_text or "",
            job.target_format,
            job.target_tone,
            job.target_length,
            job.custom_instructions
        )
        
        # Create main output
        main_output = ContentRepurposeOutput(
            job_id=job.id,
            variant_name="Main Version",
            content_format=job.target_format,
            generated_content=json.dumps(generated.get("content", {})),
            title=generated.get("title"),
            main_content=generated.get("body", str(generated.get("content", ""))),
            call_to_action=generated.get("call_to_action"),
            hashtags=generated.get("hashtags", []),
            word_count=generated.get("word_count", 0),
            character_count=generated.get("character_count", 0),
            format_specific_data=generated.get("format_specific_data", {}),
            predicted_engagement=generated.get("estimated_engagement", 0.0)
        )
        
        self.db.add(main_output)
        
        # Generate variants if requested
        if job.generate_multiple_variants and job.variant_count > 1:
            for i in range(2, job.variant_count + 1):
                variant = self.generator.generate_content(
                    job.source_text or "",
                    job.target_format,
                    job.target_tone,
                    job.target_length,
                    f"{job.custom_instructions or ''} - Variant {i}"
                )
                
                variant_output = ContentRepurposeOutput(
                    job_id=job.id,
                    variant_name=f"Variant {i}",
                    content_format=job.target_format,
                    generated_content=json.dumps(variant.get("content", {})),
                    title=variant.get("title"),
                    main_content=variant.get("body", str(variant.get("content", ""))),
                    format_specific_data=variant.get("format_specific_data", {}),
                    predicted_engagement=variant.get("estimated_engagement", 0.0)
                )
                
                self.db.add(variant_output)
        
        job.actual_credits_used += job.variant_count or 1
        job.progress_percentage = 80.0
        self.db.commit()
    
    async def _optimize_stage(self, job: ContentRepurposingJob):
        """Optimize generated content."""
        job.status = RepurposingStatus.optimizing
        job.current_stage = "Optimizing content"
        job.progress_percentage = 90.0
        self.db.commit()
        
        # Generate optimization suggestions
        suggestions = [
            "Consider A/B testing different variants",
            "Optimize posting time for target audience",
            "Add relevant trending hashtags",
            "Include visual elements for better engagement"
        ]
        
        job.optimization_suggestions = suggestions
        job.progress_percentage = 95.0
        self.db.commit()
    
    def _estimate_credits(self, job_create: ContentRepurposingJobCreate) -> int:
        """Estimate credits needed."""
        base_credits = 5
        variant_credits = (job_create.variant_count or 1) * 2
        format_complexity = 1
        
        if job_create.target_format in [ContentFormat.video_script, ContentFormat.blog_post]:
            format_complexity = 2
        
        return base_credits + variant_credits + format_complexity
    
    def get_job(self, job_id: int) -> Optional[ContentRepurposingJob]:
        """Get job by ID."""
        return self.db.query(ContentRepurposingJob).filter(ContentRepurposingJob.id == job_id).first()
    
    def get_jobs_for_project(self, project_id: int) -> List[ContentRepurposingJob]:
        """Get all jobs for a project."""
        return self.db.query(ContentRepurposingJob).filter(
            ContentRepurposingJob.project_id == project_id
        ).order_by(ContentRepurposingJob.created_at.desc()).all()
    
    def get_job_outputs(self, job_id: int) -> List[ContentRepurposeOutput]:
        """Get outputs for a job."""
        return self.db.query(ContentRepurposeOutput).filter(
            ContentRepurposeOutput.job_id == job_id
        ).all()


# Backwards-compatible shim expected by endpoints
class RepurposeService:
    """
    Compatibility wrapper exposing sync methods expected by legacy endpoints,
    delegating to EnhancedRepurposeService under the hood.
    """

    def __init__(self, db: Session):
        self._impl = EnhancedRepurposeService(db)

    def create_repurposing_job(self, *, project_id: int, user_id: int, job_in: ContentRepurposingJobCreate):
        """Synchronously create a repurposing job by running the async impl."""
        return asyncio.run(self._impl.create_repurpose_job(project_id, user_id, job_in))

    def get_jobs_for_project(self, *, project_id: int):
        return self._impl.get_jobs_for_project(project_id)

    def get_job(self, *, job_id: int):
        return self._impl.get_job(job_id)




