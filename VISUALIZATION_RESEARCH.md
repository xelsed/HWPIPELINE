# Data Pipeline Visualization Research Report
**Research Date:** November 29, 2025

## 🎯 Goal
Find the best tools and techniques to visualize AI-powered data transformation pipelines in real-time, specifically for our homework scraping pipeline.

---

## 📊 Key Findings

### Current Problem
Our console shows **static tiers** but doesn't visualize:
- ❌ Real-time data flow between steps
- ❌ How AI transforms raw HTML → structured data
- ❌ Token usage, prompt/response pairs
- ❌ Intermediate transformations
- ❌ Data diff between pipeline stages

---

## 🛠️ Best Tools for Pipeline Visualization

### 1. **React Flow** ⭐ (RECOMMENDED)
**URL:** https://reactflow.dev  
**What it is:** Node-based UI library for React

**Why it's perfect for us:**
- ✅ Drag-and-drop pipeline builder
- ✅ Real-time updates as data flows
- ✅ Custom node types (scraper, AI, normalizer)
- ✅ Edge animations show data moving through pipeline
- ✅ 33.9K GitHub stars, very mature
- ✅ Used by: OneSignal, Carto, Stripe

**Example Use Case:**
```
[GitHub Scraper] 
    ↓ (raw HTML)
[AI Schema Discovery] 
    ↓ (discovered schema JSON)
[AI Extraction]
    ↓ (assignments list)
[Normalizer]
    ↓ (UnifiedAssignment)
[Database]
```

**Implementation:**
- Replace our current tier divs with React Flow nodes
- Each node shows its input/output data
- Edges animate when data flows
- Click node to see full data at that stage

**Code Example:**
```javascript
import ReactFlow, { Node, Edge } from 'reactflow';

const nodes = [
  { id: 'scrape', type: 'custom', data: { label: 'GitHub Scrape', status: 'running' } },
  { id: 'discover', type: 'custom', data: { label: 'AI Discovery', status: 'pending' } },
  { id: 'extract', type: 'custom', data: { label: 'AI Extract', status: 'pending' } },
  { id: 'normalize', type: 'custom', data: { label: 'Normalize', status: 'pending' } }
];

const edges = [
  { id: 'e1-2', source: 'scrape', target: 'discover', animated: true },
  { id: 'e2-3', source: 'discover', target: 'extract', animated: false },
  { id: 'e3-4', source: 'extract', target: 'normalize', animated: false }
];
```

---

### 2. **LangSmith** (For AI Observability)
**URL:** https://smith.langchain.com  
**What it is:** LangChain's tracing platform for LLM pipelines

**Features:**
- ✅ Automatic LLM call tracing
- ✅ Shows prompts & responses
- ✅ Token usage & cost tracking
- ✅ Latency metrics
- ✅ Chain visualization (nested calls)

**Perfect for:**
- Debugging AI extraction quality
- Comparing different prompts
- Tracking OpenAI costs
- Visualizing multi-step LLM chains

**Integration:**
```python
from langsmith import traceable
from langsmith.wrappers import wrap_openai

client = wrap_openai(openai.OpenAI())

@traceable(name="Schema Discovery")
def discover_schema(page_text):
    response = client.chat.completions.create(...)
    return schema

@traceable(name="Assignment Extraction")  
def extract_assignments(text, schema):
    response = client.chat.completions.create(...)
    return assignments
```

**Dashboard shows:**
```
RAG Pipeline
├── Schema Discovery (3.2s, 1,245 tokens)
│   ├── Input: "PAGE CONTENT: ..."
│   └── Output: {"page_type": "wiki", ...}
└── Assignment Extraction (8.7s, 4,892 tokens)
    ├── Input: "SCHEMA: {...} CONTENT: ..."
    └── Output: {"assignments": [...]}
```

---

### 3. **D3.js Sankey Diagrams**
**URL:** https://github.com/d3/d3-sankey  
**What it is:** Flow visualization showing data volume

**Use Case:**
Show how much data flows through each stage:
```
GitHub (500 pages) ──────────────────────────► AI Discovery
                      ↓ (filtered 20 pages)
                  AI Extraction (180 assignments)
                      ↓ (deduplicated 120)
                  Normalization (120 valid)
                      ↓ (stored 115, 5 errors)
                  Database
```

**Best for:**
- Showing data reduction at each stage
- Identifying bottlenecks
- Error rates visualization

---

### 4. **Streamlit** (Python-Native)
**URL:** https://streamlit.io  
**What it is:** Python library for interactive web apps

**Why consider:**
- ✅ Pure Python (no JS needed)
- ✅ Real-time charts update automatically
- ✅ Easy to add sliders, filters
- ✅ Can show dataframes at each stage

**Code Example:**
```python
import streamlit as st

st.title("Homework Pipeline Monitor")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Pages Scraped", 12, delta="+2")
with col2:
    st.metric("Assignments Extracted", 87, delta="+15")
with col3:
    st.metric("AI Tokens Used", "12.5K", delta="+2.1K")

# Live data viewer
if st.button("Run Discovery"):
    with st.spinner("Discovering schema..."):
        schema = discover_schema()
        st.json(schema)  # Pretty print JSON
        
st.dataframe(assignments_df)  # Interactive table
```

---

## 🎨 Recommended Visualization Strategy

### **Two-Part Approach**

#### Part 1: Pipeline Flow (React Flow)
Replace current dashboard with interactive flow diagram:

```
┌─────────────────────────────────────────────────────────┐
│                   LIVE PIPELINE VIEW                     │
├─────────────────────────────────────────────────────────┤
│                                                          │
│   [GitHub]  →  [AI Discover]  →  [AI Extract]  →  [DB] │
│      ✓             ⏳              ⊗               ⊗    │
│   2.3s          running          pending        pending │
│                                                          │
│   Click any node to see data at that stage ↓            │
│                                                          │
│   ┌────────────────────────────────────────┐            │
│   │ AI Discovery Output:                   │            │
│   │ {                                      │            │
│   │   "page_type": "wiki",                 │            │
│   │   "instructors": ["Mimi", "Shawn"],    │            │
│   │   "weeks": 7,                          │            │
│   │   "homework_fields": [...]             │            │
│   │ }                                      │            │
│   └────────────────────────────────────────┘            │
└─────────────────────────────────────────────────────────┘
```

#### Part 2: AI Tracing (LangSmith or Custom)
Show LLM call details in sidebar:

```
┌──────────────────────────────┐
│ AI CALL TRACE                │
├──────────────────────────────┤
│ Schema Discovery             │
│ ├─ Tokens: 1,245 (in)       │
│ ├─ Tokens: 487 (out)         │
│ ├─ Cost: $0.0023            │
│ ├─ Latency: 3.2s            │
│ └─ Model: gpt-4o-mini       │
│                              │
│ [View Prompt]  [View Response]│
└──────────────────────────────┘
```

---

## 🚀 Implementation Plan

### Phase 1: Enhanced Real-Time Display (1 day)
**Goal:** Show live updates in current UI

**Changes to `dashboard.html`:**
1. Add WebSocket connection for live updates
2. Show streaming logs in terminal-style box
3. Display current step with animated spinner
4. Show diff between stages

**New features:**
- Real-time token counter
- Streaming LLM response (word by word)
- Progress bar per stage
- Data preview boxes that update live

### Phase 2: React Flow Integration (2-3 days)
**Goal:** Visual flow diagram

**Steps:**
1. Create React app with React Flow
2. Define custom node components for each stage
3. Connect to Flask backend via WebSocket
4. Animate edges when data flows
5. Add click handlers to show data

**File structure:**
```
console/
├── frontend/          # NEW: React app
│   ├── src/
│   │   ├── App.jsx
│   │   ├── PipelineFlow.jsx
│   │   ├── nodes/
│   │   │   ├── ScraperNode.jsx
│   │   │   ├── AINode.jsx
│   │   │   └── NormalizerNode.jsx
│   │   └── api.js
│   └── package.json
└── app.py            # Add WebSocket routes
```

### Phase 3: LangSmith Integration (1 day)
**Goal:** Trace AI calls

**Code changes:**
```python
# In app.py
from langsmith import traceable
from langsmith.wrappers import wrap_openai

client = wrap_openai(openai.OpenAI())

@traceable(name="Schema Discovery", project_name="HW Pipeline")
def discover_schema(text):
    # Automatically logged to LangSmith
    response = client.chat.completions.create(...)
    return response
```

**Benefits:**
- See all LLM calls in LangSmith dashboard
- Compare prompt versions
- Track costs over time
- Debug extraction quality

### Phase 4: Data Diff Viewer (1 day)
**Goal:** Show exactly what changed between stages

**Features:**
- Side-by-side comparison
- Highlight added/removed/changed fields
- JSON diff with colors

**UI:**
```
┌───────────────────────────────────────────────────────┐
│ STAGE COMPARISON                                      │
├───────────────────────────────────────────────────────┤
│ Raw HTML (2.3 MB)  →  Discovered Schema (1.2 KB)    │
├─────────────────────────┬─────────────────────────────┤
│ Input                   │ Output                      │
├─────────────────────────┼─────────────────────────────┤
│ <article>               │ {                           │
│   <h2>Week 1</h2>       │   "page_type": "wiki",     │
│   <p>Create a self...   │   "weeks": 7,              │
│   ...                   │   "fields": [...]          │
│                         │ }                           │
└─────────────────────────┴─────────────────────────────┘
```

---

## 💻 Code Examples

### Example 1: WebSocket for Real-Time Updates

**Backend (`app.py`):**
```python
from flask_socketio import SocketIO, emit

socketio = SocketIO(app, cors_allowed_origins="*")

@app.route("/api/pipeline/<step>", methods=["POST"])
def api_pipeline_step(step):
    # ... existing code ...
    
    # NEW: Emit progress updates
    socketio.emit('pipeline_progress', {
        'step': step,
        'status': 'running',
        'data': {'text_length': len(text)}
    })
    
    # ... run step ...
    
    socketio.emit('pipeline_progress', {
        'step': step,
        'status': 'complete',
        'data': result
    })
```

**Frontend (`dashboard.html`):**
```javascript
<script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
<script>
const socket = io('http://localhost:5000');

socket.on('pipeline_progress', function(data) {
    const stepEl = document.getElementById(`step-${data.step}`);
    stepEl.classList.add(data.status);
    stepEl.querySelector('.data').textContent = JSON.stringify(data.data, null, 2);
});
</script>
```

### Example 2: Streaming LLM Response

**Show tokens as they're generated:**
```python
import openai

def stream_llm_response(prompt):
    for chunk in client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        stream=True  # Enable streaming
    ):
        if chunk.choices[0].delta.content:
            # Emit each token to frontend
            socketio.emit('llm_token', {
                'step': 'discover',
                'token': chunk.choices[0].delta.content
            })
```

**Frontend shows:**
```
AI Discovery: "{ "page_type": "wiki", "instructors": ..."
                 ↑ appears word by word
```

### Example 3: Data Preview Cards

**Add expandable cards at each stage:**
```html
<div class="stage-card" id="stage-scrape">
    <div class="stage-header">
        <h3>Stage 1: Scrape</h3>
        <span class="status">✓ Complete (2.3s)</span>
    </div>
    <div class="stage-preview">
        <code>Text length: 125,432 chars</code>
        <code>Links found: 45</code>
    </div>
    <button onclick="showFullData('scrape')">View Full Data →</button>
</div>
```

---

## 📈 Comparison Matrix

| Tool | Setup Time | Learning Curve | Real-Time | AI-Specific | Cost |
|------|-----------|----------------|-----------|-------------|------|
| **React Flow** | 4 hours | Medium | ✅ Yes | ⚠️ Custom | Free |
| **LangSmith** | 30 mins | Low | ✅ Yes | ✅ Yes | $39/mo |
| **D3 Sankey** | 2 hours | High | ⚠️ Manual | ❌ No | Free |
| **Streamlit** | 1 hour | Low | ✅ Yes | ⚠️ Custom | Free |
| **Socket.IO** | 1 hour | Low | ✅ Yes | ⚠️ Custom | Free |

---

## 🎯 Final Recommendation

### Immediate (This Week)
1. **Add WebSocket + Socket.IO** for real-time updates (1 day)
2. **Add streaming display** of LLM responses (2 hours)
3. **Add data preview cards** at each stage (2 hours)

### Short-term (Next 2 Weeks)
4. **Integrate LangSmith** for AI tracing (1 day)
5. **Add React Flow** for visual pipeline (2-3 days)

### Medium-term (Next Month)
6. **Add data diff viewer** between stages (1 day)
7. **Add Sankey diagram** for data flow volume (1 day)

---

## 🔑 Key Visual Features to Add

### 1. **Live Status Indicators**
```
Scraping:   ✓ Complete (2.3s)
Discovery:  ⏳ Running... (3.1s elapsed)
Extraction: ⊗ Not started
Normalize:  ⊗ Not started
```

### 2. **Token Counter (Real-Time)**
```
┌─────────────────────────────┐
│ AI USAGE THIS RUN           │
├─────────────────────────────┤
│ Tokens In:  12,458          │
│ Tokens Out: 4,892           │
│ Total Cost: $0.0234         │
│ Latency:    11.9s           │
└─────────────────────────────┘
```

### 3. **Data Flow Animation**
```
[Scraper] ═══►══► [AI] ═══►══► [Normalizer]
          data    analyzing    complete
```

### 4. **Stage Timeline**
```
0s    2.3s    5.5s    14.2s   15.1s
├──────┼───────┼───────┼───────┤
Scrape  Disc    Extr    Norm   Store
  ✓      ✓       ✓       ✓      ✓
```

### 5. **Interactive Data Inspector**
```
┌─────────────────────────────────────────┐
│ Click any stage to inspect data:        │
├─────────────────────────────────────────┤
│ Stage: AI Discovery                     │
│                                          │
│ Input Preview:                          │
│ "Introduction to Computational Media    │
│  Code Section. Instructors: Mimi..."    │
│                                          │
│ Output:                                 │
│ {                                       │
│   "page_type": "syllabus",              │
│   "instructors": ["Mimi", "Shawn"],     │
│   "weeks": 7                            │
│ }                                       │
│                                          │
│ [Download JSON] [Copy] [View Prompt]    │
└─────────────────────────────────────────┘
```

---

## 📚 Resources

- **React Flow Docs:** https://reactflow.dev/learn
- **LangSmith Docs:** https://docs.langchain.com/langsmith
- **Socket.IO Tutorial:** https://socket.io/get-started
- **D3 Sankey Examples:** https://d3-graph-gallery.com/sankey.html
- **Streamlit Gallery:** https://streamlit.io/gallery

---

## 🎬 Next Actions

1. **Decide on approach:** React Flow (fancy) vs Socket.IO (simple)
2. **Set up WebSocket** for real-time updates
3. **Add LangSmith** for AI observability
4. **Prototype pipeline flow** with React Flow

**Estimated Total Time:** 5-7 days for full visual pipeline

---

**Report Author:** AI Research Assistant  
**Date:** November 29, 2025  
**Status:** Ready for implementation
