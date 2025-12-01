"""
Homework Pipeline Console
-------------------------
Web-based admin interface for managing the homework pipeline.
"""

import os
import sys
import json
import logging
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_cors import CORS
from flask_socketio import SocketIO, emit

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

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
from utils import generate_diff, LearningApplier, generate_questions_for_run

# Initialize Flask
app = Flask(__name__)
CORS(app)

# Initialize Socket.IO for real-time updates
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "pipeline.db")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))


@contextmanager
def get_db():
    """Get database connection with context manager for safe cleanup."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def get_db_connection():
    """Get database connection (legacy - prefer get_db context manager)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database."""
    with get_db() as conn:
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
        
        -- AI Questions (Phase 12: Proactive Learning)
        CREATE TABLE IF NOT EXISTS ai_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            run_id INTEGER NOT NULL,
            question_type TEXT NOT NULL,
            question_text TEXT NOT NULL,
            context TEXT,
            options TEXT,
            status TEXT DEFAULT 'pending',
            user_answer TEXT,
            confidence_before REAL,
            answered_at TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (source_id) REFERENCES sources(id),
            FOREIGN KEY (run_id) REFERENCES pipeline_runs(id)
        );
        
        -- Source-specific learnings from answered questions
        CREATE TABLE IF NOT EXISTS source_learnings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            question_id INTEGER,
            learning_type TEXT NOT NULL,
            description TEXT,
            pattern TEXT,
            example_input TEXT,
            example_output TEXT,
            confidence REAL DEFAULT 0.5,
            times_applied INTEGER DEFAULT 0,
            success_count INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            last_used_at TEXT,
            FOREIGN KEY (source_id) REFERENCES sources(id),
            FOREIGN KEY (question_id) REFERENCES ai_questions(id)
        );
        
        -- Indexes for better query performance
        CREATE INDEX IF NOT EXISTS idx_runs_source ON pipeline_runs(source_id);
        CREATE INDEX IF NOT EXISTS idx_runs_status ON pipeline_runs(status);
        CREATE INDEX IF NOT EXISTS idx_steps_run ON pipeline_steps(run_id);
        CREATE INDEX IF NOT EXISTS idx_steps_status ON pipeline_steps(status);
        CREATE INDEX IF NOT EXISTS idx_assignments_due ON assignments(due_date);
        CREATE INDEX IF NOT EXISTS idx_assignments_source ON assignments(source_type);
        
        -- Persistent pipeline state (survives restarts)
        CREATE TABLE IF NOT EXISTS pipeline_state_store (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            raw_data TEXT,
            schema TEXT,
            extracted TEXT,
            normalized TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Insert default row if not exists
        INSERT OR IGNORE INTO pipeline_state_store (id) VALUES (1);
        """)
        conn.commit()
    logger.info("Database initialized successfully")


def save_pipeline_state():
    """Save pipeline state to database for persistence."""
    with get_db() as conn:
        conn.execute("""
            UPDATE pipeline_state_store SET
                raw_data = ?,
                schema = ?,
                extracted = ?,
                normalized = ?,
                updated_at = datetime('now')
            WHERE id = 1
        """, (
            json.dumps(pipeline_state.get("raw_data")) if pipeline_state.get("raw_data") else None,
            json.dumps(pipeline_state.get("schema")) if pipeline_state.get("schema") else None,
            json.dumps(pipeline_state.get("extracted")) if pipeline_state.get("extracted") else None,
            json.dumps(pipeline_state.get("normalized")) if pipeline_state.get("normalized") else None
        ))
        conn.commit()
    logger.info("Pipeline state saved to database")


def load_pipeline_state():
    """Load pipeline state from database on startup."""
    global pipeline_state
    with get_db() as conn:
        row = conn.execute("SELECT raw_data, schema, extracted, normalized FROM pipeline_state_store WHERE id = 1").fetchone()
        if row:
            pipeline_state["raw_data"] = json.loads(row[0]) if row[0] else None
            pipeline_state["schema"] = json.loads(row[1]) if row[1] else None
            pipeline_state["extracted"] = json.loads(row[2]) if row[2] else None
            pipeline_state["normalized"] = json.loads(row[3]) if row[3] else None
            logger.info("Pipeline state loaded from database")


# Initialize DB on startup
init_db()


# ============================================================
# HELPER FUNCTIONS - Pipeline Run Tracking
# ============================================================

def create_run(source_id: int, source_type: str, source_name: str, source_url: Optional[str] = None) -> int:
    """Create a new pipeline run and return its ID."""
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO pipeline_runs (source_id, source_type, source_name, source_url, status, started_at)
            VALUES (?, ?, ?, ?, 'running', datetime('now'))
        """, (source_id, source_type, source_name, source_url))
        run_id = cursor.lastrowid
        conn.commit()
        logger.info(f"Created pipeline run {run_id} for source {source_name}")
        return run_id


def update_run(run_id: int, status: Optional[str] = None, assignments_found: Optional[int] = None, 
               assignments_stored: Optional[int] = None, errors: Optional[List[str]] = None) -> None:
    """Update a pipeline run."""
    with get_db() as conn:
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


def create_step(run_id: int, step_name: str) -> int:
    """Create a new pipeline step and return its ID."""
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO pipeline_steps (run_id, step_name, status, started_at)
            VALUES (?, ?, 'running', datetime('now'))
        """, (run_id, step_name))
        step_id = cursor.lastrowid
        conn.commit()
        return step_id


def update_step(step_id: int, status: Optional[str] = None, input_snapshot: Any = None, 
                output_snapshot: Any = None, input_size: Optional[int] = None, 
                output_size: Optional[int] = None, llm_model: Optional[str] = None, 
                llm_prompt: Optional[str] = None, llm_response: Optional[str] = None, 
                llm_tokens_in: Optional[int] = None, llm_tokens_out: Optional[int] = None, 
                llm_cost: Optional[float] = None, inferences: Any = None, 
                ai_insights: Any = None, error_message: Optional[str] = None) -> None:
    """Update a pipeline step."""
    with get_db() as conn:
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
            params.append(llm_prompt[:10000])
        
        if llm_response:
            updates.append("llm_response = ?")
            params.append(llm_response[:10000])
        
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


def store_transformation(step_id: int, change_type: str, field_name: str, 
                         old_value: Any = None, new_value: Any = None, 
                         reasoning: Optional[str] = None) -> None:
    """Store a field transformation."""
    with get_db() as conn:
        conn.execute("""
            INSERT INTO field_transformations (step_id, change_type, field_name, old_value, new_value, reasoning)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (step_id, change_type, field_name, 
              str(old_value)[:1000] if old_value else None,
              str(new_value)[:1000] if new_value else None,
              reasoning))
        conn.commit()


# ============================================================
# ROUTES - Dashboard
# ============================================================

@app.route("/")
def dashboard():
    """Main dashboard."""
    with get_db() as conn:
        stats = {
            "total_assignments": conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0],
            "total_sources": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
            "upcoming": conn.execute(
                "SELECT COUNT(*) FROM assignments WHERE due_date >= date('now') AND due_date <= date('now', '+7 days')"
            ).fetchone()[0],
        }
        recent = conn.execute(
            "SELECT * FROM assignments ORDER BY created_at DESC LIMIT 10"
        ).fetchall()
        sources = conn.execute("SELECT * FROM sources").fetchall()
    
    return render_template("dashboard.html", stats=stats, recent=recent, sources=sources)


# ============================================================
# ROUTES - Sources
# ============================================================

@app.route("/sources")
def sources_list():
    """List all data sources."""
    with get_db() as conn:
        sources = conn.execute("SELECT * FROM sources").fetchall()
    
    adapters = AdapterRegistry.list_all()
    return render_template("sources.html", sources=sources, adapters=adapters)


@app.route("/sources/add")
def sources_add_form():
    """Show add source form."""
    return render_template("source_add.html")


@app.route("/api/sources", methods=["POST"])
def sources_add():
    """Add a new data source."""
    name = request.form.get("name", "").strip()
    source_type = request.form.get("type", "").strip()
    
    if not name or not source_type:
        return jsonify({"error": "Name and type required"}), 400
    
    # Start with provided config JSON if present
    config_str = request.form.get("config", "").strip()
    config: Dict[str, Any] = {}
    if config_str:
        try:
            config = json.loads(config_str)
        except Exception:
            # Ignore malformed config; continue with empty/default
            config = {}
    
    # Merge simple fields
    url = request.form.get("url", "").strip()
    if url:
        config.setdefault("url", url)
        # Map to adapter-specific key for GitHub sources
        if source_type in ("github_itp", "github"):
            config.setdefault("repo_url", url)
    
    enabled = request.form.get("enabled") == "on"
    config["enabled"] = enabled
    
    with get_db() as conn:
        conn.execute("""
            INSERT INTO sources (name, type, config, enabled)
            VALUES (?, ?, ?, ?)
        """, (name, source_type, json.dumps(config), enabled))
        conn.commit()
    
    logger.info(f"Added source: {name} ({source_type})")
    return redirect(url_for("sources_list"))


@app.route("/api/sources/<int:source_id>", methods=["DELETE"])
def sources_delete(source_id: int):
    """Delete a data source and its associated data."""
    with get_db() as conn:
        # Check if source exists
        source = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
        if not source:
            return jsonify({"error": "Source not found"}), 404
        
        source_name = source["name"]
        
        # Delete related questions and learnings
        conn.execute("DELETE FROM ai_questions WHERE source_id = ?", (source_id,))
        conn.execute("DELETE FROM source_learnings WHERE source_id = ?", (source_id,))
        
        # Delete the source
        conn.execute("DELETE FROM sources WHERE id = ?", (source_id,))
        conn.commit()
    
    logger.info(f"Deleted source: {source_name} (id={source_id})")
    return jsonify({"status": "deleted", "source_id": source_id, "name": source_name})


@app.route("/api/sources/check-duplicate", methods=["POST"])
def sources_check_duplicate():
    """Check if a source with same URL/config already exists."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    
    url = data.get("url", "").strip()
    name = data.get("name", "").strip()
    source_type = data.get("type", "").strip()
    
    with get_db() as conn:
        duplicates = []
        
        # Check by URL in config
        if url:
            sources = conn.execute("SELECT * FROM sources").fetchall()
            for s in sources:
                config = json.loads(s["config"]) if s["config"] else {}
                if config.get("url", "").strip() == url or config.get("repo_url", "").strip() == url:
                    duplicates.append({
                        "id": s["id"],
                        "name": s["name"],
                        "type": s["type"],
                        "reason": "Same URL"
                    })
        
        # Check by exact name
        if name:
            existing = conn.execute(
                "SELECT * FROM sources WHERE name = ? AND type = ?", 
                (name, source_type)
            ).fetchall()
            for s in existing:
                if not any(d["id"] == s["id"] for d in duplicates):
                    duplicates.append({
                        "id": s["id"],
                        "name": s["name"],
                        "type": s["type"],
                        "reason": "Same name"
                    })
    
    return jsonify({
        "has_duplicates": len(duplicates) > 0,
        "duplicates": duplicates
    })


@app.route("/api/sources/cleanup-duplicates", methods=["POST"])
def sources_cleanup_duplicates():
    """Find and remove duplicate sources, keeping the oldest one."""
    with get_db() as conn:
        sources = conn.execute("SELECT * FROM sources ORDER BY created_at ASC").fetchall()
        
        seen_urls = {}
        duplicates_removed = []
        
        for source in sources:
            config = json.loads(source["config"]) if source["config"] else {}
            url = config.get("url", "") or config.get("repo_url", "")
            
            if url:
                key = f"{source['type']}:{url}"
                if key in seen_urls:
                    # This is a duplicate - delete it
                    conn.execute("DELETE FROM ai_questions WHERE source_id = ?", (source["id"],))
                    conn.execute("DELETE FROM source_learnings WHERE source_id = ?", (source["id"],))
                    conn.execute("DELETE FROM sources WHERE id = ?", (source["id"],))
                    duplicates_removed.append({
                        "id": source["id"],
                        "name": source["name"],
                        "kept_id": seen_urls[key]
                    })
                else:
                    seen_urls[key] = source["id"]
        
        conn.commit()
    
    logger.info(f"Cleaned up {len(duplicates_removed)} duplicate sources")
    return jsonify({
        "duplicates_removed": len(duplicates_removed),
        "details": duplicates_removed
    })


@app.route("/sources/<int:source_id>/sync", methods=["POST"])
def sources_sync(source_id):
    """Sync a data source - redirects to unified pipeline."""
    # This route now uses the unified pipeline system
    # Redirect to the API endpoint
    return redirect(url_for('api_sync_source', source_id=source_id), code=307)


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
    with get_db() as conn:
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
    
    return render_template("assignments.html", 
                          assignments=assignments, 
                          instructors=instructors,
                          weeks=weeks,
                          sources=sources)


@app.route("/assignments/<assignment_id>")
def assignment_detail(assignment_id):
    """View assignment details."""
    with get_db() as conn:
        assignment = conn.execute("SELECT * FROM assignments WHERE id = ?", (assignment_id,)).fetchone()
    
    if not assignment:
        return "Assignment not found", 404
    
    return render_template("assignment_detail.html", assignment=assignment)


# ============================================================
# ROUTES - Calendar
# ============================================================

@app.route("/calendar")
def calendar_view():
    """Calendar view of assignments."""
    with get_db() as conn:
        assignments = conn.execute(
            "SELECT * FROM assignments WHERE due_date IS NOT NULL ORDER BY due_date"
        ).fetchall()
    
    return render_template("calendar.html", assignments=assignments)


@app.route("/calendar/export.ics")
def calendar_export():
    """Export as ICS file with deduplication."""
    with get_db() as conn:
        assignments = conn.execute("SELECT * FROM assignments WHERE due_date IS NOT NULL ORDER BY due_date").fetchall()
    
    # Deduplicate: same title + same due date = same assignment
    seen = {}
    unique_assignments = []
    duplicates_skipped = 0
    
    for a in assignments:
        # Create a key for deduplication
        title_normalized = a["title"].lower().strip()
        key = f"{title_normalized}:{a['due_date']}"
        
        if key not in seen:
            seen[key] = a["id"]
            unique_assignments.append(a)
        else:
            duplicates_skipped += 1
            logger.debug(f"Calendar: skipping duplicate '{a['title']}' (matches {seen[key]})")
    
    if duplicates_skipped > 0:
        logger.info(f"Calendar export: skipped {duplicates_skipped} duplicate assignments")
    
    # Generate ICS
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//HW Pipeline//EN",
        "X-WR-CALNAME:Homework Pipeline",
    ]
    
    for a in unique_assignments:
        if a["due_date"]:
            date_str = a["due_date"].replace("-", "")
            lines.extend([
                "BEGIN:VEVENT",
                f"UID:{a['id']}@hwpipeline",
                f"DTSTART;VALUE=DATE:{date_str}",
                f"SUMMARY:{a['title']}",
                f"DESCRIPTION:{(a['description'][:200] if a['description'] else '').replace(chr(10), ' ')}",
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
    with get_db() as conn:
        assignments = conn.execute("SELECT * FROM assignments").fetchall()
    
    return jsonify([dict(a) for a in assignments])


@app.route("/api/sync/<int:source_id>", methods=["POST"])
def api_sync_source(source_id: int):
    """API: Sync a specific source using the unified AI pipeline.
    
    This runs: scrape → discover → extract → normalize → store
    All through the AI-driven pipeline system.
    """
    global pipeline_state
    
    with get_db() as conn:
        source = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
        
        if not source:
            return jsonify({"status": "error", "message": "Source not found"}), 404
        
        source_name = source["name"]
        source_type = source["type"]
        
    # Store source info in pipeline state
    pipeline_state["source_id"] = source_id
    pipeline_state["source_name"] = source_name
    
    # Emit start event
    socketio.emit('step_progress', {
        'step': 'sync',
        'message': f'Starting sync for {source_name}...',
        'timestamp': datetime.now().isoformat()
    })
    
    # Run pipeline steps sequentially
    steps = ['scrape', 'discover', 'extract', 'normalize', 'store']
    results = {"source": source_name, "source_id": source_id, "steps": {}}
    
    for step in steps:
        try:
            # Call internal pipeline step handler
            with app.test_request_context(json={"source": "github", "source_id": source_id}):
                result = api_pipeline_step(step)
                result_data = result.get_json()
                results["steps"][step] = {"status": result_data.get("status", "error")}
                
                if result_data.get("status") != "success":
                    results["status"] = "error"
                    results["message"] = f"Step {step} failed: {result_data.get('message', 'Unknown error')}"
                    break
        except Exception as e:
            logger.error(f"Pipeline step {step} failed: {e}")
            results["status"] = "error"
            results["message"] = f"Step {step} failed: {str(e)}"
            break
    else:
        # All steps completed successfully
        results["status"] = "success"
        results["assignments_stored"] = results["steps"].get("store", {}).get("stored", 0)
    
    # Update source last_sync
    with get_db() as conn:
        conn.execute(
            "UPDATE sources SET last_sync = ? WHERE id = ?",
            (datetime.now().isoformat(), source_id)
        )
        conn.commit()
    
    return jsonify(results)


@app.route("/api/sync/all", methods=["POST"])
def api_sync_all():
    """API: Sync all enabled sources using the unified pipeline."""
    with get_db() as conn:
        sources = conn.execute("SELECT * FROM sources WHERE enabled = 1").fetchall()
    
    results = []
    for source in sources:
        # Call single source sync
        try:
            with app.test_request_context(method='POST'):
                result = api_sync_source(source["id"])
                results.append(result.get_json())
        except Exception as e:
            results.append({
                "source": source["name"],
                "status": "error", 
                "message": str(e)
            })
    
    return jsonify(results)


# ============================================================
# PIPELINE API - Step-by-step pipeline control
# ============================================================

# Store pipeline state in memory (persisted to DB)
pipeline_state = {
    "raw_data": None,
    "schema": None,
    "extracted": None,
    "normalized": None
}

# Load any saved state from previous runs
load_pipeline_state()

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
            # Start with known ITP org - AI will discover courses
            base_org = "https://github.com/ITPNYU"
            headers = {"User-Agent": "HWPipeline/1.0"}
            
            # First, discover what courses exist in the org
            socketio.emit('step_progress', {
                'step': 'scrape',
                'message': 'Discovering ITP courses...',
                'timestamp': datetime.now().isoformat()
            })
            
            # Check for current year ICM repos (Code and Media)
            import openai
            from dotenv import load_dotenv
            load_dotenv()
            client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
            # Try to find related course repos
            course_repos = []
            potential_repos = [
                "ICM-2025-Code",
                "ICM-2025-Media", 
                "ICM-2024-Code",
                "ICM-2024-Media"
            ]
            
            for repo_name in potential_repos:
                try:
                    check_url = f"https://github.com/ITPNYU/{repo_name}"
                    check_resp = requests.head(check_url, headers=headers, timeout=5)
                    if check_resp.status_code == 200:
                        course_repos.append({"name": repo_name, "url": check_url})
                        logger.info(f"Found course repo: {repo_name}")
                except:
                    pass
            
            if not course_repos:
                course_repos = [{"name": "ICM-2025-Code", "url": "https://github.com/ITPNYU/ICM-2025-Code"}]
            
            socketio.emit('step_progress', {
                'step': 'scrape',
                'message': f'Found {len(course_repos)} course repos: {", ".join(r["name"] for r in course_repos)}',
                'timestamp': datetime.now().isoformat()
            })
            
            # Process each course repo
            all_sections = []
            all_links = []
            main_text = ""
            
            start_time = time.time()
            
            # Process each course repo
            for course in course_repos:
                url = course["url"]
                course_name = course["name"]
                
                socketio.emit('step_progress', {
                    'step': 'scrape',
                    'message': f'Fetching {course_name}...',
                    'timestamp': datetime.now().isoformat()
                })
                
                resp = requests.get(url, headers=headers)
                soup = BeautifulSoup(resp.text, 'html.parser')
                content = soup.find('article', class_='markdown-body')
                course_text = content.get_text(separator='\n', strip=True) if content else ""
                main_text += f"\n=== {course_name} ===\n{course_text}\n"
                
                # Get relevant links from this course
                relevant_links = []
                for a in soup.find_all('a', href=True):
                    href = a['href']
                    link_text = a.get_text(strip=True)
                    full_url = href if href.startswith('http') else f"https://github.com{href}"
                    link_data = {"text": link_text, "url": full_url, "course": course_name}
                    all_links.append(link_data)
                    
                    href_lower = href.lower()
                    if any(kw in href_lower for kw in ['homework', 'assignment', 'syllabus', 'wiki', 'week']):
                        relevant_links.append(link_data)
                
                socketio.emit('step_progress', {
                    'step': 'scrape',
                    'message': f'{course_name}: Found {len(relevant_links)} relevant links. Using AI...',
                    'timestamp': datetime.now().isoformat()
                })
                
                # Use AI to identify homework pages for this course
                ai_prompt = f"""From this list of links for {course_name}, select ONLY the ones that lead to homework/assignment pages.

LINKS ON PAGE:
{json.dumps(relevant_links, indent=2)}

RULES:
1. You MUST select URLs exactly as they appear in the list above - do NOT modify or make up URLs
2. Select links that contain actual homework assignments for students
3. EXCLUDE: discussion pages, Q&A, old archives, external sites
4. INCLUDE: homework pages, syllabus, assignment pages

Return JSON with EXACT URLs from the list:
{{
    "homework_pages": [
        {{"url": "EXACT url from list above", "text": "link text", "instructor": "name if detectable", "section": "number if detectable", "reason": "brief reason"}}
    ],
    "pattern_discovered": "URL pattern you noticed",
    "total_found": number
}}"""
                
                try:
                    ai_response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[{"role": "user", "content": ai_prompt}],
                        response_format={"type": "json_object"}
                    )
                    ai_result = json.loads(ai_response.choices[0].message.content)
                    homework_links = ai_result.get("homework_pages", [])
                    pattern_found = ai_result.get("pattern_discovered", "unknown")
                    logger.info(f"{course_name} - AI pattern: {pattern_found}, found {len(homework_links)} pages")
                except Exception as e:
                    logger.error(f"AI link analysis failed for {course_name}: {e}")
                    homework_links = []
                
                # Fetch each homework page for this course
                for i, hw in enumerate(homework_links):
                    hw_url = hw.get("url", "")
                    hw_instructor = hw.get("instructor", "Unknown")
                    hw_section = hw.get("section", str(i+1).zfill(2))
                    
                    socketio.emit('step_progress', {
                        'step': 'scrape',
                        'message': f'{course_name}: Fetching {hw_instructor} ({hw_section})... [{i+1}/{len(homework_links)}]',
                        'timestamp': datetime.now().isoformat()
                    })
                    
                    try:
                        page_resp = requests.get(hw_url, headers=headers, timeout=15)
                        page_soup = BeautifulSoup(page_resp.text, 'html.parser')
                        page_content = page_soup.find('article', class_='markdown-body') or page_soup.find('div', class_='markdown-body')
                        page_text = page_content.get_text(separator='\n', strip=True) if page_content else ""
                        
                        all_sections.append({
                            "url": hw_url,
                            "instructor": hw_instructor,
                            "section": hw_section,
                            "course": course_name,
                            "text": page_text,
                            "ai_reason": hw.get("reason", "")
                        })
                        logger.info(f"Scraped: {course_name} - {hw_instructor} section {hw_section}: {len(page_text)} chars")
                    except Exception as e:
                        logger.warning(f"Failed to scrape {hw_url}: {e}")
            
            duration = int((time.time() - start_time) * 1000)
            
            # Store full data from all courses
            pipeline_state["raw_data"] = {
                "url": "https://github.com/ITPNYU",
                "text": main_text,
                "links": all_links[:50],
                "sections": all_sections,
                "sections_count": len(all_sections),
                "courses_found": [c["name"] for c in course_repos]
            }
            save_pipeline_state()  # Persist to database
            
            instructors = list(set(s["instructor"] for s in all_sections))
            courses = list(set(s.get("course", "unknown") for s in all_sections))
            
            result = {
                "status": "success",
                "step": "scrape",
                "source": source,
                "text_length": len(main_text),
                "sections_scraped": len(all_sections),
                "courses_found": courses,
                "instructors": instructors,
                "duration_ms": duration
            }
            
            socketio.emit('step_completed', {
                'step': 'scrape',
                'status': 'success',
                'source': source,
                'data_size': len(main_text),
                'summary': f'courses: {len(courses)}, sections: {len(all_sections)}, instructors: {",".join(instructors)}',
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
        
        try:
            import openai
            from dotenv import load_dotenv
            load_dotenv()
            
            socketio.emit('step_started', {
                'step': 'discover',
                'source': source,
                'timestamp': datetime.now().isoformat()
            })
            
            socketio.emit('step_progress', {
                'step': 'discover',
                'message': 'Analyzing course structure...',
                'timestamp': datetime.now().isoformat()
            })
            
            # Get sections from scrape step
            sections = pipeline_state['raw_data'].get('sections', [])
            sections_info = [{"section": s.get("section"), "instructor": s.get("instructor")} for s in sections if isinstance(s, dict)]
            
            client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
            prompt = f"""Analyze this course structure.

MAIN PAGE:
{pipeline_state['raw_data'].get('text', '')[:2000]}

SECTIONS FOUND ({len(sections_info)}):
{json.dumps(sections_info, indent=2)}

Return JSON:
{{
    "course_name": "course name",
    "instructors": ["list"],
    "total_sections": {len(sections_info)},
    "weeks_per_section": 7,
    "homework_fields": ["title", "description", "week_number", "resources"]
}}"""
            
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            
            schema = json.loads(response.choices[0].message.content)
            # Store sections data for extract step
            schema["_sections_data"] = sections
            pipeline_state["schema"] = schema
            save_pipeline_state()  # Persist to database
            
            socketio.emit('step_completed', {
                'step': 'discover',
                'status': 'success',
                'source': source,
                'sections_found': len(sections),
                'timestamp': datetime.now().isoformat()
            })
            
            return jsonify({
                "status": "success",
                "step": "discover",
                "schema": {k: v for k, v in schema.items() if not k.startswith('_')},
                "sections_found": len(sections)
            })
            
        except Exception as e:
            logger.error(f"Discover step error: {e}")
            return jsonify({
                "status": "error",
                "step": "discover",
                "message": str(e)
            }), 500
    
    elif step == "extract":
        # TIER 2 PHASE 2: Structured Extraction - Process ALL sections
        if not pipeline_state["schema"]:
            return jsonify({"status": "error", "message": "Run discover first"})
        
        try:
            import openai
            from dotenv import load_dotenv
            load_dotenv()
            
            socketio.emit('step_started', {
                'step': 'extract',
                'source': source,
                'timestamp': datetime.now().isoformat()
            })
            
            client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
            # Get sections from schema or raw_data
            sections = pipeline_state["schema"].get("_sections_data", [])
            if not sections:
                sections = pipeline_state["raw_data"].get("sections", [])
            
            if not sections:
                return jsonify({"status": "error", "message": "No sections to extract"})
            
            all_assignments = []
            
            # ================================================================
            # AI-MANAGED EXTRACTION: Three-phase approach to prevent data loss
            # ================================================================
            
            for i, section in enumerate(sections):
                if not isinstance(section, dict):
                    continue
                    
                sec_num = section.get("section", "unknown")
                sec_instructor = section.get("instructor", "Unknown")
                sec_text = section.get("text", "")
                sec_url = section.get("url", "")
                sec_course = section.get("course", "ICM-2025-Code")
                
                if not sec_text:
                    continue
                
                socketio.emit('step_progress', {
                    'step': 'extract',
                    'message': f'[Phase 1] Mapping content for {sec_instructor}... [{i+1}/{len(sections)}]',
                    'timestamp': datetime.now().isoformat()
                })
                
                # ============================================================
                # PHASE 1: Content Mapping - AI scans full content structure
                # ============================================================
                mapping_prompt = f"""Analyze this homework page and identify ALL weeks present.
Section {sec_num} taught by {sec_instructor}, Course: {sec_course}

Content length: {len(sec_text)} characters

FULL CONTENT (scan for all week numbers mentioned):
{sec_text}

TASK: Identify every week number mentioned in this content.
Return JSON:
{{
    "weeks_found": [1, 2, 3, ...],  // List ALL week numbers you find
    "total_weeks": 7,
    "content_summary": "Brief description of what content exists"
}}"""
                
                try:
                    # Phase 1: Map content structure
                    map_response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[{"role": "user", "content": mapping_prompt}],
                        response_format={"type": "json_object"}
                    )
                    content_map = json.loads(map_response.choices[0].message.content)
                    weeks_found = content_map.get("weeks_found", [])
                    
                    logger.info(f"Phase 1: {sec_instructor} has weeks {weeks_found}")
                    
                    socketio.emit('step_progress', {
                        'step': 'extract',
                        'message': f'[Phase 2] Extracting {len(weeks_found)} weeks for {sec_instructor}...',
                        'timestamp': datetime.now().isoformat()
                    })
                    
                    # ============================================================
                    # PHASE 2: Targeted Extraction - Extract each week specifically
                    # ============================================================
                    section_assignments = []
                    
                    # Send full content but ask for specific weeks to ensure nothing missed
                    extract_prompt = f"""Extract homework assignments for ALL weeks from this ITP course section.
Section {sec_num} taught by {sec_instructor}, Course: {sec_course}

CONTEXT: Fall 2025 semester at NYU ITP. Semester starts September 2, 2025.

YOU MUST EXTRACT ASSIGNMENTS FOR THESE WEEKS: {weeks_found}
(These weeks were identified in the content - do not skip any!)

FULL PAGE CONTENT:
{sec_text}

INSTRUCTIONS:
1. Extract assignment for EVERY week in the list above: {weeks_found}
2. For assigned_date:
   - FIRST: Look for explicit dates (e.g., "September 16", "Oct 7")
   - IF NO DATE: Calculate from week number (Sept 2 + (week-1)*7 days)
3. Set date_source to "explicit" or "calculated"

Return JSON with one assignment per week found:
{{
    "assignments": [
        {{
            "title": "Week N: [assignment title]", 
            "description": "[what to do]", 
            "week_number": N, 
            "assigned_date": "YYYY-MM-DD",
            "date_source": "calculated"
        }}
    ],
    "weeks_extracted": [1, 2, 3, ...]
}}"""
                    
                    extract_response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[{"role": "user", "content": extract_prompt}],
                        response_format={"type": "json_object"}
                    )
                    
                    result = json.loads(extract_response.choices[0].message.content)
                    assignments = result.get("assignments", [])
                    weeks_extracted = result.get("weeks_extracted", [a.get("week_number") for a in assignments])
                    
                    # ============================================================
                    # PHASE 3: Completeness Validation - Check for missed weeks
                    # ============================================================
                    missed_weeks = set(weeks_found) - set(weeks_extracted)
                    
                    if missed_weeks:
                        socketio.emit('step_progress', {
                            'step': 'extract',
                            'message': f'[Phase 3] Recovering {len(missed_weeks)} missed weeks for {sec_instructor}...',
                            'timestamp': datetime.now().isoformat()
                        })
                        
                        # Targeted recovery for missed weeks
                        recovery_prompt = f"""I need to extract assignments for SPECIFIC WEEKS that were missed.
Section {sec_num} taught by {sec_instructor}

MISSING WEEKS TO FIND: {list(missed_weeks)}

Search the content carefully for these specific weeks:
{sec_text}

Return JSON with assignments ONLY for the missing weeks:
{{
    "assignments": [
        {{"title": "Week N: ...", "description": "...", "week_number": N, "assigned_date": "YYYY-MM-DD", "date_source": "calculated"}}
    ]
}}"""
                        
                        recovery_response = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=[{"role": "user", "content": recovery_prompt}],
                            response_format={"type": "json_object"}
                        )
                        recovery_result = json.loads(recovery_response.choices[0].message.content)
                        recovered = recovery_result.get("assignments", [])
                        assignments.extend(recovered)
                        logger.info(f"Phase 3: Recovered {len(recovered)} assignments for weeks {missed_weeks}")
                    
                    # Add section metadata to all assignments
                    for a in assignments:
                        a["instructor"] = sec_instructor
                        a["section"] = sec_num
                        a["source_url"] = sec_url
                        a["course"] = sec_course
                    
                    all_assignments.extend(assignments)
                    logger.info(f"Extracted {len(assignments)} assignments from {sec_instructor} (weeks: {sorted(set(a.get('week_number',0) for a in assignments))})")
                    
                except Exception as e:
                    logger.error(f"Failed to extract section {sec_num}: {e}")
                    continue
            
            extracted = {"assignments": all_assignments}
            pipeline_state["extracted"] = extracted
            save_pipeline_state()  # Persist to database
            
            # Generate questions for uncertain extractions
            source_id = request.json.get('source_id') if request.is_json else pipeline_state.get('source_id', 1)
            run_id = pipeline_state.get('run_id', 1)
            
            questions = generate_questions_for_run(
                source_id=source_id,
                run_id=run_id,
                raw_data=pipeline_state['raw_data'].get('text', ''),
                extracted_data=extracted,
                confidence=0.6
            )
            
            if questions:
                with get_db() as conn:
                    for q in questions:
                        conn.execute("""
                            INSERT INTO ai_questions 
                            (source_id, run_id, question_type, question_text, context, options, status, confidence_before, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (q['source_id'], q['run_id'], q['question_type'], q['question_text'], 
                              q['context'], q['options'], q['status'], q['confidence_before'], q['created_at']))
                    conn.commit()
                socketio.emit('new_questions', {'count': len(questions), 'source_id': source_id})
            
            socketio.emit('step_completed', {
                'step': 'extract',
                'status': 'success',
                'source': source,
                'assignments_found': len(all_assignments),
                'timestamp': datetime.now().isoformat()
            })
            
            return jsonify({
                "status": "success",
                "step": "extract",
                "assignments_found": len(all_assignments),
                "sections_processed": len(sections),
                "sample": all_assignments[:3],
                "questions_generated": len(questions) if questions else 0
            })
            
        except Exception as e:
            logger.error(f"Extract step error: {e}")
            socketio.emit('step_completed', {
                'step': 'extract',
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return jsonify({
                "status": "error",
                "step": "extract",
                "message": str(e)
            }), 500
    
    elif step == "normalize":
        # TIER 3: Normalize to unified schema
        if not pipeline_state["extracted"]:
            return jsonify({"status": "error", "message": "Run extract first"})
        
        normalized = []
        for i, a in enumerate(pipeline_state["extracted"].get("assignments", [])):
            section = a.get("section", "00")
            week = a.get("week_number") or a.get("week", 0)
            # Use assigned_date (from AI) as due_date for calendar, fallback to due_date if present
            assigned_date = a.get("assigned_date") or a.get("due_date")
            normalized.append({
                "id": f"github_icm_{i}_{a.get('title', '')[:20].replace(' ', '_').lower()}",
                "title": a.get("title", ""),
                "description": a.get("description", ""),
                "due_date": assigned_date,
                "date_source": a.get("date_source", "unknown"),
                "week_number": week,
                "section": section,
                "instructor": a.get("instructor", ""),
                "course_id": a.get("course") or "ICM-2025-Code",
                "source_type": "github",
                "source_url": a.get("source_url") or pipeline_state["raw_data"]["url"]
            })
        
        pipeline_state["normalized"] = normalized
        save_pipeline_state()  # Persist to database
        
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
        
        stored = 0
        errors = []
        with get_db() as conn:
            for a in pipeline_state["normalized"]:
                try:
                    conn.execute("""
                        INSERT OR REPLACE INTO assignments 
                        (id, title, description, due_date, course_id, instructor, week_number, section, source_type, source_url, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        a["id"], a["title"], a["description"], a.get("due_date"),
                        a.get("course_id"), a.get("instructor"), a.get("week_number"), a.get("section"),
                        a.get("source_type"), a.get("source_url"), datetime.now().isoformat()
                    ))
                    stored += 1
                except Exception as e:
                    logger.error(f"Store error for {a.get('id')}: {e}")
                    errors.append(str(e))
            
            conn.commit()
        
        logger.info(f"Stored {stored} assignments")
        return jsonify({
            "status": "success" if not errors else "partial",
            "step": "store",
            "assignments_stored": stored,
            "errors": errors[:5] if errors else None
        })
    
    else:
        return jsonify({"status": "error", "message": f"Unknown step: {step}"})


@app.route("/pipeline")
def pipeline_view():
    """Pipeline view - redirects to main dashboard which has the pipeline UI."""
    return redirect(url_for('dashboard'))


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
    with get_db() as conn:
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
    
    return jsonify([dict(run) for run in runs])


@app.route("/api/runs/<int:run_id>", methods=["GET"])
def api_get_run(run_id):
    """Get detailed information about a specific run."""
    with get_db() as conn:
        # Get run details
        run = conn.execute("SELECT * FROM pipeline_runs WHERE id = ?", (run_id,)).fetchone()
        
        if not run:
            return jsonify({"error": "Run not found"}), 404
        
        # Get all steps for this run
        steps = conn.execute("""
            SELECT * FROM pipeline_steps 
            WHERE run_id = ? 
            ORDER BY started_at ASC
        """, (run_id,)).fetchall()
    
    return jsonify({
        "run": dict(run),
        "steps": [dict(step) for step in steps]
    })


@app.route("/api/runs/<int:run_id>/steps/<step_name>", methods=["GET"])
def api_get_step(run_id, step_name):
    """Get detailed information about a specific step."""
    with get_db() as conn:
        step = conn.execute("""
            SELECT * FROM pipeline_steps 
            WHERE run_id = ? AND step_name = ?
        """, (run_id, step_name)).fetchone()
        
        if not step:
            return jsonify({"error": "Step not found"}), 404
        
        # Get transformations for this step
        transformations = conn.execute("""
            SELECT * FROM field_transformations 
            WHERE step_id = ?
        """, (step["id"],)).fetchall()
    
    return jsonify({
        "step": dict(step),
        "transformations": [dict(t) for t in transformations]
    })


@app.route("/api/runs/<int:run_id>/diff/<step_name>", methods=["GET"])
def api_get_step_diff(run_id, step_name):
    """Get before/after diff for a step."""
    with get_db() as conn:
        step = conn.execute("""
            SELECT input_snapshot, output_snapshot, inferences
            FROM pipeline_steps 
            WHERE run_id = ? AND step_name = ?
        """, (run_id, step_name)).fetchone()
    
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
# API ROUTES - AI Questions & Learnings (Phase 12)
# ============================================================

@app.route("/api/questions/pending", methods=["GET"])
def api_get_pending_questions():
    """Get all pending questions across all sources."""
    with get_db() as conn:
        questions = conn.execute("""
            SELECT q.*, s.name as source_name, s.type as source_type
            FROM ai_questions q
            JOIN sources s ON q.source_id = s.id
            WHERE q.status = 'pending'
            ORDER BY q.created_at DESC
        """).fetchall()
    return jsonify([dict(q) for q in questions])


@app.route("/api/questions/source/<int:source_id>", methods=["GET"])
def api_get_source_questions(source_id: int):
    """Get all questions for a specific source."""
    with get_db() as conn:
        questions = conn.execute("""
            SELECT * FROM ai_questions 
            WHERE source_id = ?
            ORDER BY created_at DESC
        """, (source_id,)).fetchall()
    return jsonify([dict(q) for q in questions])


@app.route("/api/questions/<int:question_id>/answer", methods=["POST"])
def api_answer_question(question_id: int):
    """Answer a question and create a learning."""
    from utils import create_learning_from_answer
    
    # Input validation
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    
    answer = data.get('answer', '').strip()
    if not answer:
        return jsonify({"error": "Answer required"}), 400
    
    if len(answer) > 1000:
        return jsonify({"error": "Answer too long (max 1000 chars)"}), 400
    
    with get_db() as conn:
        # Get the question
        question = conn.execute(
            "SELECT * FROM ai_questions WHERE id = ?", (question_id,)
        ).fetchone()
        
        if not question:
            return jsonify({"error": "Question not found"}), 404
        
        # Update question status
        conn.execute("""
            UPDATE ai_questions 
            SET status = 'answered', user_answer = ?, answered_at = datetime('now')
            WHERE id = ?
        """, (answer, question_id))
        
        # Create learning from answer
        learning = create_learning_from_answer(question['source_id'], dict(question), answer)
        
        # Insert learning
        conn.execute("""
            INSERT INTO source_learnings 
            (source_id, question_id, learning_type, description, pattern, 
             example_input, example_output, confidence, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            learning['source_id'],
            learning['question_id'],
            learning['learning_type'],
            learning.get('description', ''),
            learning.get('pattern', ''),
            learning.get('example_input', ''),
            learning.get('example_output', ''),
            learning['confidence'],
            learning['created_at']
        ))
        
        conn.commit()
        source_id = question['source_id']
    
    # Emit Socket.IO event
    socketio.emit('question_answered', {
        'question_id': question_id,
        'source_id': source_id,
        'answer': answer
    })
    
    logger.info(f"Question {question_id} answered, learning created")
    return jsonify({"status": "success", "learning_created": True})


@app.route("/api/learnings/<int:source_id>", methods=["GET"])
def api_get_learnings(source_id: int):
    """Get all learnings for a specific source."""
    with get_db() as conn:
        learnings = conn.execute("""
            SELECT * FROM source_learnings 
            WHERE source_id = ?
            ORDER BY confidence DESC, times_applied DESC
        """, (source_id,)).fetchall()
    return jsonify([dict(l) for l in learnings])


@app.route("/api/learnings/<int:learning_id>", methods=["DELETE"])
def api_delete_learning(learning_id: int):
    """Delete a learning."""
    with get_db() as conn:
        conn.execute("DELETE FROM source_learnings WHERE id = ?", (learning_id,))
        conn.commit()
    logger.info(f"Deleted learning {learning_id}")
    return jsonify({"status": "deleted"})


@app.route("/api/questions/count", methods=["GET"])
def api_question_count():
    """Get count of pending questions."""
    with get_db() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM ai_questions WHERE status = 'pending'"
        ).fetchone()[0]
    return jsonify({"pending": count})


# ============================================================
# AI SCHEMA CHAT - Direct conversation for schema refinement
# ============================================================

@app.route("/api/pipeline/state", methods=["GET"])
def api_get_pipeline_state():
    """Get current pipeline state for the chat interface."""
    global pipeline_state
    return jsonify(pipeline_state)


@app.route("/api/learnings/all", methods=["GET"])
def api_get_all_learnings():
    """Get all learnings across all sources."""
    with get_db() as conn:
        learnings = conn.execute("""
            SELECT l.id, l.source_id, l.learning_type, l.description, l.pattern, 
                   l.confidence, l.times_applied, l.created_at, s.name as source_name 
            FROM source_learnings l
            JOIN sources s ON l.source_id = s.id
            ORDER BY l.times_applied DESC, l.confidence DESC
        """).fetchall()
    # Map to expected format for frontend
    result = []
    for l in learnings:
        result.append({
            "id": l["id"],
            "source_id": l["source_id"],
            "source_name": l["source_name"],
            "field_name": l["learning_type"],  # Map for frontend
            "rule_type": l["learning_type"],
            "rule_value": l["pattern"],
            "description": l["description"],
            "confidence": l["confidence"],
            "times_applied": l["times_applied"],
            "created_at": l["created_at"]
        })
    return jsonify(result)


@app.route("/api/ai/schema-chat", methods=["POST"])
def api_schema_chat():
    """Chat with AI about schema refinement."""
    data = request.get_json()
    message = data.get('message', '').strip()
    pipeline_context = data.get('pipeline_state', {})
    context = data.get('context', {})
    
    if not message:
        return jsonify({"error": "Message required"}), 400
    
    # Build context for OpenAI
    current_schema = pipeline_context.get('schema', {}) if pipeline_context else {}
    current_learnings = context.get('learnings', [])
    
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

    user_context = f"""Current Schema: {json.dumps(current_schema, indent=2) if current_schema else 'Not yet discovered'}
    
Current Learnings: {json.dumps([{'field': l.get('field_name'), 'rule': l.get('rule_type')} for l in current_learnings], indent=2) if current_learnings else 'None yet'}

User Message: {message}"""

    try:
        import openai
        from dotenv import load_dotenv
        load_dotenv()
        
        client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_context}
            ],
            max_tokens=500,
            temperature=0.7
        )
        
        ai_response = response.choices[0].message.content
        
        # Check if we should create a learning from this interaction
        action = None
        lower_msg = message.lower()
        
        # Simple intent detection for creating learnings
        if any(keyword in lower_msg for keyword in ['extract', 'add field', 'parse', 'format', 'change']):
            # Try to create a learning based on the conversation
            try:
                action = detect_and_create_learning(message, ai_response)
            except Exception as learn_err:
                logger.warning(f"Could not create learning: {learn_err}")
        
        return jsonify({
            "response": ai_response,
            "action": action
        })
        
    except Exception as e:
        logger.error(f"Schema chat error: {e}")
        return jsonify({
            "response": f"I encountered an error processing your request. Please try again.",
            "error": str(e)
        }), 500


def detect_and_create_learning(user_message: str, ai_response: str) -> dict:
    """Detect if we should create a learning from the chat and do so."""
    # This is a simplified version - could use AI to parse the intent
    lower_msg = user_message.lower()
    
    # Date format changes
    if 'date' in lower_msg and ('format' in lower_msg or 'parse' in lower_msg):
        # Extract format hints
        if 'mm/dd' in lower_msg or 'mm-dd' in lower_msg:
            return create_chat_learning('due_date', 'date_format', 'MM/DD/YYYY', 
                                       "User specified MM/DD/YYYY date format preference")
        elif 'dd/mm' in lower_msg or 'dd-mm' in lower_msg:
            return create_chat_learning('due_date', 'date_format', 'DD/MM/YYYY',
                                       "User specified DD/MM/YYYY date format preference")
    
    # Week number extraction
    if 'week' in lower_msg and ('number' in lower_msg or 'extract' in lower_msg):
        return create_chat_learning('week_number', 'extraction_pattern', r'Week\s*(\d+)',
                                   "User requested week number extraction from titles")
    
    # Instructor field
    if 'instructor' in lower_msg and ('add' in lower_msg or 'extract' in lower_msg):
        return create_chat_learning('instructor', 'extraction_pattern', r'Instructor:\s*(.+)',
                                   "User requested instructor field extraction")
    
    return None


def create_chat_learning(field_name: str, rule_type: str, rule_value: str, reason: str) -> dict:
    """Create a learning from chat interaction."""
    with get_db() as conn:
        # Get first source (could be smarter about this)
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()
        if not source:
            return None
        
        source_id = source['id']
        
        # Check if similar learning exists (using actual table schema)
        existing = conn.execute("""
            SELECT id FROM source_learnings 
            WHERE source_id = ? AND learning_type = ? AND pattern = ?
        """, (source_id, rule_type, rule_value)).fetchone()
        
        if existing:
            # Update existing
            conn.execute("""
                UPDATE source_learnings 
                SET confidence = 0.9, last_used_at = ?
                WHERE id = ?
            """, (datetime.now().isoformat(), existing['id']))
            action_type = 'learning_updated'
        else:
            # Create new (using actual table schema)
            conn.execute("""
                INSERT INTO source_learnings (source_id, learning_type, description, pattern, confidence, times_applied, created_at)
                VALUES (?, ?, ?, ?, 0.9, 0, ?)
            """, (source_id, rule_type, f"Extract {field_name}: {reason}", rule_value, datetime.now().isoformat()))
            action_type = 'learning_created'
        
        conn.commit()
        
        logger.info(f"Chat learning: {action_type} - {field_name} ({rule_type})")
        
        return {
            "type": action_type,
            "description": f"Created rule for '{field_name}': {rule_type} = {rule_value}",
            "reason": reason
        }


# ============================================================
# HEALTH CHECK & UTILITY ENDPOINTS
# ============================================================

@app.route("/health")
def health_check():
    """Health check endpoint for monitoring."""
    try:
        with get_db() as conn:
            conn.execute("SELECT 1").fetchone()
            db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {e}"
    
    return jsonify({
        "status": "healthy" if db_status == "healthy" else "degraded",
        "database": db_status,
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    })


@app.route("/api/status")
def api_status():
    """Get system status summary."""
    with get_db() as conn:
        sources_count = conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        assignments_count = conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0]
        pending_questions = conn.execute("SELECT COUNT(*) FROM ai_questions WHERE status = 'pending'").fetchone()[0]
        runs_count = conn.execute("SELECT COUNT(*) FROM pipeline_runs").fetchone()[0]
    
    return jsonify({
        "sources": sources_count,
        "assignments": assignments_count,
        "pending_questions": pending_questions,
        "total_runs": runs_count,
        "ai_learning_enabled": True
    })


# ============================================================
# DEV TOOLS - Data Management
# ============================================================

@app.route("/api/dev/clear-all", methods=["POST"])
def dev_clear_all():
    """Clear ALL data from the database. Use with caution!"""
    data = request.get_json() or {}
    confirm = data.get("confirm", False)
    
    if not confirm:
        return jsonify({"error": "Must confirm with {confirm: true}"}), 400
    
    with get_db() as conn:
        # Get counts before clearing
        counts = {
            "sources": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
            "assignments": conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0],
            "runs": conn.execute("SELECT COUNT(*) FROM pipeline_runs").fetchone()[0],
            "steps": conn.execute("SELECT COUNT(*) FROM pipeline_steps").fetchone()[0],
            "questions": conn.execute("SELECT COUNT(*) FROM ai_questions").fetchone()[0],
            "learnings": conn.execute("SELECT COUNT(*) FROM source_learnings").fetchone()[0],
        }
        
        # Clear all tables
        conn.execute("DELETE FROM source_learnings")
        conn.execute("DELETE FROM ai_questions")
        conn.execute("DELETE FROM pipeline_steps")
        conn.execute("DELETE FROM pipeline_runs")
        conn.execute("DELETE FROM sync_logs")
        conn.execute("DELETE FROM assignments")
        conn.execute("DELETE FROM sources")
        conn.commit()
    
    logger.warning("DEV: Cleared all data from database")
    return jsonify({
        "status": "cleared",
        "deleted": counts
    })


@app.route("/api/dev/clear-runs", methods=["POST"])
def dev_clear_runs():
    """Clear pipeline runs, steps, and related data (keeps sources and assignments)."""
    with get_db() as conn:
        runs = conn.execute("SELECT COUNT(*) FROM pipeline_runs").fetchone()[0]
        steps = conn.execute("SELECT COUNT(*) FROM pipeline_steps").fetchone()[0]
        questions = conn.execute("SELECT COUNT(*) FROM ai_questions").fetchone()[0]
        
        conn.execute("DELETE FROM source_learnings")
        conn.execute("DELETE FROM ai_questions")
        conn.execute("DELETE FROM pipeline_steps")
        conn.execute("DELETE FROM pipeline_runs")
        conn.execute("DELETE FROM sync_logs")
        conn.commit()
    
    logger.info("DEV: Cleared runs and pipeline data")
    return jsonify({
        "status": "cleared",
        "deleted": {"runs": runs, "steps": steps, "questions": questions}
    })


@app.route("/api/dev/clear-assignments", methods=["POST"])
def dev_clear_assignments():
    """Clear all assignments."""
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0]
        conn.execute("DELETE FROM assignments")
        conn.commit()
    
    logger.info(f"DEV: Cleared {count} assignments")
    return jsonify({"status": "cleared", "deleted": count})


@app.route("/api/dev/reset-demo", methods=["POST"])
def dev_reset_demo():
    """Reset to demo state with sample data."""
    with get_db() as conn:
        # Clear everything first
        conn.execute("DELETE FROM source_learnings")
        conn.execute("DELETE FROM ai_questions")
        conn.execute("DELETE FROM pipeline_steps")
        conn.execute("DELETE FROM pipeline_runs")
        conn.execute("DELETE FROM sync_logs")
        conn.execute("DELETE FROM assignments")
        conn.execute("DELETE FROM sources")
        
        # Add demo sources
        demo_sources = [
            ("ICM 2025 Code", "github_itp", '{"repo_url": "https://github.com/ITPNYU/ICM-2025-Code"}', 1),
            ("ICM 2025 Media", "github_itp", '{"repo_url": "https://github.com/ITPNYU/ICM-2025-Media"}', 1),
        ]
        for name, stype, config, enabled in demo_sources:
            conn.execute(
                "INSERT INTO sources (name, type, config, enabled) VALUES (?, ?, ?, ?)",
                (name, stype, config, enabled)
            )
        
        # Add demo assignments
        demo_assignments = [
            ("demo_1", "Week 1 - Introduction to p5.js", "Create your first p5.js sketch", "2025-02-05", "ICM-2025", "Dan Shiffman", 1),
            ("demo_2", "Week 2 - Variables and Animation", "Build an animated sketch using variables", "2025-02-12", "ICM-2025", "Dan Shiffman", 2),
            ("demo_3", "Week 3 - Conditionals", "Add interactivity with if statements", "2025-02-19", "ICM-2025", "Dan Shiffman", 3),
        ]
        for aid, title, desc, due, course, instructor, week in demo_assignments:
            conn.execute("""
                INSERT INTO assignments (id, title, description, due_date, course_id, instructor, week_number, source_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'github', datetime('now'))
            """, (aid, title, desc, due, course, instructor, week))
        
        conn.commit()
    
    logger.info("DEV: Reset to demo state")
    return jsonify({
        "status": "reset",
        "sources": 2,
        "assignments": 3
    })


@app.route("/dev")
def dev_tools_page():
    """Developer tools page."""
    with get_db() as conn:
        stats = {
            "sources": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
            "assignments": conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0],
            "runs": conn.execute("SELECT COUNT(*) FROM pipeline_runs").fetchone()[0],
            "questions": conn.execute("SELECT COUNT(*) FROM ai_questions").fetchone()[0],
            "learnings": conn.execute("SELECT COUNT(*) FROM source_learnings").fetchone()[0],
        }
    return render_template("dev_tools.html", stats=stats)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    logger.info("=" * 50)
    logger.info("HOMEWORK PIPELINE CONSOLE")
    logger.info("=" * 50)
    logger.info(f"Open: http://localhost:5000")
    logger.info("Socket.IO enabled for real-time updates")
    logger.info("AI Learning System active")
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)
