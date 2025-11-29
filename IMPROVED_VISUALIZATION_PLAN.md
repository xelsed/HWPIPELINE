# Improved Visualization Plan: Universal AI Homework Aggregator
**Date:** November 29, 2025  
**Vision:** Prove that AI can ingest homework from ANY platform (GitHub, Brightspace, Notion, etc.), discover structure, infer due dates, and normalize everything into a unified schema.

---

## 🎯 Core Innovation to Showcase

**The Key Differentiator:**
Most scrapers are hardcoded for one platform. Your pipeline uses **AI to dynamically discover** what each platform's data looks like, then normalizes it universally.

### What We Need to Visualize:

1. **Multi-Source Parallel Processing**
   - Multiple sources running simultaneously
   - Each source has its own AI discovery phase
   - All converge into one unified schema

2. **AI Inference "Thinking"**
   - Show the AI discovering: "This looks like a GitHub wiki with 7 weeks"
   - Show the AI inferring: "Assignment mentions 'next class' → due_date = Sept 15"
   - Show confidence scores where possible

3. **Schema Discovery → Extraction → Normalization**
   - Phase 1: AI looks at raw data → creates source-specific schema
   - Phase 2: AI extracts using that schema
   - Phase 3: Normalizer converts to UnifiedAssignment

4. **Source Agnostic Architecture**
   - Easy to add new adapters
   - Each adapter follows same pattern
   - Visualization works for any source

---

## 🏗️ Enhanced Architecture

### Current State
```
[Single Source] → [AI Process] → [Normalize] → [Store]
```

### New State (Multi-Source)
```
┌─────────────┐
│   GitHub    │─────┐
│   (n repos) │     │
└─────────────┘     │
                    ├──→ [AI Discovery] → [AI Extract] → [Normalize] ──┐
┌─────────────┐     │                                                    │
│ Brightspace │─────┤                                                    ├→ [Store] → [ICS]
│  (n courses)│     │                                                    │
└─────────────┘     │                                                    │
                    ├──→ [AI Discovery] → [AI Extract] → [Normalize] ──┘
┌─────────────┐     │
│   Notion    │─────┘
│  (n pages)  │
└─────────────┘
```

Each source runs through the same 4-stage pipeline independently, then all merge.

---

## 📊 Dashboard Redesign

### Layout: 3-Panel Design

```
┌────────────────────────────────────────────────────────────────┐
│ HEADER: Homework Pipeline Console                              │
│ [+ Add Source] [Run All] [Settings]                           │
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│ LEFT PANEL (30%)         │ MIDDLE PANEL (50%)  │ RIGHT (20%)  │
│ ─────────────────────────┼─────────────────────┼──────────────│
│                          │                     │              │
│ ACTIVE SOURCES           │  PIPELINE FLOW      │  LIVE LOG    │
│                          │                     │              │
│ ✓ GitHub ITP             │  ┌───────────────┐ │ [09:30:12]   │
│   12 assignments         │  │  Scrape       │ │ Starting...  │
│   Last: 2m ago           │  │  GitHub       │ │              │
│                          │  │  ✓ Complete   │ │ [09:30:15]   │
│ ⏳ Brightspace NYU       │  └───────┬───────┘ │ Found 45     │
│   Running...             │          │         │ links        │
│   3/7 courses            │          ▼         │              │
│                          │  ┌───────────────┐ │ [09:30:18]   │
│ ⊗ Notion                 │  │ AI Discovery  │ │ Running AI   │
│   Not configured         │  │  ⏳ Running   │ │ discovery... │
│                          │  └───────┬───────┘ │              │
│ [+ Add Source]           │          │         │ [09:30:21]   │
│                          │          ▼         │ Discovered   │
│ RECENT RUNS              │  ┌───────────────┐ │ schema:      │
│ • Run #42 (2m ago)       │  │ AI Extract    │ │ - 2 profs    │
│ • Run #41 (1h ago)       │  │  ⊗ Pending    │ │ - 7 weeks    │
│ • Run #40 (3h ago)       │  └───────┬───────┘ │              │
│                          │          │         │ [scrolls]    │
│ STATS                    │          ▼         │              │
│ Total: 847 assignments   │  ┌───────────────┐ │              │
│ This week: 23            │  │  Normalize    │ │              │
│ Sources: 3 active        │  │  ⊗ Pending    │ │              │
│                          │  └───────┬───────┘ │              │
│                          │          │         │              │
│                          │          ▼         │              │
│                          │  ┌───────────────┐ │              │
│                          │  │   Store DB    │ │              │
│                          │  │  ⊗ Pending    │ │              │
│                          │  └───────────────┘ │              │
│                          │                     │              │
│                          │  [Click stage to    │              │
│                          │   inspect data]     │              │
└──────────────────────────┴─────────────────────┴──────────────┘
```

---

## 🔍 Key Visualization Components

### 1. Multi-Source Card (Left Panel)

Each active source gets a card:

```html
┌─────────────────────────────────────┐
│ GitHub: ICM-2025-Code               │
│ ───────────────────────────────────│
│ Status: ✓ Synced 2 minutes ago     │
│ Assignments: 12 found              │
│ Last run: #42 (success)            │
│                                     │
│ AI Insights:                        │
│ • Discovered: 2 instructors         │
│ • Discovered: 7 weeks               │
│ • Inferred: 10 due dates            │
│                                     │
│ [View Data] [Sync Now] [Configure] │
└─────────────────────────────────────┘
```

**Key features:**
- Shows AI discoveries as badges
- Each source is independent
- Can run sources in parallel or sequentially

### 2. Pipeline Flow Visualization (Middle Panel)

**Option A: Vertical Flow (Simpler)**
```
     GitHub          Brightspace        Notion
        │                 │                │
        ▼                 ▼                ▼
   ┌────────┐        ┌────────┐      ┌────────┐
   │ Scrape │        │ Scrape │      │ Scrape │
   └────┬───┘        └────┬───┘      └────┬───┘
        │                 │                │
        ▼                 ▼                ▼
   ┌────────┐        ┌────────┐      ┌────────┐
   │ AI     │        │ AI     │      │ AI     │
   │Discover│        │Discover│      │Discover│
   └────┬───┘        └────┬───┘      └────┬───┘
        │                 │                │
        ▼                 ▼                ▼
   ┌────────┐        ┌────────┐      ┌────────┐
   │ AI     │        │ AI     │      │ AI     │
   │Extract │        │Extract │      │Extract │
   └────┬───┘        └────┬───┘      └────┬───┘
        │                 │                │
        └─────────────────┴────────────────┘
                         │
                         ▼
                  ┌────────────┐
                  │ Normalize  │
                  │ (Unified)  │
                  └──────┬─────┘
                         │
                         ▼
                  ┌────────────┐
                  │  Database  │
                  │    + ICS   │
                  └────────────┘
```

**Option B: Horizontal Flow with Merge**
```
GitHub ──→ [Discover] ──→ [Extract] ──┐
                                       │
Brightspace ──→ [Discover] ──→ [Extract] ──→ [Normalize] ──→ [Store]
                                       │
Notion ──→ [Discover] ──→ [Extract] ──┘
```

I recommend **Option A** because it's clearer that each source goes through identical AI stages before merging.

### 3. Stage Inspector (Click Any Box)

When you click a pipeline stage, a drawer slides in from the right:

```
┌────────────────────────────────────────────────────────┐
│ AI Discovery: GitHub ICM-2025-Code                     │
│ ────────────────────────────────────────────────────── │
│                                                         │
│ Status: ✓ Complete (3.2s)                             │
│ Model: gpt-4o-mini                                     │
│ Tokens: 1,245 in / 487 out                            │
│ Cost: $0.0023                                          │
│                                                         │
│ ────── INPUT (Click to expand) ──────                  │
│ Raw scraped text: "Introduction to Computational...   │
│ [Expand full text (125KB)]                            │
│                                                         │
│ ────── AI PROMPT USED ──────                           │
│ Analyze this course page and discover its structure.  │
│ ...                                                     │
│ [View full prompt]                                     │
│                                                         │
│ ────── AI RESPONSE ──────                              │
│ {                                                      │
│   "page_type": "syllabus",                            │
│   "instructors": ["Mimi", "Shawn"],                   │
│   "sections": ["01", "02", "03"],                     │
│   "weeks": 7,                                         │
│   "homework_fields": ["title", "description", ...]   │
│ }                                                      │
│ [Copy JSON] [Download]                                │
│                                                         │
│ ────── KEY INSIGHTS ──────                             │
│ • Confidence: High (model found clear structure)      │
│ • Discovered 2 instructors                            │
│ • Identified 7-week course                            │
│ • Found standard homework fields                      │
│                                                         │
│ [Close]                                                │
└────────────────────────────────────────────────────────┘
```

### 4. AI Inference Highlights

For the **Extract** stage, emphasize inference:

```
┌────────────────────────────────────────────────────────┐
│ AI Extraction: GitHub ICM-2025-Code                    │
│ ────────────────────────────────────────────────────── │
│                                                         │
│ Extracted: 12 assignments                              │
│                                                         │
│ ────── INFERENCE EXAMPLES ──────                       │
│                                                         │
│ Assignment: "Self-Portrait"                            │
│ • Due date mentioned: "before next class"             │
│ • AI inferred: September 15, 2025                     │
│ • Confidence: Medium (context-based)                  │
│ • Context: "Week 1 meets Sept 8, next class Sept 15" │
│                                                         │
│ Assignment: "Generative Art"                           │
│ • Due date mentioned: "Week 3"                        │
│ • AI inferred: September 22, 2025                     │
│ • Confidence: High (explicit week mapping)            │
│                                                         │
│ Assignment: "Final Project"                            │
│ • Due date mentioned: "end of semester"               │
│ • AI inferred: December 15, 2025                      │
│ • Confidence: Low (estimated from semester end)       │
│                                                         │
│ [View all 12 assignments]                             │
└────────────────────────────────────────────────────────┘
```

This shows the **magic**: AI understanding context and inferring dates.

### 5. Normalization Diff View

Show before/after for normalization:

```
┌────────────────────────────────────────────────────────┐
│ Normalization: Assignment "Self-Portrait"              │
│ ────────────────────────────────────────────────────── │
│                                                         │
│ SOURCE FORMAT (GitHub)   │  UNIFIED FORMAT             │
│ ─────────────────────────┼─────────────────────────────│
│ {                        │ {                           │
│   "title": "Self...",    │   "id": "github_icm_...",  │
│   "text": "Create...",   │   "title": "Self...",      │
│   "due": "next class",   │   "description": "...",    │
│   "week": 1,             │   "due_date": "2025-09-15",│
│   "prof": "Mimi",        │   "week_number": 1,        │
│   "readings": [...]      │   "instructor": "Mimi",    │
│ }                        │   "course_id": "ICM-...",  │
│                          │   "source_type": "github", │
│                          │   "readings": [...],       │
│                          │   "created_at": "...",     │
│                          │   "updated_at": "..."      │
│                          │ }                           │
│                          │                             │
│ Changes:                                               │
│ + Added: id, course_id, source_type, timestamps       │
│ ✓ Normalized: due → due_date (inferred date)         │
│ ✓ Normalized: prof → instructor                       │
│ ✓ Normalized: week → week_number                      │
└────────────────────────────────────────────────────────┘
```

---

## 🚀 Implementation Plan

### Phase 1: Multi-Source Foundation (2 days)

**Files to modify:**

1. **`console/app.py`**
   - Add `pipeline_runs` table with `source_type`, `source_name`, `source_url`
   - Add `pipeline_steps` table with per-step data
   - Update `/api/pipeline/<step>` to accept `source_type` parameter
   - Create `/api/runs/<run_id>` to get full run details

2. **`console/adapters/base.py`**
   - Add `get_confidence_score()` method to adapters
   - Add `get_ai_insights()` method returning discoveries
   - Enhance `SyncResult` with `ai_insights`, `inferences`

3. **`console/templates/dashboard.html`**
   - Replace single-tier view with 3-panel layout
   - Left panel: source cards (from `sources` table)
   - Middle panel: vertical flow diagram
   - Right panel: live log

**New files:**

4. **`console/templates/components/source_card.html`**
   - Reusable component for each source
   - Shows status, last sync, AI insights

5. **`console/templates/components/stage_inspector.html`**
   - Drawer that slides in when stage clicked
   - Shows input/output/AI details

### Phase 2: Real-Time Updates (1 day)

6. **Add `flask-socketio`**
   - Install: `pip install flask-socketio`
   - Emit events: `pipeline_started`, `step_update`, `pipeline_complete`

7. **Update `dashboard.html`**
   - Add Socket.IO client
   - Listen for events and update stage colors
   - Append to live log

8. **Update `/api/pipeline/<step>`**
   - Emit `step_update` after each step completes
   - Include: step name, status, duration, summary metrics

### Phase 3: AI Inference Visualization (1 day)

9. **Enhance AI calls to track confidence**
   - Modify prompt to ask AI for confidence scores
   - Store in `llm_metadata` JSON field

10. **Create inference explanation system**
    - For due dates, store:
      - `mentioned_text`: "next class"
      - `inferred_date`: "2025-09-15"
      - `confidence`: "medium"
      - `reasoning`: "Week 1 meets Sept 8, next class Sept 15"

11. **Add inference view to stage inspector**
    - Show list of inferences made
    - Highlight low-confidence ones

### Phase 4: Normalization Diff (1 day)

12. **Add diff generation**
    - Store `before_normalize` and `after_normalize` snapshots
    - Generate diff using Python's `difflib`
    - Highlight added/removed/changed fields

13. **Add diff view to normalization inspector**
    - Side-by-side comparison
    - Color coding: green = added, red = removed, yellow = changed

### Phase 5: Source Management UI (1 day)

14. **Update `/sources` page**
    - Grid of source cards instead of table
    - Each card shows:
      - Source type icon (GitHub, Brightspace, Notion)
      - Last sync status
      - Quick stats
      - Config button

15. **Add source wizard**
    - Modal for adding new source
    - Step 1: Choose type (GitHub, Brightspace, Manual)
    - Step 2: Configure (URL, credentials, etc.)
    - Step 3: Test connection
    - Step 4: First sync

---

## 🎨 Visual Design Principles

### 1. Source Type Branding
Each source type has consistent visual identity:
- **GitHub**: Gray/black, Octocat icon
- **Brightspace**: Orange, book icon
- **Notion**: Black, Notion logo
- **Manual**: Purple, pencil icon

### 2. Status Colors
- ⚪ Gray: Not started / Idle
- 🟡 Yellow: Running / In progress
- 🟢 Green: Success / Complete
- 🔴 Red: Error / Failed
- 🔵 Blue: AI inference (special highlight)

### 3. Animation
- **Running stage**: Pulsing glow
- **Data flowing**: Animated dashed line between stages
- **New log entry**: Fade in from right
- **Stage clicked**: Drawer slides in smoothly

### 4. Information Density
- **High-level view**: Simple icons + status
- **Click to expand**: Full details in drawer
- **Progressive disclosure**: Don't show everything at once

---

## 📝 Example User Flow

### Scenario: User adds Brightspace, sees AI discovery

1. **User clicks "+ Add Source"**
   - Modal opens
   - Chooses "Brightspace (NYU)"

2. **User enters config**
   - CSV file path (for now) or API credentials (future)
   - Clicks "Test Connection"
   - ✓ Success

3. **User clicks "Sync Now"**
   - New run starts, appears in left panel
   - Source card shows: ⏳ Running...
   - Pipeline flow activates:
     - Scrape box turns yellow
     - Live log shows: "[09:45:12] Starting Brightspace scrape..."

4. **Scrape completes**
   - Scrape box turns green ✓
   - AI Discovery box turns yellow ⏳
   - Live log shows: "[09:45:15] Found 7 courses, 84 assignments"
   - Live log shows: "[09:45:16] Running AI schema discovery..."

5. **User clicks "AI Discovery" box**
   - Drawer slides in from right
   - Shows:
     - Prompt used
     - AI response JSON
     - Key insights: "Discovered 3 instructors, 12 weeks, standard LMS format"
     - Confidence: High

6. **AI Extract completes**
   - Extract box turns green ✓
   - Normalize box turns yellow ⏳
   - User clicks "AI Extract" box
   - Sees inference examples:
     - "Assignment 1: Due date mentioned 'Sept 15' → inferred 2025-09-15"
     - "Assignment 2: Due date mentioned 'end of week 3' → inferred 2025-09-22"

7. **Normalize completes**
   - Normalize box turns green ✓
   - Store box turns yellow ⏳
   - User clicks "Normalize" box
   - Sees diff view:
     - Before: Brightspace format
     - After: UnifiedAssignment format
     - Highlights: "Added 5 fields, normalized 8 field names"

8. **Store completes**
   - Store box turns green ✓
   - Source card updates: "✓ Synced just now, 84 assignments"
   - Notification: "Successfully synced Brightspace: 84 new assignments"

---

## 🔬 Proving the Generic Concept

### How the UI Shows This Is Not Hardcoded:

1. **Different sources, same pipeline**
   - All sources flow through identical stages
   - Each shows its own AI discoveries
   - UI doesn't have source-specific logic

2. **AI insights are source-specific**
   - GitHub: "Discovered 2 instructors from wiki headers"
   - Brightspace: "Discovered 3 instructors from LMS metadata"
   - Notion: "Discovered 1 instructor from page author"

3. **Normalization is universal**
   - Diff view shows different input formats
   - All become same UnifiedAssignment output
   - Proves the adapter pattern works

4. **Easy to add sources**
   - "Add Source" wizard is generic
   - Just need: adapter type, config, test connection
   - No UI changes needed for new sources

---

## 📊 Metrics to Track & Display

### Per Source:
- Assignments found
- AI tokens used
- Average confidence score
- Inference success rate
- Sync duration
- Last sync time

### Overall:
- Total assignments across all sources
- Total sources active
- Total tokens used (cost tracking)
- Successful syncs vs failures
- Most active source

### Per Run:
- Duration per stage
- AI calls made
- Inferences performed
- Normalizations applied
- Errors encountered

---

## 🎯 Success Criteria

After implementation, a user should be able to:

1. ✅ Add GitHub, Brightspace, and Manual sources
2. ✅ See all three running in parallel
3. ✅ Click any stage and see:
   - Raw input data
   - AI prompt used
   - AI response
   - Inferences made
   - Normalized output
4. ✅ Understand how AI discovered structure for each source
5. ✅ See how AI inferred due dates from context
6. ✅ Export unified calendar with all sources merged

---

## 🔮 Future Enhancements

### After Core Implementation:

1. **React Flow visual editor** (Level B from previous plan)
2. **LangSmith integration** for deep AI tracing
3. **Confidence tuning**: Let user set minimum confidence thresholds
4. **Manual override**: If AI inference wrong, user can correct
5. **Learning system**: Track which inferences users correct, improve prompts
6. **Notion adapter**: Build full Notion API integration
7. **Canvas LMS adapter**: Add another university LMS
8. **Google Classroom adapter**: Expand to K-12 platforms

---

## 📋 File Changes Summary

### New Files:
- `console/templates/components/source_card.html`
- `console/templates/components/stage_inspector.html`
- `console/static/css/pipeline.css` (visual styling)
- `console/static/js/pipeline-flow.js` (flow diagram logic)
- `console/static/js/socket-handler.js` (real-time updates)

### Modified Files:
- `console/app.py` (multi-source support, run tracking, Socket.IO)
- `console/adapters/base.py` (confidence, insights, enhanced results)
- `console/adapters/github_adapter.py` (add confidence tracking)
- `console/adapters/brightspace_adapter.py` (add confidence tracking)
- `console/templates/dashboard.html` (3-panel layout)
- `console/templates/sources.html` (source management UI)
- `console/requirements.txt` (add flask-socketio, python-difflib)

### Database Changes:
- Add `pipeline_runs` table
- Add `pipeline_steps` table
- Enhance `sync_logs` with AI metadata

---

## ⏱️ Estimated Timeline

| Phase | Work | Time |
|-------|------|------|
| Phase 1 | Multi-source foundation | 2 days |
| Phase 2 | Real-time updates | 1 day |
| Phase 3 | AI inference viz | 1 day |
| Phase 4 | Normalization diff | 1 day |
| Phase 5 | Source management | 1 day |
| **Total** | | **6 days** |

---

## ✅ Next Steps

Once you approve this plan, I'll:

1. Start with **Phase 1** (multi-source foundation)
2. Update database schema
3. Modify `app.py` to support multiple sources
4. Create the 3-panel dashboard layout
5. Show you a working prototype

**Ready to proceed?** Let me know if you want me to:
- Adjust any part of the plan
- Start implementation
- Create mockups first
- Anything else

---

**Plan Status:** ✅ Complete, awaiting approval  
**Vision:** Generic AI homework aggregator that works with any platform  
**Key Innovation:** Visualize AI inference and universal normalization
