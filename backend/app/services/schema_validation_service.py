"""
Schema Validation Service

Provides schema.org structured data validation and management:
- JSON-LD detection and extraction
- Schema validation against schema.org specifications
- Coverage calculation across pages
- Template mapping and suggestions
- Validation error reporting
"""
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from app.models.crawled_page import CrawledPage
from app.core.logging import get_logger

logger = get_logger(__name__)


class SchemaValidationService:
    """Service for schema.org validation and management."""
    
    # Common schema types and their requirements
    SCHEMA_TYPES = {
        "Article": {
            "required": ["headline", "author", "datePublished"],
            "recommended": ["image", "publisher", "dateModified", "description"]
        },
        "Product": {
            "required": ["name", "image", "description"],
            "recommended": ["brand", "offers", "aggregateRating", "review"]
        },
        "Organization": {
            "required": ["name"],
            "recommended": ["url", "logo", "contactPoint", "sameAs"]
        },
        "LocalBusiness": {
            "required": ["name", "address"],
            "recommended": ["telephone", "openingHours", "priceRange", "geo"]
        },
        "FAQPage": {
            "required": ["mainEntity"],
            "recommended": []
        },
        "BreadcrumbList": {
            "required": ["itemListElement"],
            "recommended": []
        },
        "WebPage": {
            "required": ["name"],
            "recommended": ["description", "url"]
        },
        "Person": {
            "required": ["name"],
            "recommended": ["jobTitle", "image", "sameAs"]
        },
        "Event": {
            "required": ["name", "startDate", "location"],
            "recommended": ["description", "image", "endDate", "offers"]
        },
        "Recipe": {
            "required": ["name", "image", "author", "datePublished"],
            "recommended": ["recipeIngredient", "recipeInstructions", "totalTime"]
        }
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def detect_schemas(self, project_id: int, page_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Detect schemas across project pages or specific page.
        
        Args:
            project_id: Project ID
            page_id: Optional specific page ID
            
        Returns:
            Schema detection results with types and counts
        """
        if page_id:
            pages = self.db.query(CrawledPage).filter(
                CrawledPage.project_id == project_id,
                CrawledPage.id == page_id
            ).all()
        else:
            pages = self.db.query(CrawledPage).filter(
                CrawledPage.project_id == project_id
            ).all()
        
        schema_data = {
            "project_id": project_id,
            "total_pages": len(pages),
            "pages_with_schema": 0,
            "schema_types": {},
            "pages": []
        }
        
        for page in pages:
            page_schemas = self._extract_schemas_from_page(page)
            
            if page_schemas:
                schema_data["pages_with_schema"] += 1
                
                page_info = {
                    "page_id": page.id,
                    "url": page.url,
                    "schemas": page_schemas,
                    "schema_count": len(page_schemas)
                }
                schema_data["pages"].append(page_info)
                
                # Count schema types
                for schema in page_schemas:
                    schema_type = schema.get("@type", "Unknown")
                    if schema_type not in schema_data["schema_types"]:
                        schema_data["schema_types"][schema_type] = {
                            "count": 0,
                            "pages": []
                        }
                    schema_data["schema_types"][schema_type]["count"] += 1
                    schema_data["schema_types"][schema_type]["pages"].append(page.url)
        
        return schema_data
    
    def validate_schema(self, schema_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate a JSON-LD schema object.
        
        Args:
            schema_json: Schema object to validate
            
        Returns:
            Validation results with errors and warnings
        """
        errors = []
        warnings = []
        
        # Check for @context
        if "@context" not in schema_json:
            errors.append({
                "field": "@context",
                "message": "Missing @context property",
                "severity": "error"
            })
        elif schema_json["@context"] != "https://schema.org":
            warnings.append({
                "field": "@context",
                "message": f"Non-standard @context: {schema_json['@context']}",
                "severity": "warning"
            })
        
        # Check for @type
        if "@type" not in schema_json:
            errors.append({
                "field": "@type",
                "message": "Missing @type property",
                "severity": "error"
            })
            return {
                "valid": False,
                "errors": errors,
                "warnings": warnings,
                "schema_type": "Unknown"
            }
        
        schema_type = schema_json["@type"]
        
        # Validate against known schema requirements
        if schema_type in self.SCHEMA_TYPES:
            requirements = self.SCHEMA_TYPES[schema_type]
            
            # Check required fields
            for required_field in requirements["required"]:
                if required_field not in schema_json:
                    errors.append({
                        "field": required_field,
                        "message": f"Missing required field for {schema_type}",
                        "severity": "error"
                    })
            
            # Check recommended fields
            for recommended_field in requirements["recommended"]:
                if recommended_field not in schema_json:
                    warnings.append({
                        "field": recommended_field,
                        "message": f"Missing recommended field for {schema_type}",
                        "severity": "warning"
                    })
        else:
            warnings.append({
                "field": "@type",
                "message": f"Unknown schema type: {schema_type}",
                "severity": "warning"
            })
        
        return {
            "valid": len(errors) == 0,
            "schema_type": schema_type,
            "errors": errors,
            "warnings": warnings,
            "completeness_score": self._calculate_completeness(schema_json, schema_type)
        }
    
    def calculate_coverage(self, project_id: int) -> Dict[str, Any]:
        """
        Calculate schema coverage across project.
        
        Args:
            project_id: Project ID
            
        Returns:
            Coverage statistics and analysis
        """
        detection_results = self.detect_schemas(project_id)
        
        total_pages = detection_results["total_pages"]
        pages_with_schema = detection_results["pages_with_schema"]
        
        coverage_percentage = (pages_with_schema / total_pages * 100) if total_pages > 0 else 0
        
        # Analyze schema type distribution
        type_coverage = {}
        for schema_type, data in detection_results["schema_types"].items():
            type_coverage[schema_type] = {
                "count": data["count"],
                "percentage": (data["count"] / total_pages * 100) if total_pages > 0 else 0,
                "sample_pages": data["pages"][:3]  # First 3 pages as samples
            }
        
        # Identify gaps
        gaps = self._identify_coverage_gaps(detection_results)
        
        return {
            "project_id": project_id,
            "total_pages": total_pages,
            "pages_with_schema": pages_with_schema,
            "coverage_percentage": round(coverage_percentage, 2),
            "schema_types_found": len(detection_results["schema_types"]),
            "type_coverage": type_coverage,
            "gaps": gaps,
            "recommendations": self._generate_coverage_recommendations(coverage_percentage, gaps)
        }
    
    def suggest_schema_templates(
        self,
        page_url: str,
        page_content: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Suggest appropriate schema templates for a page.
        
        Args:
            page_url: Page URL
            page_content: Optional page content for analysis
            
        Returns:
            List of suggested schema templates
        """
        suggestions = []
        
        # Analyze URL patterns
        url_lower = page_url.lower()
        
        if "/blog/" in url_lower or "/article/" in url_lower or "/news/" in url_lower:
            suggestions.append({
                "type": "Article",
                "confidence": "high",
                "reason": "URL pattern suggests article content",
                "template": self._get_template("Article")
            })
        
        if "/product/" in url_lower or "/shop/" in url_lower:
            suggestions.append({
                "type": "Product",
                "confidence": "high",
                "reason": "URL pattern suggests product page",
                "template": self._get_template("Product")
            })
        
        if "/faq" in url_lower or "/questions" in url_lower:
            suggestions.append({
                "type": "FAQPage",
                "confidence": "high",
                "reason": "URL pattern suggests FAQ content",
                "template": self._get_template("FAQPage")
            })
        
        if "/about" in url_lower or "/company" in url_lower:
            suggestions.append({
                "type": "Organization",
                "confidence": "medium",
                "reason": "URL pattern suggests organization information",
                "template": self._get_template("Organization")
            })
        
        if "/contact" in url_lower or "/location" in url_lower:
            suggestions.append({
                "type": "LocalBusiness",
                "confidence": "medium",
                "reason": "URL pattern suggests local business information",
                "template": self._get_template("LocalBusiness")
            })
        
        # Always suggest BreadcrumbList for non-homepage
        if url_lower.count('/') > 3:  # Has path segments
            suggestions.append({
                "type": "BreadcrumbList",
                "confidence": "medium",
                "reason": "Page has navigation hierarchy",
                "template": self._get_template("BreadcrumbList")
            })
        
        return suggestions
    
    def _extract_schemas_from_page(self, page: CrawledPage) -> List[Dict[str, Any]]:
        """Extract JSON-LD schemas from page metadata."""
        schemas = []
        
        # TODO: Extract from actual page HTML when available
        # For now, check if page has schema metadata stored
        if hasattr(page, 'metadata') and page.metadata:
            metadata = page.metadata if isinstance(page.metadata, dict) else {}
            if "schemas" in metadata:
                schemas = metadata["schemas"]
        
        return schemas
    
    def _calculate_completeness(self, schema_json: Dict[str, Any], schema_type: str) -> float:
        """Calculate schema completeness score (0-100)."""
        if schema_type not in self.SCHEMA_TYPES:
            return 50.0  # Unknown type gets neutral score
        
        requirements = self.SCHEMA_TYPES[schema_type]
        total_fields = len(requirements["required"]) + len(requirements["recommended"])
        
        if total_fields == 0:
            return 100.0
        
        present_fields = 0
        
        # Count required fields (weighted more)
        for field in requirements["required"]:
            if field in schema_json:
                present_fields += 2  # Required fields count double
        
        # Count recommended fields
        for field in requirements["recommended"]:
            if field in schema_json:
                present_fields += 1
        
        max_score = len(requirements["required"]) * 2 + len(requirements["recommended"])
        score = (present_fields / max_score * 100) if max_score > 0 else 100.0
        
        return round(score, 2)
    
    def _identify_coverage_gaps(self, detection_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify schema coverage gaps."""
        gaps = []
        
        total_pages = detection_results["total_pages"]
        pages_with_schema = detection_results["pages_with_schema"]
        pages_without_schema = total_pages - pages_with_schema
        
        if pages_without_schema > 0:
            gaps.append({
                "type": "missing_schema",
                "severity": "high" if pages_without_schema > total_pages * 0.5 else "medium",
                "count": pages_without_schema,
                "description": f"{pages_without_schema} pages have no structured data"
            })
        
        # Check for common missing schema types
        schema_types_found = set(detection_results["schema_types"].keys())
        recommended_types = {"Article", "Organization", "BreadcrumbList"}
        
        missing_recommended = recommended_types - schema_types_found
        if missing_recommended:
            gaps.append({
                "type": "missing_recommended_types",
                "severity": "medium",
                "types": list(missing_recommended),
                "description": f"Missing recommended schema types: {', '.join(missing_recommended)}"
            })
        
        return gaps
    
    def _generate_coverage_recommendations(
        self,
        coverage_percentage: float,
        gaps: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate recommendations to improve coverage."""
        recommendations = []
        
        if coverage_percentage < 50:
            recommendations.append({
                "priority": "high",
                "title": "Increase schema coverage significantly",
                "description": f"Only {coverage_percentage:.1f}% of pages have structured data. Aim for at least 80% coverage.",
                "action": "Add schema markup to key pages"
            })
        elif coverage_percentage < 80:
            recommendations.append({
                "priority": "medium",
                "title": "Improve schema coverage",
                "description": f"Current coverage is {coverage_percentage:.1f}%. Aim for 80%+ for optimal results.",
                "action": "Identify and add schemas to remaining pages"
            })
        
        for gap in gaps:
            if gap["type"] == "missing_recommended_types":
                recommendations.append({
                    "priority": "medium",
                    "title": f"Add {', '.join(gap['types'])} schema",
                    "description": "These schema types are recommended for better search visibility",
                    "action": f"Implement {gap['types'][0]} schema on relevant pages"
                })
        
        return recommendations
    
    def _get_template(self, schema_type: str) -> Dict[str, Any]:
        """Get schema template for a type."""
        templates = {
            "Article": {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": "Article Headline",
                "author": {
                    "@type": "Person",
                    "name": "Author Name"
                },
                "datePublished": "2024-01-01",
                "dateModified": "2024-01-01",
                "description": "Article description",
                "image": "https://example.com/image.jpg",
                "publisher": {
                    "@type": "Organization",
                    "name": "Publisher Name",
                    "logo": {
                        "@type": "ImageObject",
                        "url": "https://example.com/logo.jpg"
                    }
                }
            },
            "Product": {
                "@context": "https://schema.org",
                "@type": "Product",
                "name": "Product Name",
                "image": "https://example.com/product.jpg",
                "description": "Product description",
                "brand": {
                    "@type": "Brand",
                    "name": "Brand Name"
                },
                "offers": {
                    "@type": "Offer",
                    "price": "99.99",
                    "priceCurrency": "USD",
                    "availability": "https://schema.org/InStock"
                }
            },
            "Organization": {
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": "Organization Name",
                "url": "https://example.com",
                "logo": "https://example.com/logo.jpg",
                "contactPoint": {
                    "@type": "ContactPoint",
                    "telephone": "+1-555-555-5555",
                    "contactType": "customer service"
                }
            },
            "LocalBusiness": {
                "@context": "https://schema.org",
                "@type": "LocalBusiness",
                "name": "Business Name",
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "123 Main St",
                    "addressLocality": "City",
                    "addressRegion": "State",
                    "postalCode": "12345",
                    "addressCountry": "US"
                },
                "telephone": "+1-555-555-5555"
            },
            "FAQPage": {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": "Question text?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "Answer text"
                        }
                    }
                ]
            },
            "BreadcrumbList": {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Home",
                        "item": "https://example.com"
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": "Category",
                        "item": "https://example.com/category"
                    }
                ]
            }
        }
        
        return templates.get(schema_type, {
            "@context": "https://schema.org",
            "@type": schema_type
        })
