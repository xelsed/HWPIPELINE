-- ============================================================
-- ITP Homework Calendar - Cloudflare D1 Schema
-- ============================================================
-- Designed for: Cloudflare D1 (SQLite)
-- Use case: University homework calendar with semester/week structure
-- ============================================================

-- Drop existing tables (for clean migration)
DROP TABLE IF EXISTS assignment_resources;
DROP TABLE IF EXISTS assignments;
DROP TABLE IF EXISTS section_weeks;
DROP TABLE IF EXISTS sections;
DROP TABLE IF EXISTS semester_weeks;
DROP TABLE IF EXISTS semesters;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS instructors;
DROP TABLE IF EXISTS calendar_events;
DROP TABLE IF EXISTS scrape_logs;

-- ============================================================
-- INSTRUCTORS
-- ============================================================
CREATE TABLE instructors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    email TEXT,
    office_hours TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- ============================================================
-- COURSES
-- ============================================================
CREATE TABLE courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id TEXT NOT NULL UNIQUE,          -- e.g., "ICM-2025-Code"
    course_name TEXT NOT NULL,               -- e.g., "Introduction to Computational Media: Code"
    description TEXT,
    platform TEXT DEFAULT 'p5.js',           -- e.g., "p5.js"
    github_url TEXT,
    wiki_url TEXT,
    total_weeks INTEGER DEFAULT 7,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- ============================================================
-- SEMESTERS
-- ============================================================
CREATE TABLE semesters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,                      -- e.g., "fall", "spring", "summer"
    year INTEGER NOT NULL,
    start_date TEXT NOT NULL,                -- YYYY-MM-DD
    end_date TEXT NOT NULL,
    add_drop_deadline TEXT,
    finals_start TEXT,
    finals_end TEXT,
    UNIQUE(name, year)
);

-- ============================================================
-- SEMESTER WEEKS (calendar weeks within a semester)
-- ============================================================
CREATE TABLE semester_weeks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    semester_id INTEGER NOT NULL,
    week_number INTEGER NOT NULL,            -- 1-16
    start_date TEXT NOT NULL,                -- YYYY-MM-DD (Monday)
    end_date TEXT NOT NULL,                  -- YYYY-MM-DD (Sunday)
    is_break_week INTEGER DEFAULT 0,
    is_finals_week INTEGER DEFAULT 0,
    break_name TEXT,
    FOREIGN KEY (semester_id) REFERENCES semesters(id),
    UNIQUE(semester_id, week_number)
);

-- ============================================================
-- SECTIONS (course sections with instructors)
-- ============================================================
CREATE TABLE sections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    instructor_id INTEGER NOT NULL,
    section_number TEXT NOT NULL,            -- "01", "02", etc.
    semester_id INTEGER NOT NULL,
    homework_wiki_url TEXT,
    meeting_day TEXT,
    meeting_time TEXT,
    FOREIGN KEY (course_id) REFERENCES courses(id),
    FOREIGN KEY (instructor_id) REFERENCES instructors(id),
    FOREIGN KEY (semester_id) REFERENCES semesters(id),
    UNIQUE(course_id, section_number, semester_id)
);

-- ============================================================
-- SECTION WEEKS (topics per week per section)
-- ============================================================
CREATE TABLE section_weeks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER NOT NULL,
    week_number INTEGER NOT NULL,            -- Course week (1-7 for Code, 1-7 for Media)
    topic TEXT,
    syllabus_url TEXT,
    FOREIGN KEY (section_id) REFERENCES sections(id),
    UNIQUE(section_id, week_number)
);

-- ============================================================
-- ASSIGNMENTS (the main homework data)
-- ============================================================
CREATE TABLE assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Identity
    assignment_id TEXT NOT NULL UNIQUE,      -- Generated: "{course}-{section}-week{N}-{slug}"
    title TEXT NOT NULL,
    
    -- Description
    description TEXT,
    requirements TEXT,                       -- JSON array of requirements
    
    -- Timing
    section_id INTEGER NOT NULL,
    week_number INTEGER NOT NULL,            -- Course week number
    due_date TEXT,                           -- YYYY-MM-DD if known
    due_time TEXT,                           -- HH:MM if known
    due_description TEXT,                    -- "before next class", "EOD Sept 15"
    
    -- Calendar mapping (denormalized for fast queries)
    calendar_date TEXT,                      -- Resolved YYYY-MM-DD
    semester_id INTEGER,
    semester_week_number INTEGER,            -- Actual calendar week in semester
    year INTEGER,
    
    -- Status
    status TEXT DEFAULT 'active',            -- active, archived
    
    -- Metadata
    source_url TEXT,
    scraped_at TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    
    FOREIGN KEY (section_id) REFERENCES sections(id),
    FOREIGN KEY (semester_id) REFERENCES semesters(id)
);

-- ============================================================
-- ASSIGNMENT RESOURCES (readings, worksheets, examples)
-- ============================================================
CREATE TABLE assignment_resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assignment_id INTEGER NOT NULL,
    resource_type TEXT NOT NULL,             -- "reading", "video", "worksheet", "example", "link"
    title TEXT NOT NULL,
    url TEXT,
    duration TEXT,                           -- e.g., "~1hr 15m"
    is_required INTEGER DEFAULT 0,
    FOREIGN KEY (assignment_id) REFERENCES assignments(id)
);

-- ============================================================
-- CALENDAR EVENTS (flattened view for calendar display)
-- ============================================================
CREATE TABLE calendar_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    
    -- What
    title TEXT NOT NULL,
    description TEXT,
    event_type TEXT NOT NULL,                -- "assignment", "class", "deadline", "break", "exam"
    
    -- When
    event_date TEXT NOT NULL,                -- YYYY-MM-DD
    event_time TEXT,                         -- HH:MM
    all_day INTEGER DEFAULT 1,
    
    -- Context
    course_id TEXT,
    instructor TEXT,
    section TEXT,
    week_number INTEGER,
    
    -- Calendar context
    semester TEXT,
    semester_week INTEGER,
    year INTEGER,
    
    -- Link back to source
    source_type TEXT,                        -- "assignment", "semester", "manual"
    source_id INTEGER,
    
    created_at TEXT DEFAULT (datetime('now'))
);

-- ============================================================
-- SCRAPE LOGS (track when we scraped data)
-- ============================================================
CREATE TABLE scrape_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_url TEXT NOT NULL,
    status TEXT NOT NULL,                    -- "success", "error"
    records_found INTEGER,
    error_message TEXT,
    scraped_at TEXT DEFAULT (datetime('now'))
);

-- ============================================================
-- INDEXES (for fast queries)
-- ============================================================

-- Assignments by date
CREATE INDEX idx_assignments_date ON assignments(calendar_date);
CREATE INDEX idx_assignments_week ON assignments(week_number);
CREATE INDEX idx_assignments_section ON assignments(section_id);
CREATE INDEX idx_assignments_semester ON assignments(semester_id);

-- Calendar events by date
CREATE INDEX idx_events_date ON calendar_events(event_date);
CREATE INDEX idx_events_year_month ON calendar_events(year, semester);
CREATE INDEX idx_events_type ON calendar_events(event_type);

-- Semester weeks by date
CREATE INDEX idx_semester_weeks_dates ON semester_weeks(start_date, end_date);

-- ============================================================
-- VIEWS (convenient queries)
-- ============================================================

-- View: All assignments with full context
CREATE VIEW v_assignments_full AS
SELECT 
    a.id,
    a.assignment_id,
    a.title,
    a.description,
    a.week_number,
    a.due_date,
    a.due_description,
    a.calendar_date,
    c.course_id,
    c.course_name,
    i.name as instructor_name,
    s.section_number,
    sem.name as semester_name,
    sem.year
FROM assignments a
JOIN sections s ON a.section_id = s.id
JOIN courses c ON s.course_id = c.id
JOIN instructors i ON s.instructor_id = i.id
LEFT JOIN semesters sem ON a.semester_id = sem.id;

-- View: This week's assignments
CREATE VIEW v_this_week_assignments AS
SELECT * FROM v_assignments_full
WHERE calendar_date BETWEEN date('now', 'weekday 0', '-6 days') AND date('now', 'weekday 0');

-- View: Upcoming assignments (next 14 days)
CREATE VIEW v_upcoming_assignments AS
SELECT * FROM v_assignments_full
WHERE calendar_date BETWEEN date('now') AND date('now', '+14 days')
ORDER BY calendar_date;

-- ============================================================
-- SAMPLE DATA (for testing)
-- ============================================================

-- Insert instructors
INSERT INTO instructors (name) VALUES 
    ('Mimi'),
    ('Shawn Van Every'),
    ('Ellen'),
    ('John-Henry'),
    ('Dave'),
    ('Sam');

-- Insert courses
INSERT INTO courses (course_id, course_name, github_url, total_weeks) VALUES 
    ('ICM-2025-Code', 'Introduction to Computational Media: Code', 'https://github.com/ITPNYU/ICM-2025-Code', 7),
    ('ICM-2025-Media', 'Introduction to Computational Media: Media', 'https://github.com/ITPNYU/ICM-2025-Media', 7);

-- Insert semesters
INSERT INTO semesters (name, year, start_date, end_date) VALUES 
    ('fall', 2025, '2025-09-02', '2025-12-19'),
    ('spring', 2026, '2026-01-20', '2026-05-11'),
    ('fall', 2026, '2026-09-08', '2026-12-18'),
    ('spring', 2027, '2027-01-19', '2027-05-10');

-- ============================================================
-- END SCHEMA
-- ============================================================
