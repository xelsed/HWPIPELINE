# HWPIPELINE - Complete Code Flow Documentation

> **Generated:** 2025-11-30  
> **Purpose:** Track every function, prompt, variable, and script to avoid duplicates, dead code, and orphaned code.

---

## 📁 File Structure

```
console/
├── app.py                          # Main Flask application (2055 lines)
├── pipeline.db                     # SQLite database
├── CODEFLOW.md                     # This documentation
├── adapters/
│   ├── __init__.py                 # Adapter exports
│   ├── base.py                     # BaseAdapter, UnifiedAssignment, SyncResult, AdapterRegistry
│   ├── github_adapter.py           # GitHubITPAdapter
│   └── brightspace_adapter.py      # BrightspaceAdapter, ManualEntryAdapter
├── utils/
│   ├── __init__.py                 # Utility exports
│   ├── diff_generator.py           # generate_diff, detect_ai_inferences, format_value_for_display
│   ├── question_generator.py       # QuestionGenerator, generate_questions_for_run
│   └── learning_applier.py         # LearningApplier, create_learning_from_answer
├── static/js/
│   ├── socket-handler.js           # Socket.IO events and pipeline control
│   ├── transformation-viewer.js    # Visual diff viewer
│   ├── stage-inspector.js          # Step inspection UI
│   ├── schema-chat.js              # AI chat interface
│   ├── ai-questions.js             # Question management UI
│   ├── flow-animator.js            # Data flow animations
│   └── json-tree-viewer.js         # JSON tree display
└── templates/
    ├── base.html                   # Base template
    ├── dashboard.html              # Main dashboard
    ├── assignments.html            # Assignment list with filters
    ├── assignment_detail.html      # Single assignment view
    ├── calendar.html               # Week/Instructor calendar views
    ├── sources.html                # Data source management
    ├── source_add.html             # Add source form
    ├── runs.html                   # Pipeline run history
    ├── dev_tools.html              # Developer tools
    └── components/
        └── type_cards.html         # Reusable type cards
```

---

## 🗄️ Database Schema

### Tables (8 total)

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `sources` | Data source configurations | id, name, type, config, enabled |
| `assignments` | Extracted homework data | id, title, description, due_date, instructor, section, week_number |
| `sync_logs` | Sync operation history | source_id, status, assignments_found, errors |
| `pipeline_runs` | Pipeline execution tracking | source_id, status, started_at, completed_at |
| `pipeline_steps` | Individual step tracking | run_id, step_name, llm_prompt, llm_response, inferences |
| `field_transformations` | Field change tracking | step_id, change_type, field_name, old_value, new_value |
| `ai_questions` | AI-generated questions | source_id, question_type, question_text, status, user_answer |
| `source_learnings` | Learned extraction rules | source_id, learning_type, pattern, confidence |

---

## 🔄 Pipeline Flow

```
┌─────────┐    ┌──────────┐    ┌─────────┐    ┌───────────┐    ┌───────┐
│ SCRAPE  │───▶│ DISCOVER │───▶│ EXTRACT │───▶│ NORMALIZE │───▶│ STORE │
└─────────┘    └──────────┘    └─────────┘    └───────────┘    └───────┘
     │              │               │               │              │
     ▼              ▼               ▼               ▼              ▼
  raw_data       schema        extracted       normalized      database
```

### Global State Variable

```python
# app.py line 859-865
pipeline_state = {
    "raw_data": None,      # From scrape step
    "schema": None,        # From discover step  
    "extracted": None,     # From extract step
    "normalized": None,    # From normalize step
    "inferences": []       # AI decisions tracking
}
```

---

## 🤖 AI PROMPTS (4 Total)

### PROMPT 1: Link Analysis (Scrape Step)
**Location:** `app.py` lines 929-944  
**Model:** `gpt-4o-mini`  
**Purpose:** Identify which links contain homework pages

```python
ai_prompt = f"""Analyze this course webpage and identify which linked pages contain homework/assignment information.

PAGE CONTENT (excerpt):
{main_text[:3000]}

LINKS FOUND ON PAGE:
{json.dumps(links_sample, indent=2)}

Return JSON with the links that likely contain homework assignments. For each, try to identify the instructor and section number if visible in the URL or text:
{{
    "homework_pages": [
        {{"url": "...", "text": "...", "instructor": "name or empty", "section": "number or empty", "reason": "why this is a homework page"}}
    ],
    "page_type": "syllabus/course_page/wiki",
    "observations": "what you notice about this course structure"
}}"""
```

### PROMPT 2: Schema Discovery (Discover Step)
**Location:** `app.py` lines 1119-1146  
**Model:** `gpt-4o-mini`  
**Purpose:** Discover course structure and fields to extract

```python
prompt = f"""You are analyzing a course website. Look at the content and DISCOVER:
1. What type of course is this?
2. How many weeks of content are there?
3. What sections/instructors are teaching?
4. What fields should we extract from homework pages?

MAIN PAGE CONTENT:
{main_text}

LINKED HOMEWORK PAGES WE FOUND:
{sections_json}

SAMPLE HOMEWORK PAGE CONTENT:
{sections_summary[:4000]}

Based on your analysis, return JSON with your discoveries:
{{
    "course_name": "discovered course name",
    "course_type": "type of course",
    "total_weeks": <number you discovered>,
    "sections": <list of sections you found>,
    "homework_structure": {{
        "weeks_per_section": <number>,
        "fields_to_extract": ["list of fields you see in the homework"]
    }},
    "observations": "your observations about the structure",
    "extraction_strategy": "how to best extract the data"
}}"""
```

### PROMPT 3: Assignment Extraction (Extract Step)
**Location:** `app.py` lines 1215-1246  
**Model:** `gpt-4o-mini`  
**Purpose:** Extract all homework assignments from section pages

```python
prompt = f"""Extract ALL homework assignments from this ITP course section page.
This is Section {section["section"]} taught by {section["instructor"]}.

The page contains homework for MULTIPLE WEEKS (typically 7 weeks).
Extract EVERY week's homework as a separate assignment.

PAGE CONTENT:
{section["text"][:8000]}

Return JSON with assignments for ALL weeks found:
{{
    "assignments": [
        {{
            "title": "Week 1: Introduction and Drawing",
            "description": "Create a self-portrait using 2D primitives...",
            "week_number": 1,
            "instructor": "{section["instructor"]}",
            "section": "{section["section"]}",
            "resources": ["p5 Editor link", "Reference link"],
            "due_info": "due 24 hours before next class" or null
        }},
        ...
    ],
    "extraction_notes": [
        {{"field": "week_number", "original": "Week 1", "extracted": 1, "confidence": 0.98}}
    ]
}}

IMPORTANT: Extract ALL weeks (1-7) if present. Each week should be a separate assignment."""
```

### PROMPT 4: Schema Chat (AI Chat)
**Location:** `app.py` lines 1733-1767  
**Model:** `gpt-4o-mini`  
**Purpose:** Interactive schema refinement chat

```python
system_prompt = """You are an AI assistant helping to refine data extraction schemas.
You help users:
1. Understand how data is being extracted
2. Modify field mappings and data transformations
3. Add new extraction rules
4. Improve date parsing and formatting

When the user asks to make a change, respond with:
1. Confirmation of what you understood
2. What action you'll take
3. Any clarifying questions if needed

Be concise and helpful. If creating a new learning/rule, describe it clearly."""
```

---

## 📍 ROUTES (37 Total)

### Page Routes (10)
| Route | Function | Template | Purpose |
|-------|----------|----------|---------|
| `/` | `dashboard()` | dashboard.html | Main dashboard |
| `/sources` | `sources_list()` | sources.html | List data sources |
| `/sources/add` | `sources_add_form()` | source_add.html | Add source form |
| `/assignments` | `assignments_list()` | assignments.html | List assignments with filters |
| `/assignments/<id>` | `assignment_detail()` | assignment_detail.html | Single assignment |
| `/calendar` | `calendar_view()` | calendar.html | Calendar view |
| `/pipeline` | `pipeline_view()` | pipeline.html | Pipeline state view |
| `/runs` | `runs_list()` | runs.html | Pipeline run history |
| `/dev` | `dev_tools_page()` | dev_tools.html | Developer tools |
| `/health` | `health_check()` | JSON | Health check |

### API Routes (27)
| Route | Method | Function | Purpose |
|-------|--------|----------|---------|
| `/api/sources` | POST | `sources_add()` | Add new source |
| `/api/sources/<id>` | DELETE | `sources_delete()` | Delete source |
| `/api/sources/check-duplicate` | POST | `sources_check_duplicate()` | Check for duplicates |
| `/api/sources/cleanup-duplicates` | POST | `sources_cleanup_duplicates()` | Remove duplicates |
| `/sources/<id>/sync` | POST | `sources_sync()` | Sync single source |
| `/api/assignments` | GET | `api_assignments()` | Get all assignments |
| `/api/sync/<id>` | POST | `api_sync_source()` | Sync source via API |
| `/api/sync/all` | POST | `api_sync_all()` | Sync all sources |
| `/api/pipeline/<step>` | POST | `api_pipeline_step()` | Run pipeline step |
| `/api/pipeline/state` | GET | `api_get_pipeline_state()` | Get pipeline state |
| `/api/runs` | GET | `api_get_runs()` | Get pipeline runs |
| `/api/runs/<id>` | GET | `api_get_run()` | Get single run |
| `/api/runs/<id>/steps/<step>` | GET | `api_get_step()` | Get step details |
| `/api/runs/<id>/diff/<step>` | GET | `api_get_step_diff()` | Get step diff |
| `/api/questions/pending` | GET | `api_get_pending_questions()` | Get pending questions |
| `/api/questions/source/<id>` | GET | `api_get_source_questions()` | Get source questions |
| `/api/questions/<id>/answer` | POST | `api_answer_question()` | Answer question |
| `/api/questions/count` | GET | `api_question_count()` | Count pending questions |
| `/api/learnings/<id>` | GET | `api_get_learnings()` | Get source learnings |
| `/api/learnings/<id>` | DELETE | `api_delete_learning()` | Delete learning |
| `/api/learnings/all` | GET | `api_get_all_learnings()` | Get all learnings |
| `/api/ai/schema-chat` | POST | `api_schema_chat()` | AI chat endpoint |
| `/api/status` | GET | `api_status()` | System status |
| `/api/dev/clear-all` | POST | `dev_clear_all()` | Clear all data |
| `/api/dev/clear-runs` | POST | `dev_clear_runs()` | Clear runs only |
| `/api/dev/clear-assignments` | POST | `dev_clear_assignments()` | Clear assignments |
| `/api/dev/reset-demo` | POST | `dev_reset_demo()` | Reset to demo state |
| `/calendar/export.ics` | GET | `calendar_export()` | Export ICS file |

---

## 🔧 HELPER FUNCTIONS (app.py)

| Function | Line | Purpose |
|----------|------|---------|
| `get_db()` | 52-60 | Context manager for DB connection |
| `get_db_connection()` | 63-67 | Legacy DB connection (prefer get_db) |
| `init_db()` | 70-211 | Initialize database schema |
| `create_run()` | 222-232 | Create pipeline run record |
| `update_run()` | 235-265 | Update pipeline run |
| `create_step()` | 268-277 | Create pipeline step record |
| `update_step()` | 280-355 | Update pipeline step |
| `store_transformation()` | 358-370 | Store field transformation |
| `_store_assignment()` | 616-639 | Store single assignment |
| `detect_and_create_learning()` | 1797-1822 | Create learning from chat |
| `create_chat_learning()` | 1825-1865 | Insert chat-created learning |

---

## 📦 UTILITY MODULES

### utils/diff_generator.py
| Function | Purpose |
|----------|---------|
| `generate_diff(before, after)` | Compare two JSON objects |
| `detect_ai_inferences(changes, inferences)` | Mark AI-inferred fields |
| `format_value_for_display(value, max_length)` | Format value for UI |

### utils/question_generator.py
| Class/Function | Purpose |
|----------------|---------|
| `QuestionGenerator` | Generate questions for ambiguities |
| `generate_questions_for_run()` | Convenience function for pipeline |

### utils/learning_applier.py
| Class/Function | Purpose |
|----------------|---------|
| `LearningApplier` | Apply learned patterns to extraction |
| `create_learning_from_answer()` | Create learning from user answer |

---

## 🌐 JAVASCRIPT MODULES

### socket-handler.js
| Function | Purpose |
|----------|---------|
| `appendToLog(message, type)` | Add message to live log |
| `formatTime(isoString)` | Format timestamp |
| `getNextStep(currentStep)` | Get next pipeline step |
| `runPipelineStep(step, source)` | Execute pipeline step via API |

### Socket.IO Events Handled:
- `connect` / `disconnect` / `connect_error`
- `step_started` / `step_progress` / `step_completed`
- `pipeline_started` / `pipeline_completed`

---

## ⚠️ IDENTIFIED ISSUES

### 1. JSON Bug in Discover Step
**Location:** `app.py` line 1107  
**Issue:** Building sections_list may fail if section data is malformed
```python
sections_list = [{"section": s['section'], "instructor": s['instructor']} for s in sections]
```
**Fix:** Add defensive checks for missing keys

### 2. Potential Variable Reference Error
**Location:** `app.py` lines 1032-1038  
**Issue:** `ai_decision` may not exist if AI call fails before assignment
```python
try:
    ai_obs = ai_decision.get("observations", "")
except:
    pass
```
**Status:** Has try/except but could be cleaner

### 3. Unused Adapter System
**Issue:** The `AdapterRegistry` and adapter classes exist but pipeline uses inline scraping
**Files:** `adapters/github_adapter.py`, `adapters/brightspace_adapter.py`
**Status:** Partially orphaned - only used by `/sources/<id>/sync` route, not main pipeline

### 4. Duplicate Database Functions
**Issue:** Both `get_db()` and `get_db_connection()` exist
**Recommendation:** Remove `get_db_connection()`, use `get_db()` everywhere

### 5. Missing Error Handling in Extract Step
**Location:** `app.py` line 1279-1280
**Issue:** Failed section extraction only logs, doesn't aggregate errors
```python
except Exception as e:
    logger.error(f"Failed to extract from section {section['section']}: {e}")
```

---

## 🔍 POTENTIAL DEAD CODE

| Location | Code | Status |
|----------|------|--------|
| `app.py:63-67` | `get_db_connection()` | Legacy, marked for removal |
| `adapters/github_adapter.py` | Full file | Only used by sync route, not main pipeline |
| `adapters/brightspace_adapter.py` | Full file | Placeholder, not implemented |
| `app.py:1425-1428` | `pipeline_view()` | Template `pipeline.html` may not exist |

---

## 📊 DATA FLOW SUMMARY

```
1. USER clicks "Run Pipeline" on Dashboard
   ↓
2. JavaScript calls runPipelineStep('scrape', 'github')
   ↓
3. POST /api/pipeline/scrape
   ↓
4. SCRAPE STEP:
   - Fetch main GitHub page
   - AI analyzes links (PROMPT 1)
   - Scrape identified homework pages
   - Store in pipeline_state["raw_data"]
   ↓
5. POST /api/pipeline/discover  
   ↓
6. DISCOVER STEP:
   - Analyze scraped content
   - AI discovers schema (PROMPT 2)
   - Store in pipeline_state["schema"]
   ↓
7. POST /api/pipeline/extract
   ↓
8. EXTRACT STEP:
   - Loop through each section
   - AI extracts assignments (PROMPT 3)
   - Generate questions for uncertainties
   - Store in pipeline_state["extracted"]
   ↓
9. POST /api/pipeline/normalize
   ↓
10. NORMALIZE STEP:
    - Transform to unified schema
    - Generate unique IDs
    - Store in pipeline_state["normalized"]
    ↓
11. POST /api/pipeline/store
    ↓
12. STORE STEP:
    - Insert into SQLite database
    - Return success count
```

---

## 🎯 RECOMMENDED FIXES

1. **Remove `get_db_connection()`** - Use `get_db()` context manager everywhere
2. **Add defensive checks** in discover step for missing section data
3. **Consolidate adapter system** - Either use adapters fully or remove them
4. **Add proper error aggregation** in extract step
5. **Create missing `pipeline.html`** template or remove route
6. **Add input validation** for all API endpoints
7. **Add rate limiting** for AI API calls

---

## 📝 VERSION HISTORY

| Date | Change |
|------|--------|
| 2025-11-30 | Initial documentation created |
| 2025-11-30 | Added AI-driven link analysis to scrape step |
| 2025-11-30 | Added section filter to assignments page |
| 2025-11-30 | Redesigned calendar with week/instructor views |
