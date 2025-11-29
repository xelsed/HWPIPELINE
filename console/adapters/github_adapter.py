"""
GitHub ITP Adapter
------------------
Fetches homework from GitHub wiki pages (e.g., ITPNYU/ICM-2025-Code)
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
import re
import os
from datetime import datetime
import openai
from dotenv import load_dotenv

from .base import BaseAdapter, UnifiedAssignment, AdapterRegistry

load_dotenv()


class GitHubITPAdapter(BaseAdapter):
    """
    Adapter for scraping ITP course homework from GitHub.
    
    Handles:
    - GitHub repo main pages (README with syllabus)
    - GitHub wiki pages (homework per instructor)
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.source_type = "github"
        self.name = "GitHub ITP"
        
        # Config
        self.repo_url = config.get("repo_url", "https://github.com/ITPNYU/ICM-2025-Code")
        self.use_ai = config.get("use_ai", True)
        
        # Session
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "HWPipeline/1.0"
        })
        
        # OpenAI client for parsing
        if self.use_ai:
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                self.openai_client = openai.OpenAI(api_key=api_key)
            else:
                self.use_ai = False
    
    def test_connection(self) -> bool:
        """Test if we can reach GitHub."""
        try:
            resp = self.session.get(self.repo_url, timeout=10)
            return resp.status_code == 200
        except Exception as e:
            print(f"GitHub connection test failed: {e}")
            return False
    
    def fetch_raw(self) -> List[Dict]:
        """
        Fetch all homework data from the repo.
        Returns list of raw page data.
        """
        results = []
        
        # 1. Fetch main page to discover structure
        main_page = self._scrape_page(self.repo_url)
        if not main_page:
            return results
        
        # 2. Find homework wiki links
        wiki_links = self._find_homework_links(main_page)
        
        # 3. Scrape each homework page
        for link in wiki_links:
            page_data = self._scrape_page(link["url"])
            if page_data:
                page_data["instructor"] = link.get("instructor", "")
                page_data["section"] = link.get("section", "")
                results.append(page_data)
        
        return results
    
    def _scrape_page(self, url: str) -> Optional[Dict]:
        """Scrape a single page."""
        try:
            resp = self.session.get(url, timeout=30)
            if resp.status_code != 200:
                return None
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Get main content
            content = (
                soup.find('article', class_='markdown-body') or
                soup.find('div', class_='markdown-body') or
                soup.find('main')
            )
            
            text = content.get_text(separator='\n', strip=True) if content else ""
            
            return {
                "url": url,
                "title": soup.title.string if soup.title else "",
                "text": text,
                "html": str(content) if content else ""
            }
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            return None
    
    def _find_homework_links(self, page_data: Dict) -> List[Dict]:
        """Find homework wiki links from a page."""
        links = []
        
        # Parse the HTML to find links
        soup = BeautifulSoup(page_data.get("html", ""), 'html.parser')
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            text = a.get_text(strip=True)
            
            # Look for homework wiki pages
            if 'wiki' in href.lower() and 'homework' in href.lower():
                full_url = href if href.startswith('http') else f"https://github.com{href}"
                
                # Try to extract instructor from URL
                instructor = ""
                section = ""
                
                # Pattern: Homework-Mimi-01
                match = re.search(r'Homework-(\w+)-(\d+)', href)
                if match:
                    instructor = match.group(1)
                    section = match.group(2)
                
                links.append({
                    "url": full_url,
                    "text": text,
                    "instructor": instructor,
                    "section": section
                })
        
        return links
    
    def normalize(self, raw_data: Dict) -> List[UnifiedAssignment]:
        """
        Convert raw GitHub page data to unified assignments.
        Uses AI to extract structured homework data.
        """
        assignments = []
        
        if self.use_ai:
            # Use AI to extract assignments
            extracted = self._ai_extract_assignments(raw_data)
            for item in extracted:
                assignment = UnifiedAssignment(
                    id=f"github_{raw_data.get('section', 'xx')}_{item.get('week', 0)}_{self._slugify(item.get('title', ''))}",
                    title=item.get("title", ""),
                    description=item.get("description", ""),
                    requirements=item.get("requirements", []),
                    due_date=item.get("due_date"),
                    course_id="ICM-2025-Code",
                    course_name="Introduction to Computational Media",
                    instructor=raw_data.get("instructor", item.get("instructor", "")),
                    section=raw_data.get("section", ""),
                    week_number=item.get("week"),
                    readings=item.get("readings", []),
                    resources=item.get("resources", []),
                    source_type="github",
                    source_url=raw_data.get("url", ""),
                    source_raw=item
                )
                assignments.append(assignment)
        else:
            # Basic extraction without AI
            assignments = self._basic_extract(raw_data)
        
        return assignments
    
    def _ai_extract_assignments(self, page_data: Dict) -> List[Dict]:
        """Use OpenAI to extract assignments from page content."""
        
        prompt = f"""
Extract ALL homework assignments from this course page.

PAGE CONTENT:
{page_data.get('text', '')[:8000]}

For each assignment, extract:
- title: Assignment name
- description: What the student needs to do
- week: Week number (1-7)
- due_date: Due date if mentioned (YYYY-MM-DD format or null)
- requirements: List of specific requirements
- readings: List of videos/chapters to watch/read
- resources: List of worksheets, links, examples

Return JSON:
{{
    "assignments": [
        {{
            "title": "Self Portrait",
            "description": "Create a self-portrait using p5.js...",
            "week": 1,
            "due_date": null,
            "requirements": ["Create p5 account", "Blog post"],
            "readings": ["Coding Train 1.1-1.6"],
            "resources": ["Worksheet 1"]
        }}
    ]
}}
"""
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            return result.get("assignments", [])
        
        except Exception as e:
            print(f"AI extraction error: {e}")
            return []
    
    def _basic_extract(self, page_data: Dict) -> List[UnifiedAssignment]:
        """Basic extraction without AI - pattern matching."""
        assignments = []
        text = page_data.get("text", "")
        
        # Find week sections
        week_pattern = re.compile(r'Week\s*(\d+)', re.IGNORECASE)
        weeks = list(week_pattern.finditer(text))
        
        for i, match in enumerate(weeks):
            week_num = int(match.group(1))
            start = match.end()
            end = weeks[i + 1].start() if i + 1 < len(weeks) else len(text)
            
            week_content = text[start:end]
            
            assignment = UnifiedAssignment(
                id=f"github_{page_data.get('section', 'xx')}_week{week_num}",
                title=f"Week {week_num} Assignment",
                description=week_content[:500],
                week_number=week_num,
                instructor=page_data.get("instructor", ""),
                section=page_data.get("section", ""),
                source_type="github",
                source_url=page_data.get("url", "")
            )
            assignments.append(assignment)
        
        return assignments
    
    def _slugify(self, text: str) -> str:
        """Convert text to slug."""
        return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')[:30]


# Register the adapter
AdapterRegistry.register("github_itp", GitHubITPAdapter)
