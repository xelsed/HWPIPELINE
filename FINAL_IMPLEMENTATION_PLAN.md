# Final Implementation Plan: AI Homework Pipeline with Visual Data Transformation
**Date:** November 29, 2025  
**Status:** Ready for Implementation

---

## 🎯 Vision Summary

Build a **visual, interactive console** that proves AI can:
1. **Ingest from ANY source** (GitHub, Brightspace, Notion, etc.)
2. **Discover structure** dynamically (no hardcoding)
3. **Infer context** (due dates from "next class", etc.)
4. **Normalize everything** into a unified schema
5. **Show the transformation graphically** in real-time

---

## 🏗️ Complete System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    CONSOLE FRONTEND                          │
│  ┌────────────┬───────────────────────┬─────────────────┐   │
│  │ Sources    │ Animated Pipeline     │ Live Log        │   │
│  │ (30%)      │ Flow (50%)            │ (20%)           │   │
│  └────────────┴───────────────────────┴─────────────────┘   │
│                                                               │
│  When click stage → Inspector Drawer (JSON Diff + Tree)     │
└──────────────────────────────────────────────────────────────┘
                          ↕ Socket.IO (Real-time)
┌──────────────────────────────────────────────────────────────┐
│                    FLASK BACKEND                             │
│  • Multi-source orchestration                               │
│  • Pipeline run tracking (runs + steps tables)              │
│  • AI call management (prompts, responses, tokens)          │
│  • Real-time event emission                                 │
└──────────────────────────────────────────────────────────────┘
                          ↕
┌──────────────────────────────────────────────────────────────┐
│                    ADAPTER LAYER                             │
│  • GitHubITPAdapter → UnifiedAssignment                     │
│  • BrightspaceAdapter → UnifiedAssignment                   │
│  • NotionAdapter → UnifiedAssignment                        │
│  • ManualAdapter → UnifiedAssignment                        │
└──────────────────────────────────────────────────────────────┘
                          ↕
┌──────────────────────────────────────────────────────────────┐
│                    DATA LAYER                                │
│  • SQLite (local dev)                                       │
│  • Cloudflare D1 (production)                              │
│  • ICS export                                               │
└──────────────────────────────────────────────────────────────┘
```

---

## 📋 Complete Feature List

### Core Features (Must-Have)
- ✅ Multi-source parallel processing
- ✅ AI schema discovery
- ✅ AI data extraction with inference
- ✅ Universal normalization
- ✅ Real-time status updates
- ✅ Animated data flow visualization
- ✅ JSON diff viewer (before/after)
- ✅ Stage inspector with AI details
- ✅ Run history tracking
- ✅ ICS calendar export

### Enhanced Features (Should-Have)
- ✅ Live log streaming
- ✅ Token usage tracking
- ✅ Confidence scores for inferences
- ✅ Data type transformation cards
- ✅ Interactive JSON tree viewer
- ✅ Error handling & retry
- ✅ Source management wizard

### Advanced Features (Nice-to-Have)
- ⭐ Sankey diagram for analytics
- ⭐ React Flow visual editor
- ⭐ LangSmith integration
- ⭐ Manual inference correction
- ⭐ Learning from corrections

---

## 🗂️ Database Schema Updates

### New Tables

```sql
-- Track each pipeline run
CREATE TABLE pipeline_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER,
    source_type TEXT NOT NULL,  -- github, brightspace, manual
    source_name TEXT NOT NULL,
    source_url TEXT,
    status TEXT DEFAULT 'running',  -- running, success, error, partial
    started_at TEXT DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT,
    duration_ms INTEGER,
    assignments_found INTEGER DEFAULT 0,
    assignments_stored INTEGER DEFAULT 0,
    errors TEXT,  -- JSON array of errors
    FOREIGN KEY (source_id) REFERENCES sources(id)
);

-- Track each step within a run
CREATE TABLE pipeline_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    step_name TEXT NOT NULL,  -- scrape, discover, extract, normalize, store
    status TEXT DEFAULT 'pending',  -- pending, running, success, error
    started_at TEXT,
    completed_at TEXT,
    duration_ms INTEGER,
    
    -- Data snapshots
    input_snapshot TEXT,   -- JSON of input data (truncated)
    output_snapshot TEXT,  -- JSON of output data (truncated)
    input_size INTEGER,    -- bytes
    output_size INTEGER,   -- bytes
    
    -- AI-specific metadata
    llm_model TEXT,
    llm_prompt TEXT,       -- Full prompt sent
    llm_response TEXT,     -- Full response received
    llm_tokens_in INTEGER,
    llm_tokens_out INTEGER,
    llm_cost REAL,
    
    -- Inference tracking
    inferences TEXT,       -- JSON array: [{field, mentioned, inferred, confidence, reasoning}]
    ai_insights TEXT,      -- JSON: discovered entities, confidence, etc.
    
    error_message TEXT,
    
    FOREIGN KEY (run_id) REFERENCES pipeline_runs(id)
);

-- Track transformation changes
CREATE TABLE field_transformations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    step_id INTEGER NOT NULL,
    change_type TEXT NOT NULL,  -- added, removed, renamed, inferred
    field_name TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    reasoning TEXT,  -- Why this change was made
    FOREIGN KEY (step_id) REFERENCES pipeline_steps(id)
);
```

---

## 📁 File Structure

```
console/
├── app.py                              # MODIFY: Add run tracking, Socket.IO
├── requirements.txt                    # MODIFY: Add flask-socketio
├── pipeline.db                         # AUTO: Updated with new tables
│
├── adapters/
│   ├── base.py                         # MODIFY: Add confidence, insights
│   ├── github_adapter.py              # MODIFY: Track transformations
│   ├── brightspace_adapter.py         # MODIFY: Track transformations
│   └── notion_adapter.py              # NEW: Notion integration
│
├── templates/
│   ├── base.html                       # No change
│   ├── dashboard.html                  # MAJOR REWRITE: 3-panel + animations
│   ├── sources.html                    # MODIFY: Card-based UI
│   ├── assignments.html                # No major changes
│   ├── calendar.html                   # No major changes
│   ├── runs.html                       # NEW: Run history page
│   │
│   └── components/                     # NEW FOLDER
│       ├── source_card.html            # NEW: Source card component
│       ├── stage_inspector.html        # NEW: Drawer with diff viewer
│       ├── flow_diagram.html           # NEW: Animated flow component
│       └── json_diff.html              # NEW: Diff viewer component
│
├── static/
│   ├── css/
│   │   ├── main.css                    # No major changes
│   │   ├── pipeline.css                # NEW: Flow animations
│   │   ├── diff-viewer.css             # NEW: Diff highlighting
│   │   └── animations.css              # NEW: Particle animations
│   │
│   └── js/
│       ├── socket-handler.js           # NEW: WebSocket client
│       ├── flow-animator.js            # NEW: Animate data flow
│       ├── stage-inspector.js          # NEW: Drawer interactions
│       ├── diff-viewer.js              # NEW: JSON diff rendering
│       └── tree-viewer.js              # NEW: JSON tree with highlights
│
└── utils/
    ├── diff_generator.py               # NEW: Generate diffs
    └── inference_tracker.py            # NEW: Track AI inferences
```

---

## 🚀 Implementation Phases

### **Phase 1: Database & Backend Foundation** (Day 1)

**Goal:** Set up tracking infrastructure

**Tasks:**
1. Update database schema (new tables)
2. Modify `app.py`:
   - Add `create_run()` function
   - Add `create_step()` function
   - Add `update_step_status()` function
   - Add `store_transformation()` function
3. Update adapters to track transformations:
   - Store input/output snapshots
   - Track field changes
   - Calculate confidence scores
4. Add API endpoints:
   - `GET /api/runs` - List all runs
   - `GET /api/runs/<id>` - Get run details with all steps
   - `GET /api/runs/<id>/steps/<step>` - Get step details
   - `GET /api/runs/<id>/diff/<step>` - Get before/after diff

**Files Modified:**
- `console/app.py` (+200 lines)
- `console/adapters/base.py` (+50 lines)
- `console/adapters/github_adapter.py` (+30 lines)

**Validation:**
- Create a run via API
- Verify data stored in tables
- Fetch run details via API

---

### **Phase 2: Real-Time Updates with Socket.IO** (Day 1-2)

**Goal:** Enable live status updates

**Tasks:**
1. Install `flask-socketio`
2. Add Socket.IO to `app.py`:
   - Initialize SocketIO app
   - Add event emitters:
     - `pipeline_started`
     - `step_started`
     - `step_progress` (optional: streaming logs)
     - `step_completed`
     - `pipeline_completed`
3. Create `socket-handler.js`:
   - Connect to server
   - Listen for events
   - Update UI based on events
4. Test with sample run

**Files Modified:**
- `console/app.py` (+50 lines)
- `console/requirements.txt` (+1 line)

**Files Created:**
- `console/static/js/socket-handler.js` (~100 lines)

**Validation:**
- Run pipeline
- See real-time updates in browser console
- Verify no lag or dropped events

---

### **Phase 3: Dashboard Redesign - 3-Panel Layout** (Day 2)

**Goal:** New layout with sources, flow, and log

**Tasks:**
1. Rewrite `dashboard.html`:
   - Left panel: source cards
   - Middle panel: flow diagram placeholder
   - Right panel: live log
2. Create source card component
3. Style with Tailwind
4. Connect to Socket.IO for live updates

**Files Modified:**
- `console/templates/dashboard.html` (major rewrite)

**Files Created:**
- `console/templates/components/source_card.html` (~50 lines)
- `console/static/css/pipeline.css` (~100 lines)

**Validation:**
- Dashboard loads with 3 panels
- Sources appear in left panel
- Log updates in real-time

---

### **Phase 4: Animated Data Flow** (Day 3)

**Goal:** Show data moving through pipeline with particles

**Tasks:**
1. Create flow diagram HTML structure
2. Add CSS animations for particles
3. Create `flow-animator.js`:
   - Create particles on `step_completed` event
   - Animate from source to target stage
   - Vary particle count based on data size
4. Add stage status indicators (⚪🟡🟢🔴)

**Files Created:**
- `console/templates/components/flow_diagram.html` (~80 lines)
- `console/static/css/animations.css` (~120 lines)
- `console/static/js/flow-animator.js` (~150 lines)

**Validation:**
- Run pipeline
- See particles flowing
- Stage colors change correctly
- Particle count proportional to data size

---

### **Phase 5: JSON Diff Viewer** (Day 3-4)

**Goal:** Show before/after with color-coded changes

**Tasks:**
1. Create diff generation utility:
   - Compare two JSON objects
   - Identify added/removed/changed fields
   - Generate diff metadata
2. Create diff viewer component:
   - Side-by-side layout
   - Color coding (green/red/yellow/blue)
   - Highlight AI inferences
3. Integrate into stage inspector drawer

**Files Created:**
- `console/utils/diff_generator.py` (~100 lines)
- `console/templates/components/json_diff.html` (~100 lines)
- `console/static/css/diff-viewer.css` (~80 lines)
- `console/static/js/diff-viewer.js` (~120 lines)

**Validation:**
- Click a stage
- Drawer opens with diff
- Colors are correct
- AI inferences highlighted in blue

---

### **Phase 6: Stage Inspector Drawer** (Day 4)

**Goal:** Detailed view of each pipeline stage

**Tasks:**
1. Create drawer component that slides in
2. Add tabs:
   - Overview (metrics, duration, status)
   - Input Data (JSON tree)
   - Output Data (JSON tree)
   - Diff View (side-by-side)
   - AI Details (prompt, response, tokens) - for AI stages only
   - Transformations (list of changes)
3. Wire up to click events on stages

**Files Created:**
- `console/templates/components/stage_inspector.html` (~200 lines)
- `console/static/js/stage-inspector.js` (~180 lines)

**Validation:**
- Click any stage
- Drawer slides in smoothly
- All tabs work
- Data loads correctly

---

### **Phase 7: AI Inference Visualization** (Day 5)

**Goal:** Show how AI inferred values with confidence

**Tasks:**
1. Update AI prompts to request confidence scores
2. Store inferences in `pipeline_steps.inferences`:
   ```json
   [
     {
       "field": "due_date",
       "mentioned_text": "next class",
       "inferred_value": "2025-09-15",
       "confidence": "medium",
       "reasoning": "Week 1 meets Sept 8, next class Sept 15"
     }
   ]
   ```
3. Create inference display component
4. Add confidence badges (High/Medium/Low)
5. Show reasoning on hover

**Files Modified:**
- `console/adapters/github_adapter.py` (+40 lines)
- `console/templates/components/stage_inspector.html` (+50 lines)

**Files Created:**
- `console/utils/inference_tracker.py` (~80 lines)

**Validation:**
- Run extraction
- Click Extract stage
- See inferences tab
- Hover to see reasoning
- Confidence colors are correct

---

### **Phase 8: Data Type Transformation Cards** (Day 5)

**Goal:** Quick visual summary of type/size changes

**Tasks:**
1. Create card component showing:
   - Data type icon
   - Size in KB
   - Field count
   - Sample preview
2. Add animation on status change
3. Position horizontally above flow diagram

**Files Created:**
- `console/templates/components/type_cards.html` (~60 lines)
- `console/static/css/type-cards.css` (~70 lines)

**Validation:**
- Cards show correct data types
- Sizes update in real-time
- Animations work smoothly

---

### **Phase 9: JSON Tree Viewer with Badges** (Day 6)

**Goal:** Expandable tree showing structure + change badges

**Tasks:**
1. Implement basic JSON tree viewer
2. Add collapse/expand functionality
3. Add badges:
   - 🟢 "NEW" for added fields
   - 🟡 "RENAMED" for renamed fields
   - 🔵 "AI INFERRED" for AI-generated values
4. Make expandable/collapsible

**Files Created:**
- `console/static/js/tree-viewer.js` (~200 lines)

**Validation:**
- Tree displays correctly
- Badges appear on changed fields
- Expand/collapse works
- Copy JSON button works

---

### **Phase 10: Source Management UI** (Day 6)

**Goal:** Easy source configuration and testing

**Tasks:**
1. Update `/sources` page to card-based layout
2. Create "Add Source" wizard:
   - Step 1: Choose type
   - Step 2: Configure (form fields depend on type)
   - Step 3: Test connection
   - Step 4: First sync
3. Add edit/delete buttons
4. Show last sync status

**Files Modified:**
- `console/templates/sources.html` (major rewrite)

**Validation:**
- Add new source via wizard
- Test connection works
- Source appears in dashboard
- Can edit and delete

---

### **Phase 11: Run History Page** (Day 7)

**Goal:** View past runs and compare

**Tasks:**
1. Create `/runs` page
2. List all runs with:
   - Timestamp
   - Source
   - Status
   - Assignments found
   - Duration
3. Click run → show full pipeline details
4. Add filters (source, date, status)

**Files Created:**
- `console/templates/runs.html` (~150 lines)

**Validation:**
- Page lists all runs
- Click run shows details
- Filters work
- Can compare runs

---

## 🎨 Visual Design System

### Color Palette

**Status Colors:**
- ⚪ Gray `#9CA3AF` - Idle/Not started
- 🟡 Yellow `#FBBF24` - Running/In progress
- 🟢 Green `#10B981` - Success/Complete
- 🔴 Red `#EF4444` - Error/Failed
- 🔵 Blue `#3B82F6` - AI inference highlight

**Source Type Colors:**
- GitHub: `#24292E` (dark gray)
- Brightspace: `#F97316` (orange)
- Notion: `#000000` (black)
- Manual: `#8B5CF6` (purple)

**Change Type Colors:**
- Added: `#10B981` (green)
- Removed: `#EF4444` (red)
- Renamed: `#FBBF24` (yellow)
- Inferred: `#3B82F6` (blue)

### Typography
- Headings: `font-bold text-2xl`
- Body: `text-base text-gray-700`
- Code: `font-mono text-sm`
- Metrics: `font-bold text-xl`

### Spacing
- Panel padding: `p-6`
- Card padding: `p-4`
- Gap between elements: `gap-4`

---

## 📊 Data Flow Example

### User runs GitHub source:

**1. Frontend → Backend**
```javascript
POST /api/pipeline/scrape
Body: { source_type: "github", source_id: 1 }
```

**2. Backend creates run**
```python
run_id = create_run(source_id=1, source_type="github")
emit('pipeline_started', {'run_id': run_id, 'source': 'GitHub ITP'})
```

**3. Each step updates**
```python
# Scrape step
step_id = create_step(run_id, 'scrape', status='running')
emit('step_started', {'run_id': run_id, 'step': 'scrape'})

result = scrape_github(url)

update_step(step_id, 
    status='success',
    output_snapshot=result[:1000],  # truncate
    output_size=len(result),
    duration_ms=duration
)
emit('step_completed', {
    'run_id': run_id,
    'step': 'scrape',
    'status': 'success',
    'data_size': len(result),
    'summary': {'links_found': 45, 'text_length': 125000}
})
```

**4. Frontend updates UI**
```javascript
socket.on('step_started', (data) => {
    updateStageStatus(data.step, 'running');
    startPulseAnimation(data.step);
});

socket.on('step_completed', (data) => {
    updateStageStatus(data.step, data.status);
    stopPulseAnimation(data.step);
    animateDataFlow(data.step, getNextStep(data.step), data.data_size);
    appendToLog(`[${time}] ${data.step}: ${data.summary}`);
});
```

---

## 🧪 Testing Strategy

### Unit Tests
- Adapter normalization logic
- Diff generation accuracy
- Inference tracking
- Field transformation detection

### Integration Tests
- Full pipeline run
- Socket.IO event delivery
- Database operations
- API endpoints

### Manual Testing Checklist
- [ ] Run GitHub source
- [ ] See real-time updates
- [ ] Particles animate correctly
- [ ] Click stage shows drawer
- [ ] Diff view displays changes
- [ ] AI inferences visible
- [ ] Confidence scores shown
- [ ] JSON tree expandable
- [ ] Type cards update
- [ ] Run history accurate
- [ ] Add new source works
- [ ] Export ICS works

---

## 📈 Success Metrics

**Feature Completeness:**
- ✅ All 5 graphical visualizations implemented
- ✅ Real-time updates < 500ms latency
- ✅ Supports 3+ data sources
- ✅ AI inference tracking functional
- ✅ Diff generation accurate

**Performance:**
- Pipeline run < 30 seconds
- UI updates smooth (60fps animations)
- Database queries < 100ms
- Socket.IO events < 50ms

**User Experience:**
- User understands pipeline in < 30 seconds
- Can find any data in < 3 clicks
- Visual flow is intuitive
- Error messages are clear

---

## ⏱️ Timeline

| Phase | Description | Days | Total |
|-------|-------------|------|-------|
| Phase 1 | Database & Backend | 1 | 1 |
| Phase 2 | Socket.IO | 0.5 | 1.5 |
| Phase 3 | Dashboard Layout | 1 | 2.5 |
| Phase 4 | Animated Flow | 1 | 3.5 |
| Phase 5 | JSON Diff | 1 | 4.5 |
| Phase 6 | Stage Inspector | 1 | 5.5 |
| Phase 7 | AI Inference | 1 | 6.5 |
| Phase 8 | Type Cards | 0.5 | 7 |
| Phase 9 | JSON Tree | 1 | 8 |
| Phase 10 | Source Management | 1 | 9 |
| Phase 11 | Run History | 1 | 10 |
| **Testing & Polish** | | 2 | **12 days** |

**Total: ~2.5 weeks**

---

## 🔄 Iterative Approach

### Week 1: Core Infrastructure
- Phases 1-3: Database, Socket.IO, Layout
- **Deliverable:** Dashboard with live updates

### Week 2: Visual Features
- Phases 4-7: Animations, Diff, Inspector, AI
- **Deliverable:** Full visual pipeline with AI insights

### Week 3: Polish & Advanced
- Phases 8-11: Cards, Tree, Management, History
- **Deliverable:** Production-ready console

---

## ✅ Definition of Done

For each phase:
- [ ] Code written and tested
- [ ] No console errors
- [ ] Mobile responsive (bonus)
- [ ] Documented in code comments
- [ ] User can demo the feature
- [ ] Performance acceptable

For overall project:
- [ ] All 11 phases complete
- [ ] Can process 3 different sources
- [ ] Real-time visualization works
- [ ] AI inferences visible
- [ ] Data transformations clear
- [ ] Export to ICS works
- [ ] No critical bugs

---

## 🚧 Known Limitations & Future Work

### Current Scope Limitations:
- Only works locally (not deployed yet)
- SQLite (not Cloudflare D1 yet)
- Manual refresh needed for source list
- No authentication

### Future Enhancements:
- Cloudflare deployment
- React Flow visual editor
- LangSmith integration
- Machine learning from corrections
- Multi-user support
- Scheduled syncs
- Email notifications
- Mobile app

---

## 📝 Next Immediate Steps

1. **Get approval** for this plan
2. **Start Phase 1** (Database & Backend)
3. **Show prototype** after Phase 3
4. **Get feedback** and adjust
5. **Continue** through all phases

---

**Status:** ✅ Plan Complete, Ready to Execute  
**Estimated Effort:** 12 working days (2.5 weeks)  
**Risk Level:** Low (well-researched, incremental approach)  
**Excitement Level:** 🔥🔥🔥 Very High!

---

## ❓ Approval Questions

Before I start implementing:

1. **Scope OK?** Is 12 days reasonable for you?
2. **Phase order?** Should I change the sequence?
3. **MVP version?** Want me to skip any phases for faster MVP?
4. **Tech stack?** Any concerns about Socket.IO, libraries, etc.?
5. **Start now?** Ready for me to begin Phase 1?

Let me know and I'll start coding! 🚀
