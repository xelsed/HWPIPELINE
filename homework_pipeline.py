"""
Homework to Calendar Pipeline
-----------------------------
TWO-PHASE APPROACH:
1. SCHEMA PHASE: AI analyzes page and creates a structure
2. EXTRACT PHASE: AI fills the structure with data

This is better for AI because:
- Clear separation of concerns
- Schema acts as a contract
- Extraction is guided by schema
"""

import os
import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from urllib.parse import urljoin, urlparse
import re
from dotenv import load_dotenv
import openai

load_dotenv()


# ============================================================
# PHASE 1: SCHEMA DISCOVERY
# AI looks at the page and tells us what structure exists
# ============================================================

class SchemaDiscovery:
    """Discovers the structure of a course page before extracting data."""
    
    def __init__(self, client: openai.OpenAI):
        self.client = client
        self.model = "gpt-4o-mini"
    
    def discover(self, page_text: str, page_links: list) -> dict:
        """
        Look at a page and discover:
        - What kind of page is it?
        - What entities exist (professors, sections, weeks)?
        - What fields does homework have on THIS page?
        - Where can we find more homework pages?
        """
        
        links_sample = "\n".join([f"- {l['text']}: {l['url']}" for l in page_links[:30]])
        
        prompt = f"""
You are analyzing an educational course webpage to understand its STRUCTURE before extracting data.

PAGE CONTENT (sample):
{page_text[:6000]}

LINKS ON PAGE:
{links_sample}

Analyze and create a SCHEMA that describes:

1. PAGE_TYPE: What is this? (syllabus, homework_list, individual_homework, wiki, etc.)

2. ENTITIES: What organizational units exist?
   - Are there multiple professors/instructors?
   - Are there sections?
   - Are there weeks/modules?
   
3. HOMEWORK_SCHEMA: What fields does homework have on this page?
   For each field, note:
   - field_name
   - field_type (text, date, list, url, etc.)
   - is_required (always present?)
   - example (a sample value you see)

4. NAVIGATION: Links to pages with more homework data

Return as JSON:
{{
    "page_type": "syllabus|homework_list|individual_homework|wiki|other",
    "entities": {{
        "has_multiple_instructors": true/false,
        "instructors": ["list of names found"],
        "has_sections": true/false,
        "sections": ["section identifiers"],
        "has_weeks": true/false,
        "week_count": number or null,
        "organization": "by_week|by_topic|by_instructor|mixed"
    }},
    "homework_schema": {{
        "fields": [
            {{
                "name": "title",
                "type": "text",
                "required": true,
                "example": "Self Portrait"
            }},
            {{
                "name": "due_date",
                "type": "date",
                "required": false,
                "example": "Sept 15"
            }}
        ]
    }},
    "homework_pages": [
        {{
            "url": "full url",
            "instructor": "who this belongs to",
            "description": "what this page contains"
        }}
    ],
    "observations": "any other patterns you notice"
}}
"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        
        return json.loads(response.choices[0].message.content)


# ============================================================
# PHASE 2: STRUCTURED EXTRACTION
# Uses the discovered schema to extract data
# ============================================================

class StructuredExtractor:
    """Extracts homework data using a discovered schema."""
    
    def __init__(self, client: openai.OpenAI):
        self.client = client
        self.model = "gpt-4o-mini"
    
    def extract(self, page_text: str, schema: dict, context: str = "") -> list:
        """
        Extract homework using the schema as a guide.
        The AI knows exactly what fields to look for.
        """
        
        # Build field list from schema
        fields = schema.get("homework_schema", {}).get("fields", [])
        field_desc = "\n".join([
            f"- {f['name']} ({f['type']}): {'REQUIRED' if f.get('required') else 'optional'}"
            for f in fields
        ])
        
        prompt = f"""
Extract homework assignments from this page.
{f'Context: {context}' if context else ''}

YOU MUST extract these fields for each assignment:
{field_desc}

Also extract if available:
- week (number)
- instructor/professor name
- section identifier

PAGE CONTENT:
{page_text[:10000]}

Return JSON with array of assignments:
{{
    "assignments": [
        {{
            "title": "...",
            "description": "...",
            "due_date": "...",
            "week": 1,
            "instructor": "...",
            "readings": [],
            "resources": []
        }}
    ]
}}

Extract EVERY assignment. If a field is not found, use null.
"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        return result.get("assignments", [])


class PageScraper:
    """Scrapes any web page and extracts text content."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"
        })
    
    def scrape(self, url: str) -> dict:
        """Scrape a page and return structured content."""
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Remove script/style elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()
        
        # Get main content
        main_content = (
            soup.find('article') or 
            soup.find('main') or 
            soup.find('div', class_='markdown-body') or
            soup.find('div', class_='content') or
            soup.body
        )
        
        text = main_content.get_text(separator='\n', strip=True) if main_content else ""
        
        # Extract all links for discovery
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            full_url = urljoin(url, href)
            links.append({
                "text": a.get_text(strip=True),
                "url": full_url
            })
        
        return {
            "url": url,
            "title": soup.title.string if soup.title else "",
            "text": text,
            "links": links
        }
    
    def discover_subpages(self, url: str, keywords: list = None) -> list:
        """Find related subpages (wiki pages, homework links, etc.)"""
        keywords = keywords or ['homework', 'assignment', 'syllabus', 'week', 'schedule']
        
        page = self.scrape(url)
        relevant_links = []
        
        base_domain = urlparse(url).netloc
        
        for link in page["links"]:
            link_domain = urlparse(link["url"]).netloc
            link_text = link["text"].lower()
            link_url = link["url"].lower()
            
            # Same domain and matches keywords
            if link_domain == base_domain:
                if any(kw in link_text or kw in link_url for kw in keywords):
                    if link["url"] not in [l["url"] for l in relevant_links]:
                        relevant_links.append(link)
        
        return relevant_links


class LLMAnalyzer:
    """Uses OpenAI to analyze page content and extract calendar events."""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")
        
        self.client = openai.OpenAI(api_key=api_key)
        self.model = "gpt-4o-mini"  # Fast and cheap
        print(f"✓ OpenAI initialized (model: {self.model})")
    
    def discover_structure(self, page_content: str, links: list) -> dict:
        """Ask LLM to discover the structure of the course page."""
        
        links_text = "\n".join([f"- {l['text']}: {l['url']}" for l in links[:50]])
        
        prompt = f"""
Analyze this course/educational webpage. I need to understand its structure to extract homework assignments.

PAGE CONTENT:
{page_content[:8000]}

LINKS FOUND:
{links_text}

Tell me:
1. What type of page is this? (course syllabus, homework page, wiki, etc.)
2. Are there multiple sections/professors? If so, list them.
3. Are there links to individual homework pages? List the most relevant ones.
4. What's the course structure? (weekly, by topic, etc.)
5. What year/semester is this for?

Return JSON:
{{
    "page_type": "syllabus|homework|wiki|other",
    "has_multiple_sections": true/false,
    "sections": ["list of section names/professors if any"],
    "homework_links": ["urls to scrape for homework"],
    "structure": "weekly|topic|other",
    "semester": "Fall 2025 or unknown",
    "notes": "any other relevant observations"
}}
"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return self._parse_json_response(response.choices[0].message.content)
    
    def extract_homework(self, page_content: str, context: str = "") -> list:
        """Extract homework assignments with due dates from page content."""
        
        prompt = f"""
Extract ALL homework assignments from this educational page content.
{f'Context: {context}' if context else ''}

For each assignment found, extract:
- Title/name of the assignment
- Description of what needs to be done
- Due date (exact date if given, or relative like "Week 2", "next class")
- Any readings or resources required

PAGE CONTENT:
{page_content[:12000]}

Return as JSON array:
{{
    "assignments": [
        {{
            "title": "Assignment title",
            "description": "What the student needs to do",
            "due_date": "Sept 15, 2025" or "Week 2" or "before next class",
            "week": 1,
            "readings": ["list of readings/videos"],
            "resources": ["worksheets, links, etc"],
            "professor": "if mentioned",
            "section": "if mentioned"
        }}
    ]
}}

Be thorough - extract EVERY assignment mentioned, even if details are sparse.
"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        result = self._parse_json_response(response.choices[0].message.content)
        return result.get("assignments", [])
    
    def _parse_json_response(self, text: str) -> dict:
        """Extract JSON from LLM response."""
        try:
            # Find JSON block
            start = text.find('{')
            end = text.rfind('}') + 1
            if start != -1 and end > start:
                return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass
        return {}


class CalendarGenerator:
    """Generates ICS calendar files from homework assignments."""
    
    def __init__(self, default_year: int = 2025):
        self.default_year = default_year
    
    def parse_due_date(self, date_str: str, week_num: int = None) -> datetime:
        """Parse various date formats into datetime."""
        if not date_str:
            return None
        
        date_str = date_str.strip()
        
        # Try common formats
        formats = [
            "%B %d, %Y",      # September 15, 2025
            "%b %d, %Y",      # Sept 15, 2025
            "%B %d",          # September 15
            "%b %d",          # Sept 15
            "%m/%d/%Y",       # 9/15/2025
            "%m/%d",          # 9/15
            "%Y-%m-%d",       # 2025-09-15
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                if dt.year == 1900:  # No year in format
                    dt = dt.replace(year=self.default_year)
                return dt
            except ValueError:
                continue
        
        # Handle "Week X" format - estimate based on semester start
        week_match = re.search(r'week\s*(\d+)', date_str, re.IGNORECASE)
        if week_match:
            week = int(week_match.group(1))
            # Assume semester starts early September
            semester_start = datetime(self.default_year, 9, 4)
            return semester_start + timedelta(weeks=week)
        
        # Handle relative dates
        if week_num:
            semester_start = datetime(self.default_year, 9, 4)
            return semester_start + timedelta(weeks=week_num)
        
        return None
    
    def generate_ics(self, assignments: list, filename: str = "homework.ics") -> str:
        """Generate an ICS calendar file from assignments."""
        
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Homework Pipeline//EN",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH",
            f"X-WR-CALNAME:Course Homework",
        ]
        
        for i, hw in enumerate(assignments):
            due_date = self.parse_due_date(
                hw.get("due_date", ""), 
                hw.get("week")
            )
            
            if not due_date:
                # Default to week number if available
                if hw.get("week"):
                    due_date = datetime(self.default_year, 9, 4) + timedelta(weeks=hw["week"])
                else:
                    continue  # Skip if no date determinable
            
            # Create event
            uid = f"hw-{i}-{due_date.strftime('%Y%m%d')}@hwpipeline"
            title = hw.get("title", f"Assignment {i+1}")
            description = hw.get("description", "")
            
            # Add professor/section to title if available
            if hw.get("professor"):
                title = f"[{hw['professor']}] {title}"
            
            # Build description with all details
            desc_parts = [description]
            if hw.get("readings"):
                desc_parts.append("\nReadings: " + ", ".join(hw["readings"]))
            if hw.get("resources"):
                desc_parts.append("\nResources: " + ", ".join(hw["resources"]))
            
            full_desc = "\\n".join(desc_parts).replace("\n", "\\n")
            
            # Format date for ICS (all-day event)
            date_str = due_date.strftime("%Y%m%d")
            
            lines.extend([
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{datetime.now().strftime('%Y%m%dT%H%M%SZ')}",
                f"DTSTART;VALUE=DATE:{date_str}",
                f"DTEND;VALUE=DATE:{date_str}",
                f"SUMMARY:{title}",
                f"DESCRIPTION:{full_desc[:500]}",
                "END:VEVENT",
            ])
        
        lines.append("END:VCALENDAR")
        
        ics_content = "\r\n".join(lines)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(ics_content)
        
        return filename


class HomeworkPipeline:
    """Main pipeline: URL -> Scrape -> Analyze -> Calendar"""
    
    def __init__(self):
        self.scraper = PageScraper()
        self.analyzer = LLMAnalyzer()
        self.calendar = CalendarGenerator()
    
    def process(self, url: str) -> dict:
        """Process a URL and generate calendar of homework."""
        
        print(f"\n{'='*60}")
        print(f"HOMEWORK PIPELINE")
        print(f"{'='*60}")
        print(f"\n📥 Input URL: {url}\n")
        
        # Step 1: Scrape the main page
        print("1️⃣  Scraping main page...")
        main_page = self.scraper.scrape(url)
        print(f"   Found: {main_page['title']}")
        print(f"   Links: {len(main_page['links'])}")
        
        # Step 2: Discover structure with LLM
        print("\n2️⃣  Analyzing structure with Gemini...")
        structure = self.analyzer.discover_structure(
            main_page["text"], 
            main_page["links"]
        )
        print(f"   Page type: {structure.get('page_type', 'unknown')}")
        print(f"   Sections: {structure.get('sections', ['none'])}")
        print(f"   Homework links found: {len(structure.get('homework_links', []))}")
        
        # Step 3: Scrape homework pages
        all_assignments = []
        
        # First extract from main page
        print("\n3️⃣  Extracting homework...")
        main_assignments = self.analyzer.extract_homework(main_page["text"])
        all_assignments.extend(main_assignments)
        print(f"   Main page: {len(main_assignments)} assignments")
        
        # Then scrape linked homework pages
        hw_links = structure.get("homework_links", [])
        for link in hw_links[:10]:  # Limit to prevent overload
            try:
                print(f"   Scraping: {link[:60]}...")
                sub_page = self.scraper.scrape(link)
                sub_assignments = self.analyzer.extract_homework(
                    sub_page["text"],
                    context=f"From page: {sub_page['title']}"
                )
                all_assignments.extend(sub_assignments)
                print(f"      Found: {len(sub_assignments)} assignments")
            except Exception as e:
                print(f"      Error: {e}")
        
        print(f"\n   Total assignments: {len(all_assignments)}")
        
        # Step 4: Generate calendar
        print("\n4️⃣  Generating calendar...")
        ics_file = self.calendar.generate_ics(all_assignments)
        print(f"   Created: {ics_file}")
        
        # Step 5: Save JSON for reference
        output = {
            "source_url": url,
            "scraped_at": datetime.now().isoformat(),
            "structure": structure,
            "assignments": all_assignments,
            "calendar_file": ics_file
        }
        
        with open("homework_data.json", 'w') as f:
            json.dump(output, f, indent=2)
        print(f"   Created: homework_data.json")
        
        print(f"\n{'='*60}")
        print("✅ COMPLETE")
        print(f"{'='*60}")
        print(f"\n📅 Calendar file: {ics_file}")
        print(f"   Import this into Google Calendar, Outlook, or Apple Calendar")
        print(f"\n📋 Found {len(all_assignments)} homework assignments")
        
        return output


def main():
    import sys
    
    # Get URL from command line or use default
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = "https://github.com/ITPNYU/ICM-2025-Code"
        print(f"No URL provided, using default: {url}")
    
    pipeline = HomeworkPipeline()
    result = pipeline.process(url)


if __name__ == "__main__":
    main()
