import requests
from bs4 import BeautifulSoup
import json
import openai
import os
from dotenv import load_dotenv

load_dotenv()

url = 'https://github.com/ITPNYU/ICM-2025-Code'
headers = {'User-Agent': 'HWPipeline/1.0'}

print('Fetching main page...')
resp = requests.get(url, headers=headers)
soup = BeautifulSoup(resp.text, 'html.parser')
content = soup.find('article', class_='markdown-body')
main_text = content.get_text(separator='\n', strip=True) if content else ''

all_links = []
relevant_links = []
for a in soup.find_all('a', href=True):
    href = a['href']
    link_text = a.get_text(strip=True)
    full_url = href if href.startswith('http') else f'https://github.com{href}'
    link_data = {'text': link_text, 'url': full_url}
    all_links.append(link_data)
    
    # Pre-filter for relevant links
    href_lower = href.lower()
    if any(kw in href_lower for kw in ['homework', 'assignment', 'syllabus', 'wiki', 'week']):
        relevant_links.append(link_data)

links_for_ai = relevant_links if relevant_links else all_links[:100]
print(f'Found {len(all_links)} total links, {len(relevant_links)} relevant')

client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

ai_prompt = f"""From this list of links, select ONLY the ones that lead to homework/assignment pages.

LINKS ON PAGE:
{json.dumps(links_for_ai, indent=2)}

RULES:
1. You MUST select URLs exactly as they appear in the list above - do NOT modify or make up URLs
2. Select links that contain actual homework assignments for students
3. EXCLUDE: discussion pages, Q&A, old archives, external sites
4. INCLUDE: homework pages, syllabus, assignment pages

Return JSON with EXACT URLs from the list:
{{
    "homework_pages": [
        {{"url": "EXACT url from list above", "text": "link text", "instructor": "name if in URL/text", "section": "number if in URL/text", "reason": "brief reason"}}
    ],
    "pattern_discovered": "URL pattern you noticed",
    "total_found": number
}}"""

print('Asking AI to identify homework pages...')
response = client.chat.completions.create(
    model='gpt-4o-mini',
    messages=[{'role': 'user', 'content': ai_prompt}],
    response_format={'type': 'json_object'}
)

result = json.loads(response.choices[0].message.content)
print(f'\nPattern discovered: {result.get("pattern_discovered")}')
print(f'\nFound {len(result.get("homework_pages", []))} pages:')
for i, hw in enumerate(result.get('homework_pages', [])):
    print(f'  {i+1}. {hw.get("instructor")} (Section {hw.get("section")})')
    print(f'     URL: {hw.get("url")}')
    print(f'     Reason: {hw.get("reason")}')
