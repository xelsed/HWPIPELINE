"""
Scrape ITP GitHub to understand what data the schema needs.
"""

import requests
from bs4 import BeautifulSoup
import json

def scrape_page(url):
    """Scrape a page and return text + links."""
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(resp.text, 'html.parser')
    
    # Get main content
    content = soup.find('article', class_='markdown-body')
    if not content:
        content = soup.find('div', class_='markdown-body')
    
    text = content.get_text(separator='\n', strip=True) if content else ""
    
    # Get links
    links = []
    for a in soup.find_all('a', href=True):
        links.append({
            "text": a.get_text(strip=True)[:50],
            "url": a['href']
        })
    
    return {"text": text, "links": links}


def analyze_structure(text):
    """Look for patterns in the content."""
    patterns = {
        "has_weeks": "week" in text.lower(),
        "has_sections": "section" in text.lower(),
        "has_homework": "homework" in text.lower() or "assignment" in text.lower(),
        "has_due_dates": "due" in text.lower(),
        "has_readings": "read" in text.lower() or "watch" in text.lower(),
        "has_professors": any(name in text for name in ["Mimi", "Shawn", "Ellen", "Dave", "Sam", "John"]),
    }
    return patterns


print("=" * 60)
print("SCRAPING ITP GITHUB TO UNDERSTAND DATA STRUCTURE")
print("=" * 60)

# 1. Scrape main syllabus
print("\n1️⃣ MAIN SYLLABUS PAGE")
print("-" * 40)
main = scrape_page("https://github.com/ITPNYU/ICM-2025-Code")
print(f"Content length: {len(main['text'])} chars")
print(f"Links found: {len(main['links'])}")

# Show structure patterns
patterns = analyze_structure(main['text'])
print(f"\nPatterns detected:")
for k, v in patterns.items():
    print(f"  {k}: {v}")

# Show first part of content
print(f"\n--- Content Preview ---")
print(main['text'][:2000])

# 2. Find homework wiki links
print("\n\n2️⃣ HOMEWORK WIKI PAGES")
print("-" * 40)

wiki_links = [l for l in main['links'] if 'wiki' in l['url'].lower() and 'homework' in l['url'].lower()]
print(f"Found {len(wiki_links)} homework wiki links:")
for l in wiki_links[:10]:
    print(f"  - {l['text']}: {l['url']}")

# 3. Scrape one homework page to see structure
if wiki_links:
    print("\n\n3️⃣ SAMPLE HOMEWORK PAGE STRUCTURE")
    print("-" * 40)
    
    # Get first homework page
    hw_url = wiki_links[0]['url']
    if not hw_url.startswith('http'):
        hw_url = "https://github.com" + hw_url
    
    print(f"Scraping: {hw_url}")
    hw_page = scrape_page(hw_url)
    
    print(f"Content length: {len(hw_page['text'])} chars")
    print(f"\n--- Homework Page Content (first 3000 chars) ---")
    print(hw_page['text'][:3000])

# 4. Analyze what fields we need
print("\n\n4️⃣ DETECTED DATA FIELDS NEEDED")
print("-" * 40)
print("""
Based on scraping, the schema needs:

COURSE LEVEL:
- course_name (e.g., "ICM-2025-Code")
- course_description
- platform (e.g., "p5.js")

SECTION LEVEL:  
- section_number (01, 02, 03...)
- instructor_name
- homework_wiki_url

WEEK LEVEL:
- week_number (1-7 for Code, 1-7 for Media)
- topic (e.g., "Introduction and Drawing")
- syllabus_url

ASSIGNMENT LEVEL:
- title (e.g., "Self Portrait")
- description
- due_date (relative: "before next class" or absolute)
- week_number
- instructor
- section

RESOURCES:
- readings[] (videos, chapters)
- resources[] (worksheets, links)
- examples[] (code examples)
""")

# 5. Save raw data for reference
output = {
    "main_page": {
        "url": "https://github.com/ITPNYU/ICM-2025-Code",
        "content_preview": main['text'][:5000],
        "patterns": patterns
    },
    "homework_links": wiki_links,
    "sample_homework": hw_page['text'][:5000] if wiki_links else None
}

with open("scraped_data_analysis.json", "w") as f:
    json.dump(output, f, indent=2)

print("\n✓ Saved raw analysis to scraped_data_analysis.json")
