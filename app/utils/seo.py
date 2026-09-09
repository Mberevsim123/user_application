from typing import Dict, Any, Optional, List
from urllib.parse import urljoin
from flask import request, current_app
from datetime import datetime
import re

from app.config import settings


class SeoHelpers:
    """SEO helper functions"""
    
    @staticmethod
    def generate_meta_tags(title: str = None, 
                          description: str = None,
                          keywords: List[str] = None,
                          image: str = None,
                          url: str = None,
                          og_type: str = 'website') -> Dict[str, str]:
        """Generate meta tags for SEO"""
        site_url = str(settings.SEO.SITE_URL)
        
        # Default values
        title = title or settings.SEO.SITE_NAME
        description = description or settings.SEO.SITE_DESCRIPTION
        keywords = keywords or settings.SEO.SITE_KEYWORDS
        image = image or settings.SEO.SOCIAL_IMAGE
        
        # Try to get current URL, fallback to site_url
        try:
            current_url = url or request.url
        except RuntimeError:
            current_url = url or site_url
        
        # Build absolute URL for image
        if image and not image.startswith(('http://', 'https://')):
            image = urljoin(site_url, image)
        
        meta = {
            'title': title,
            'description': description,
            'keywords': ', '.join(keywords),
            'og_title': title,
            'og_description': description,
            'og_url': current_url,
            'og_type': og_type,
            'og_site_name': settings.SEO.SITE_NAME,
            'twitter_card': 'summary_large_image',
            'twitter_title': title,
            'twitter_description': description,
            'canonical_url': current_url
        }
        
        if image:
            meta['og_image'] = image
            meta['twitter_image'] = image
        
        return meta
    
    @staticmethod
    def generate_structured_data(content_type: str, 
                                 data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate structured data for SEO"""
        site_url = str(settings.SEO.SITE_URL)
        
        if content_type == 'person':
            return {
                "@context": "https://schema.org",
                "@type": "Person",
                "name": data.get('name', settings.SEO.AUTHOR),
                "jobTitle": data.get('job_title'),
                "description": data.get('description', settings.SEO.SITE_DESCRIPTION),
                "url": site_url,
                "image": data.get('image'),
                "email": data.get('email'),
                "sameAs": data.get('social_links', [])
            }
        
        elif content_type == 'article':
            return {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": data.get('title'),
                "description": data.get('description'),
                "image": data.get('image'),
                "author": {
                    "@type": "Person",
                    "name": data.get('author', settings.SEO.AUTHOR)
                },
                "datePublished": data.get('date_published'),
                "dateModified": data.get('date_modified'),
                "publisher": {
                    "@type": "Organization",
                    "name": settings.SEO.SITE_NAME
                }
            }
        
        elif content_type == 'breadcrumb':
            return {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": data.get('items', [])
            }
        
        elif content_type == 'organization':
            return {
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": settings.SEO.SITE_NAME,
                "url": site_url,
                "logo": data.get('logo'),
                "description": settings.SEO.SITE_DESCRIPTION,
                "sameAs": data.get('social_links', [])
            }
        
        return {}

    @staticmethod
    def generate_sitemap_xml(entries: List[Dict[str, Any]]) -> str:
        """Generate sitemap XML"""
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
        xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        
        for entry in entries:
            xml += '  <url>\n'
            xml += f'    <loc>{entry["url"]}</loc>\n'
            if 'priority' in entry:
                xml += f'    <priority>{entry["priority"]:.1f}</priority>\n'
            if 'changefreq' in entry:
                xml += f'    <changefreq>{entry["changefreq"]}</changefreq>\n'
            xml += '  </url>\n'
        
        xml += '</urlset>'
        return xml

    @staticmethod
    def generate_robots_txt(sitemap_url: str = None) -> str:
        """Generate robots.txt content"""
        site_url = str(settings.SEO.SITE_URL)
        sitemap = sitemap_url or f"{site_url}/sitemap.xml"
        
        robots = [
            "User-agent: *",
            "Allow: /",
            "",
            "Disallow: /admin/",
            "Disallow: /auth/",
            "Disallow: /api/",
            "Disallow: /static/uploads/",
            "",
            f"Sitemap: {sitemap}",
            ""
        ]
        
        return "\n".join(robots)


class SeoManager:
    """Manage SEO for pages"""
    
    def __init__(self):
        # Don't call generate_meta_tags during import
        # Use a property or lazy initialization
        self._default_meta = None
        self.cache = {}
    
    @property
    def default_meta(self) -> Dict[str, str]:
        """Lazy load default meta tags"""
        if self._default_meta is None:
            self._default_meta = SeoHelpers.generate_meta_tags()
        return self._default_meta
    
    def get_meta_for_page(self, page: str, **kwargs) -> Dict[str, str]:
        """Get meta tags for a specific page"""
        import hashlib
        import json
        
        # Generate cache key
        cache_key = f"{page}:{hashlib.md5(str(sorted(kwargs.items())).encode()).hexdigest()}"
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        # Page-specific meta
        page_meta = {
            'home': {
                'title': f"{settings.SEO.SITE_NAME} - Home",
                'description': settings.SEO.SITE_DESCRIPTION,
            },
            'about': {
                'title': f"About - {settings.SEO.SITE_NAME}",
                'description': "Learn about my professional journey and expertise.",
            },
            'projects': {
                'title': f"Projects - {settings.SEO.SITE_NAME}",
                'description': "Explore my portfolio of projects and work.",
            },
            'skills': {
                'title': f"Skills - {settings.SEO.SITE_NAME}",
                'description': "View my technical skills and expertise.",
            },
            'contact': {
                'title': f"Contact - {settings.SEO.SITE_NAME}",
                'description': "Get in touch with me.",
            },
            'experience': {
                'title': f"Experience - {settings.SEO.SITE_NAME}",
                'description': "View my professional experience and career journey.",
            },
            'certifications': {
                'title': f"Certifications - {settings.SEO.SITE_NAME}",
                'description': "View my professional certifications and credentials.",
            },
            'education': {
                'title': f"Education - {settings.SEO.SITE_NAME}",
                'description': "View my educational background and qualifications.",
            }
        }
        
        # Get page meta or use defaults
        meta_data = page_meta.get(page, {})
        
        # Override with provided kwargs
        meta_data.update(kwargs)
        
        # Generate meta tags
        meta = SeoHelpers.generate_meta_tags(**meta_data)
        
        # Cache result
        self.cache[cache_key] = meta
        
        return meta
    
    def get_sitemap_entries(self) -> List[Dict[str, Any]]:
        """Generate sitemap entries"""
        base_url = str(settings.SEO.SITE_URL)
        now = datetime.utcnow().isoformat()
        
        # Static pages
        pages = [
            {'url': base_url, 'priority': 1.0, 'changefreq': 'daily'},
            {'url': f"{base_url}/about", 'priority': 0.8, 'changefreq': 'monthly'},
            {'url': f"{base_url}/projects", 'priority': 0.9, 'changefreq': 'weekly'},
            {'url': f"{base_url}/skills", 'priority': 0.7, 'changefreq': 'monthly'},
            {'url': f"{base_url}/experience", 'priority': 0.7, 'changefreq': 'monthly'},
            {'url': f"{base_url}/education", 'priority': 0.6, 'changefreq': 'monthly'},
            {'url': f"{base_url}/certifications", 'priority': 0.6, 'changefreq': 'monthly'},
            {'url': f"{base_url}/contact", 'priority': 0.6, 'changefreq': 'monthly'},
        ]
        
        return pages
    
    def generate_sitemap_xml(self) -> str:
        """Generate sitemap XML"""
        entries = self.get_sitemap_entries()
        return SeoHelpers.generate_sitemap_xml(entries)
    
    def generate_robots_txt(self) -> str:
        """Generate robots.txt content"""
        site_url = str(settings.SEO.SITE_URL)
        return SeoHelpers.generate_robots_txt(f"{site_url}/sitemap.xml")


# Export for convenience
seo_manager = SeoManager()
seo_helpers = SeoHelpers()