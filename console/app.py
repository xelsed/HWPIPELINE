"""
Homework Pipeline Console
-------------------------
Web-based admin interface for managing the homework pipeline.
"""

import os
import sys
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_cors import CORS
from flask_socketio import SocketIO, emit

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapters import (
    AdapterRegistry,
    UnifiedAssignment,
    GitHubITPAdapter,
    BrightspaceAdapter,
    ManualEntryAdapter
)

# Import utilities
from utils import generate_diff

# Initialize Flask
app = Flask(__name__)
CORS(app)

# Initialize Socket.IO for real-time updates
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Data storage (local SQLite for now)
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "pipeline.db")


def get_db():
    """Get database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database."""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            config TEXT,
            enabled INTEGER DEFAULT 1,
            last_sync TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS assignments (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT,
            due_date TEXT,
            course_id TEXT,
            course_name TEXT,
            instructor TEXT,
            section TEXT,
            week_number INTEGER,
            semester TEXT,
            year INTEGER,
            source_type TEXT,
            source_url TEXT,
            raw_data TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS sync_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER,
            status TEXT,
            assignments_found INTEGER,
            errors TEXT,
            started_at TEXT,
            completed_at TEXT
        );
        
        -- New tables for pipeline run tracking
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER,
            source_type TEXT NOT NULL,
            source_name TEXT NOT NULL,
            source_url TEXT,
            status TEXT DEFAULT 'running',
            started_at TEXT DEFAULT CURRENT_TIMESTAMP,
            completed_at TEXT,
            duration_ms INTEGER,
            assignments_found INTEGER DEFAULT 0,
            assignments_stored INTEGER DEFAULT 0,
            errors TEXT,
            FOREIGN KEY (source_id) REFERENCES sources(id)
        );
        
        CREATE TABLE IF NOT EXISTS pipeline_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id INTEGER NOT NULL,
            step_name TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            started_at TEXT,
            completed_at TEXT,
            duration_ms INTEGER,
            input_snapshot TEXT,
            output_snapshot TEXT,
            input_size INTEGER,
            output_size INTEGER,
            llm_model TEXT,
            llm_prompt TEXT,
            llm_response TEXT,
            llm_tokens_in INTEGER,
            llm_tokens_out INTEGER,
            llm_cost REAL,
            inferences TEXT,
            ai_insights TEXT,
            error_message TEXT,
            FOREIGN KEY (run_id) REFERENCES pipeline_runs(id)
        );
        
        CREATE TABLE IF NOT EXISTS field_transformations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            step_id INTEGER NOT NULL,
            change_type TEXT NOT NULL,
            field_name TEXT NOT NULL,
            old_value TEXT,
            new_value TEXT,
            reasoning TEXT,
            FOREIGN KEY (step_id) REFERENCES pipeline_steps(id)
        );
        
        -- Indexes for better query performance
        CREATE INDEX IF NOT EXISTS idx_runs_source ON pipeline_runs(source_id);
        CREATE INDEX IF NOT EXISTS idx_runs_status ON pipeline_runs(status);
        CREATE INDEX IF NOT EXISTS idx_steps_run ON pipeline_steps(run_id);
        CREATE INDEX IF NOT EXISTS idx_steps_status ON pipeline_steps(status);
        CREATE INDEX IF NOT EXISTS idx_assignments_due ON assignments(due_date);
        CREATE INDEX IF NOT EXISTS idx_assignments_source ON assignments(source_type);
    """)
    conn.commit()
    conn.close()


# Initialize DB on startup
init_db()


# ============================================================
# HELPER FUNCTIONS - Pipeline Run Tracking
# ============================================================

def create_run(source_id, source_type, source_name, source_url=None):
    """Create a new pipeline run and return its ID."""
    conn = get_db()
    cursor = conn.execute("""
        INSERT INTO pipeline_runs (source_id, source_type, source_name, source_url, status, started_at)
        VALUES (?, ?, ?, ?, 'running', datetime('now'))
    """, (source_id, source_type, source_name, source_url))
    run_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return run_id


def update_run(run_id, status=None, assignments_found=None, assignments_stored=None, errors=None):
    """Update a pipeline run."""
    conn = get_db()
    
    # Build update query dynamically
    updates = []
    params = []
    
    if status:
        updates.append("status = ?")
        params.append(status)
        if status in ['success', 'error', 'partial']:
            updates.append("completed_at = datetime('now')")
            updates.append("duration_ms = (julianday(datetime('now')) - julianday(started_at)) * 86400000")
    
    if assignments_found is not None:
        updates.append("assignments_found = ?")
        params.append(assignments_found)
    
    if assignments_stored is not None:
        updates.append("assignments_stored = ?")
        params.append(assignments_stored)
    
    if errors:
        updates.append("errors = ?")
        params.append(json.dumps(errors) if isinstance(errors, list) else errors)
    
    if updates:
        params.append(run_id)
        query = f"UPDATE pipeline_runs SET {', '.join(updates)} WHERE id = ?"
        conn.execute(query, params)
        conn.commit()
    
    conn.close()


def create_step(run_id, step_name):
    """Create a new pipeline step and return its ID."""
    conn = get_db()
    cursor = conn.execute("""
        INSERT INTO pipeline_steps (run_id, step_name, status, started_at)
        VALUES (?, ?, 'running', datetime('now'))
    """, (run_id, step_name))
    step_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return step_id


def update_step(step_id, status=None, input_snapshot=None, output_snapshot=None,
                input_size=None, output_size=None, llm_model=None, llm_prompt=None,
                llm_response=None, llm_tokens_in=None, llm_tokens_out=None, 
                llm_cost=None, inferences=None, ai_insights=None, error_message=None):
    """Update a pipeline step."""
    conn = get_db()
    
    updates = []
    params = []
    
    if status:
        updates.append("status = ?")
        params.append(status)
        if status in ['success', 'error']:
            updates.append("completed_at = datetime('now')")
            updates.append("duration_ms = (julianday(datetime('now')) - julianday(started_at)) * 86400000")
    
    if input_snapshot is not None:
        updates.append("input_snapshot = ?")
        # Truncate large snapshots
        params.append(input_snapshot[:5000] if isinstance(input_snapshot, str) else json.dumps(input_snapshot)[:5000])
    
    if output_snapshot is not None:
        updates.append("output_snapshot = ?")
        params.append(output_snapshot[:5000] if isinstance(output_snapshot, str) else json.dumps(output_snapshot)[:5000])
    
    if input_size is not None:
        updates.append("input_size = ?")
        params.append(input_size)
    
    if output_size is not None:
        updates.append("output_size = ?")
        params.append(output_size)
    
    if llm_model:
        updates.append("llm_model = ?")
        params.append(llm_model)
    
    if llm_prompt:
        updates.append("llm_prompt = ?")
        params.append(llm_prompt[:10000])  # Truncate long prompts
    
    if llm_response:
        updates.append("llm_response = ?")
        params.append(llm_response[:10000])  # Truncate long responses
    
    if llm_tokens_in is not None:
        updates.append("llm_tokens_in = ?")
        params.append(llm_tokens_in)
    
    if llm_tokens_out is not None:
        updates.append("llm_tokens_out = ?")
        params.append(llm_tokens_out)
    
    if llm_cost is not None:
        updates.append("llm_cost = ?")
        params.append(llm_cost)
    
    if inferences:
        updates.append("inferences = ?")
        params.append(json.dumps(inferences) if isinstance(inferences, list) else inferences)
    
    if ai_insights:
        updates.append("ai_insights = ?")
        params.append(json.dumps(ai_insights) if isinstance(ai_insights, dict) else ai_insights)
    
    if error_message:
        updates.append("error_message = ?")
        params.append(error_message)
    
    if updates:
        params.append(step_id)
        query = f"UPDATE pipeline_steps SET {', '.join(updates)} WHERE id = ?"
        conn.execute(query, params)
        conn.commit()
    
    conn.close()


def store_transformation(step_id, change_type, field_name, old_value=None, new_value=None, reasoning=None):
    """Store a field transformation."""
    conn = get_db()
    conn.execute("""
        INSERT INTO field_transformations (step_id, change_type, field_name, old_value, new_value, reasoning)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (step_id, change_type, field_name, 
          str(old_value)[:1000] if old_value else None,
          str(new_value)[:1000] if new_value else None,
          reasoning))
    conn.commit()
    conn.close()


# ============================================================
# ROUTES - Dashboard
# ============================================================

@app.route("/")
def dashboard():
    """Main dashboard."""
    conn = get_db()
    
    # Get stats
    stats = {
        "total_assignments": conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0],
        "total_sources": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
        "upcoming": conn.execute(
            "SELECT COUNT(*) FROM assignments WHERE due_date >= date('now') AND due_date <= date('now', '+7 days')"
        ).fetchone()[0],
    }
    
    # Get recent assignments
    recent = conn.execute(
        "SELECT * FROM assignments ORDER BY created_at DESC LIMIT 10"
    ).fetchall()
    
    # Get sources
    sources = conn.execute("SELECT * FROM sources").fetchall()
    
    conn.close()
    
    return render_template("dashboard.html", stats=stats, recent=recent, sources=sources)


# ============================================================
# ROUTES - Sources
# ============================================================

@app.route("/sources")
def sources_list():
    """List all data sources."""
    conn = get_db()
    sources = conn.execute("SELECT * FROM sources").fetchall()
    conn.close()
    
    # Available adapter types
    adapters = AdapterRegistry.list_all()
    
    return render_template("sources.html", sources=sources, adapters=adapters)


@app.route("/sources/add")
def sources_add_form():
    """Show add source form."""
    return render_template("source_add.html")


@app.route("/api/sources", methods=["POST"])
def sources_add():
    """Add a new data source."""
    name = request.form.get("name")
    source_type = request.form.get("type")
    config = {
        "url": request.form.get("url"),
        "enabled": request.form.get("enabled") == "on"
    }
    
    conn = get_db()
    conn.execute("""
        INSERT INTO sources (name, type, config, enabled)
        VALUES (?, ?, ?, ?)
    """, (name, source_type, json.dumps(config), config["enabled"]))
    conn.commit()
    conn.close()
    
    return redirect(url_for("sources_list"))


@app.route("/sources/<int:source_id>/sync", methods=["POST"])
def sources_sync(source_id):
    """Sync a data source."""
    conn = get_db()
    source = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
    
    if not source:
        return jsonify({"error": "Source not found"}), 404
    
    # Create adapter
    config = json.loads(source["config"]) if source["config"] else {}
    adapter = AdapterRegistry.create(source["type"], config)
    
    if not adapter:
        return jsonify({"error": f"Unknown adapter type: {source['type']}"}), 400
    
    # Run sync
    result = adapter.sync()
    
    # Get assignments
    assignments = adapter.get_assignments()
    
    # Store assignments
    for a in assignments:
        if isinstance(a, list):
            for item in a:
                _store_assignment(conn, item)
        else:
            _store_assignment(conn, a)
    
    # Update source last_sync
    conn.execute(
        "UPDATE sources SET last_sync = ? WHERE id = ?",
        (datetime.now().isoformat(), source_id)
    )
    
    # Log sync
    conn.execute(
        "INSERT INTO sync_logs (source_id, status, assignments_found, errors, started_at, completed_at) VALUES (?, ?, ?, ?, ?, ?)",
        (source_id, result.status, result.assignments_found, json.dumps(result.errors), result.started_at, result.completed_at)
    )
    
    conn.commit()
    conn.close()
    
    return jsonify({
        "status": result.status,
        "assignments_found": result.assignments_found,
        "errors": result.errors
    })


def _store_assignment(conn, assignment: UnifiedAssignment):
    """Store or update an assignment."""
    conn.execute("""
        INSERT OR REPLACE INTO assignments 
        (id, title, description, due_date, course_id, course_name, instructor, section, 
         week_number, semester, year, source_type, source_url, raw_data, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        assignment.id,
        assignment.title,
        assignment.description,
        assignment.due_date,
        assignment.course_id,
        assignment.course_name,
        assignment.instructor,
        assignment.section,
        assignment.week_number,
        assignment.semester,
        assignment.year,
        assignment.source_type,
        assignment.source_url,
        json.dumps(assignment.source_raw),
        datetime.now().isoformat()
    ))


# ============================================================
# ROUTES - Assignments
# ============================================================

@app.route("/assignments")
def assignments_list():
    """List all assignments."""
    conn = get_db()
    
    # Filters
    instructor = request.args.get("instructor")
    week = request.args.get("week")
    source = request.args.get("source")
    
    query = "SELECT * FROM assignments WHERE 1=1"
    params = []
    
    if instructor:
        query += " AND instructor = ?"
        params.append(instructor)
    if week:
        query += " AND week_number = ?"
        params.append(week)
    if source:
        query += " AND source_type = ?"
        params.append(source)
    
    query += " ORDER BY due_date ASC, week_number ASC"
    
    assignments = conn.execute(query, params).fetchall()
    
    # Get filter options
    instructors = conn.execute("SELECT DISTINCT instructor FROM assignments WHERE instructor != ''").fetchall()
    weeks = conn.execute("SELECT DISTINCT week_number FROM assignments WHERE week_number IS NOT NULL ORDER BY week_number").fetchall()
    sources = conn.execute("SELECT DISTINCT source_type FROM assignments").fetchall()
    
    conn.close()
    
    return render_template("assignments.html", 
                          assignments=assignments, 
                          instructors=instructors,
                          weeks=weeks,
                          sources=sources)


@app.route("/assignments/<assignment_id>")
def assignment_detail(assignment_id):
    """View assignment details."""
    conn = get_db()
    assignment = conn.execute("SELECT * FROM assignments WHERE id = ?", (assignment_id,)).fetchone()
    conn.close()
    
    if not assignment:
        return "Assignment not found", 404
    
    return render_template("assignment_detail.html", assignment=assignment)


# ============================================================
# ROUTES - Calendar
# ============================================================

@app.route("/calendar")
def calendar_view():
    """Calendar view of assignments."""
    conn = get_db()
    assignments = conn.execute(
        "SELECT * FROM assignments WHERE due_date IS NOT NULL ORDER BY due_date"
    ).fetchall()
    conn.close()
    
    return render_template("calendar.html", assignments=assignments)


@app.route("/calendar/export.ics")
def calendar_export():
    """Export as ICS file."""
    conn = get_db()
    assignments = conn.execute("SELECT * FROM assignments WHERE due_date IS NOT NULL").fetchall()
    conn.close()
    
    # Generate ICS
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//HW Pipeline//EN",
    ]
    
    for a in assignments:
        if a["due_date"]:
            date_str = a["due_date"].replace("-", "")
            lines.extend([
                "BEGIN:VEVENT",
                f"UID:{a['id']}@hwpipeline",
                f"DTSTART;VALUE=DATE:{date_str}",
                f"SUMMARY:{a['title']}",
                f"DESCRIPTION:{a['description'][:200] if a['description'] else ''}",
                "END:VEVENT",
            ])
    
    lines.append("END:VCALENDAR")
    
    from flask import Response
    return Response(
        "\r\n".join(lines),
        mimetype="text/calendar",
        headers={"Content-Disposition": "attachment; filename=homework.ics"}
    )


# ============================================================
# ROUTES - API
# ============================================================

@app.route("/api/assignments")
def api_assignments():
    """API: Get all assignments."""
    conn = get_db()
    assignments = conn.execute("SELECT * FROM assignments").fetchall()
    conn.close()
    
    return jsonify([dict(a) for a in assignments])


@app.route("/api/sync/all", methods=["POST"])
def api_sync_all():
    """API: Sync all sources."""
    conn = get_db()
    sources = conn.execute("SELECT * FROM sources WHERE enabled = 1").fetchall()
    
    results = []
    for source in sources:
        config = json.loads(source["config"]) if source["config"] else {}
        adapter = AdapterRegistry.create(source["type"], config)
        
        if adapter:
            result = adapter.sync()
            results.append({
                "source": source["name"],
                "status": result.status,
                "found": result.assignments_found
            })
    
    conn.close()
    return jsonify(results)


# ============================================================
# PIPELINE API - Step-by-step pipeline control
# ============================================================

# Store pipeline state in memory (for demo - use DB in production)
pipeline_state = {
    "raw_data": None,
    "schema": None,
    "extracted": None,
    "normalized": None
}

@app.route("/api/pipeline/<step>", methods=["POST"])
def api_pipeline_step(step):
    """Run a specific pipeline step."""
    global pipeline_state
    data = request.get_json() or {}
    source = data.get("source", "github")
    
    if step == "scrape":
        # TIER 1: Scrape data from source
        import requests
        from bs4 import BeautifulSoup
        import time
        
        # Emit step started event
        socketio.emit('step_started', {
            'step': 'scrape',
            'source': source,
            'timestamp': datetime.now().isoformat()
        })
        
        if source == "github":
            url = "https://github.com/ITPNYU/ICM-2025-Code"
            
            socketio.emit('step_progress', {
                'step': 'scrape',
                'message': f'Fetching {url}...',
                'timestamp': datetime.now().isoformat()
            })
            
            start_time = time.time()
            resp = requests.get(url, headers={"User-Agent": "HWPipeline/1.0"})
            soup = BeautifulSoup(resp.text, 'html.parser')
            content = soup.find('article', class_='markdown-body')
            text = content.get_text(separator='\n', strip=True) if content else ""
            
            # Get links
            links = []
            for a in soup.find_all('a', href=True):
                if 'wiki' in a['href'].lower() and 'homework' in a['href'].lower():
                    links.append({"text": a.get_text(strip=True), "url": a['href']})
            
            duration = int((time.time() - start_time) * 1000)
            
            pipeline_state["raw_data"] = {
                "url": url,
                "text": text[:2000],
                "links": links[:10]
            }
            
            result = {
                "status": "success",
                "step": "scrape",
                "source": source,
                "text_length": len(text),
                "links_found": len(links),
                "preview": text[:200],
                "duration_ms": duration
            }
            
            # Emit step completed event
            socketio.emit('step_completed', {
                'step': 'scrape',
                'status': 'success',
                'source': source,
                'data_size': len(text),
                'summary': {
                    'text_length': len(text),
                    'links_found': len(links)
                },
                'duration_ms': duration,
                'timestamp': datetime.now().isoformat()
            })
            
            return jsonify(result)
        else:
            return jsonify({"status": "error", "message": f"Source {source} not implemented yet"})
    
    elif step == "discover":
        # TIER 2 PHASE 1: Schema Discovery
        if not pipeline_state["raw_data"]:
            return jsonify({"status": "error", "message": "Run scrape first"})
        
        import openai
        from dotenv import load_dotenv
        load_dotenv()
        
        client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        prompt = f"""Analyze this course page and discover its structure.

PAGE CONTENT:
{pipeline_state['raw_data']['text'][:4000]}

LINKS:
{json.dumps(pipeline_state['raw_data']['links'][:10], indent=2)}

Return JSON with:
{{
    "page_type": "syllabus|homework|wiki",
    "instructors": ["list of names"],
    "weeks": number,
    "homework_fields": ["title", "description", "due_date", ...],
    "homework_pages": ["urls to scrape"]
}}"""
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        
        schema = json.loads(response.choices[0].message.content)
        pipeline_state["schema"] = schema
        
        return jsonify({
            "status": "success",
            "step": "discover",
            "schema": schema
        })
    
    elif step == "extract":
        # TIER 2 PHASE 2: Structured Extraction
        if not pipeline_state["schema"]:
            return jsonify({"status": "error", "message": "Run discover first"})
        
        import openai
        client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        prompt = f"""Extract homework assignments from this content.

SCHEMA TO USE:
{json.dumps(pipeline_state['schema'], indent=2)}

CONTENT:
{pipeline_state['raw_data']['text'][:6000]}

Return JSON:
{{
    "assignments": [
        {{"title": "...", "description": "...", "week": 1, "due_date": "YYYY-MM-DD or null", "instructor": "..."}}
    ]
}}"""
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        
        extracted = json.loads(response.choices[0].message.content)
        pipeline_state["extracted"] = extracted
        
        return jsonify({
            "status": "success",
            "step": "extract",
            "assignments_found": len(extracted.get("assignments", [])),
            "sample": extracted.get("assignments", [])[:3]
        })
    
    elif step == "normalize":
        # TIER 3: Normalize to unified schema
        if not pipeline_state["extracted"]:
            return jsonify({"status": "error", "message": "Run extract first"})
        
        normalized = []
        for i, a in enumerate(pipeline_state["extracted"].get("assignments", [])):
            normalized.append({
                "id": f"github_icm_{i}_{a.get('title', '')[:20].replace(' ', '_').lower()}",
                "title": a.get("title", ""),
                "description": a.get("description", ""),
                "due_date": a.get("due_date"),
                "week_number": a.get("week"),
                "instructor": a.get("instructor", ""),
                "course_id": "ICM-2025-Code",
                "source_type": "github",
                "source_url": pipeline_state["raw_data"]["url"]
            })
        
        pipeline_state["normalized"] = normalized
        
        return jsonify({
            "status": "success",
            "step": "normalize",
            "assignments_normalized": len(normalized),
            "sample": normalized[:2]
        })
    
    elif step == "store":
        # TIER 4: Store in database
        if not pipeline_state["normalized"]:
            return jsonify({"status": "error", "message": "Run normalize first"})
        
        conn = get_db()
        stored = 0
        for a in pipeline_state["normalized"]:
            try:
                conn.execute("""
                    INSERT OR REPLACE INTO assignments 
                    (id, title, description, due_date, course_id, instructor, week_number, source_type, source_url, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    a["id"], a["title"], a["description"], a.get("due_date"),
                    a.get("course_id"), a.get("instructor"), a.get("week_number"),
                    a.get("source_type"), a.get("source_url"), datetime.now().isoformat()
                ))
                stored += 1
            except Exception as e:
                print(f"Store error: {e}")
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "status": "success",
            "step": "store",
            "assignments_stored": stored
        })
    
    else:
        return jsonify({"status": "error", "message": f"Unknown step: {step}"})


@app.route("/pipeline")
def pipeline_view():
    """Pipeline detailed view."""
    return render_template("pipeline.html", state=pipeline_state)


@app.route("/runs")
def runs_list():
    """List all pipeline runs."""
    return render_template("runs.html")


# ============================================================
# API ROUTES - Pipeline Runs
# ============================================================

@app.route("/api/runs", methods=["GET"])
def api_get_runs():
    """Get all pipeline runs."""
    conn = get_db()
    
    # Get query parameters for filtering
    source_type = request.args.get("source_type")
    status = request.args.get("status")
    limit = request.args.get("limit", 50, type=int)
    
    query = "SELECT * FROM pipeline_runs WHERE 1=1"
    params = []
    
    if source_type:
        query += " AND source_type = ?"
        params.append(source_type)
    
    if status:
        query += " AND status = ?"
        params.append(status)
    
    query += " ORDER BY started_at DESC LIMIT ?"
    params.append(limit)
    
    runs = conn.execute(query, params).fetchall()
    conn.close()
    
    return jsonify([dict(run) for run in runs])


@app.route("/api/runs/<int:run_id>", methods=["GET"])
def api_get_run(run_id):
    """Get detailed information about a specific run."""
    conn = get_db()
    
    # Get run details
    run = conn.execute("SELECT * FROM pipeline_runs WHERE id = ?", (run_id,)).fetchone()
    
    if not run:
        conn.close()
        return jsonify({"error": "Run not found"}), 404
    
    # Get all steps for this run
    steps = conn.execute("""
        SELECT * FROM pipeline_steps 
        WHERE run_id = ? 
        ORDER BY started_at ASC
    """, (run_id,)).fetchall()
    
    conn.close()
    
    return jsonify({
        "run": dict(run),
        "steps": [dict(step) for step in steps]
    })


@app.route("/api/runs/<int:run_id>/steps/<step_name>", methods=["GET"])
def api_get_step(run_id, step_name):
    """Get detailed information about a specific step."""
    conn = get_db()
    
    step = conn.execute("""
        SELECT * FROM pipeline_steps 
        WHERE run_id = ? AND step_name = ?
    """, (run_id, step_name)).fetchone()
    
    if not step:
        conn.close()
        return jsonify({"error": "Step not found"}), 404
    
    # Get transformations for this step
    transformations = conn.execute("""
        SELECT * FROM field_transformations 
        WHERE step_id = ?
    """, (step["id"],)).fetchall()
    
    conn.close()
    
    return jsonify({
        "step": dict(step),
        "transformations": [dict(t) for t in transformations]
    })


@app.route("/api/runs/<int:run_id>/diff/<step_name>", methods=["GET"])
def api_get_step_diff(run_id, step_name):
    """Get before/after diff for a step."""
    conn = get_db()
    
    step = conn.execute("""
        SELECT input_snapshot, output_snapshot, inferences
        FROM pipeline_steps 
        WHERE run_id = ? AND step_name = ?
    """, (run_id, step_name)).fetchone()
    
    conn.close()
    
    if not step:
        return jsonify({"error": "Step not found"}), 404
    
    # Parse snapshots
    before = json.loads(step["input_snapshot"]) if step["input_snapshot"] else {}
    after = json.loads(step["output_snapshot"]) if step["output_snapshot"] else {}
    
    # Generate diff
    diff = generate_diff(before, after)
    
    # Add inference information if available
    if step["inferences"]:
        inferences = json.loads(step["inferences"])
        diff["inferences"] = inferences
    
    return jsonify({
        "before": before,
        "after": after,
        "diff": diff
    })


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    print("=" * 50)
    print("HOMEWORK PIPELINE CONSOLE")
    print("=" * 50)
    print(f"\n🌐 Open: http://localhost:5000\n")
    print("✅ Socket.IO enabled for real-time updates\n")
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)
