"""
ITP Course Schema
-----------------
Based on actual scraped data from ITPNYU/ICM-2025-Code

DISCOVERED STRUCTURE:
- Course has 7 sections, each with different instructor
- Course split into "Code" (weeks 1-7) and "Media" (weeks 8-14)
- Each section has its own homework wiki page
- Homework organized by week
- Each week has: topic, resources, assignment, readings, student submissions
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, List
from enum import Enum
import json


# ============================================================
# ENUMS
# ============================================================

class CoursePhase(str, Enum):
    CODE = "code"     # Weeks 1-7
    MEDIA = "media"   # Weeks 8-14


class Semester(str, Enum):
    FALL = "fall"
    SPRING = "spring"
    SUMMER = "summer"


# ============================================================
# RESOURCE TYPES (from scraped data)
# ============================================================

@dataclass
class Resource:
    """A learning resource (video, reading, worksheet, etc.)"""
    title: str
    url: Optional[str] = None
    type: str = "link"  # video, reading, worksheet, example, tool
    duration: Optional[str] = None  # e.g., "~1hr 15m"
    required: bool = False


@dataclass
class CodeExample:
    """A code example from class."""
    title: str
    url: str  # p5.js editor link
    description: Optional[str] = None


# ============================================================
# ASSIGNMENT (the core homework unit)
# ============================================================

@dataclass
class Assignment:
    """A homework assignment."""
    
    # Identity
    id: str  # Unique ID: "{course}-{section}-week{N}-{slug}"
    title: str
    
    # Description
    description: str
    requirements: List[str] = field(default_factory=list)
    
    # Timing
    week_number: int = 0
    due_date: Optional[str] = None  # ISO date if known
    due_description: Optional[str] = None  # "before next class", "EOD Sept 15"
    
    # Context
    course: str = "ICM-2025-Code"
    phase: str = CoursePhase.CODE.value
    section: Optional[str] = None
    instructor: Optional[str] = None
    
    # Calendar mapping
    semester: str = Semester.FALL.value
    year: int = 2025
    calendar_week: Optional[int] = None  # Actual calendar week number
    calendar_date: Optional[str] = None  # YYYY-MM-DD
    
    # Resources for this assignment
    readings: List[Resource] = field(default_factory=list)
    worksheets: List[Resource] = field(default_factory=list)
    examples: List[CodeExample] = field(default_factory=list)
    
    # Metadata
    source_url: Optional[str] = None
    scraped_at: Optional[str] = None


# ============================================================
# WEEK (container for assignments within a week)
# ============================================================

@dataclass
class CourseWeek:
    """A week in the course."""
    
    week_number: int
    topic: str
    phase: str = CoursePhase.CODE.value  # code or media
    
    # Syllabus link
    syllabus_url: Optional[str] = None
    
    # Class resources
    class_resources: List[Resource] = field(default_factory=list)
    class_examples: List[CodeExample] = field(default_factory=list)
    
    # Assignments for this week
    assignments: List[Assignment] = field(default_factory=list)
    
    # Calendar mapping
    start_date: Optional[str] = None  # YYYY-MM-DD
    end_date: Optional[str] = None


# ============================================================
# SECTION (a class section with specific instructor)
# ============================================================

@dataclass
class Section:
    """A course section with instructor."""
    
    section_number: str  # "01", "02", etc.
    instructor: str
    
    # Links
    homework_wiki_url: str
    section_info_url: Optional[str] = None
    
    # Content
    weeks: List[CourseWeek] = field(default_factory=list)
    
    # Meeting info (if available)
    meeting_day: Optional[str] = None
    meeting_time: Optional[str] = None


# ============================================================
# COURSE (top-level container)
# ============================================================

@dataclass
class Course:
    """A course (e.g., ICM-2025-Code)."""
    
    # Identity
    course_id: str  # "ICM-2025-Code"
    course_name: str  # "Introduction to Computational Media: Code"
    
    # Timing
    year: int
    semester: str
    
    # Structure
    total_weeks: int = 7
    phases: List[str] = field(default_factory=lambda: ["code"])
    
    # Platform
    platform: str = "p5.js"
    editor_url: str = "https://editor.p5js.org/"
    
    # Sections
    sections: List[Section] = field(default_factory=list)
    
    # General resources
    resources: List[Resource] = field(default_factory=list)
    
    # Source
    github_url: str = ""
    wiki_url: str = ""
    
    # Metadata
    scraped_at: Optional[str] = None


# ============================================================
# CALENDAR INTEGRATION
# ============================================================

@dataclass
class CalendarEvent:
    """An event on the calendar (derived from Assignment)."""
    
    # Identity
    event_id: str
    title: str
    description: str
    
    # Time
    date: str  # YYYY-MM-DD
    time: Optional[str] = None  # HH:MM
    all_day: bool = True
    
    # Context
    course: str = ""
    instructor: str = ""
    section: str = ""
    week_number: int = 0
    
    # Calendar context
    semester: str = ""
    semester_week: int = 0  # Week within semester
    year: int = 2025
    
    # Type
    event_type: str = "assignment"  # assignment, class, deadline, break


@dataclass
class SemesterCalendar:
    """Calendar for one semester with all events."""
    
    semester: str
    year: int
    start_date: str
    end_date: str
    
    # All events
    events: List[CalendarEvent] = field(default_factory=list)
    
    # Courses in this semester
    courses: List[str] = field(default_factory=list)


# ============================================================
# FULL DATABASE
# ============================================================

@dataclass
class ITPDatabase:
    """Complete database for ITP homework system."""
    
    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    # Courses
    courses: List[Course] = field(default_factory=list)
    
    # Flat assignment list (for easy querying)
    all_assignments: List[Assignment] = field(default_factory=list)
    
    # Calendar
    calendars: List[SemesterCalendar] = field(default_factory=list)
    
    # Sources
    sources_scraped: List[str] = field(default_factory=list)


# ============================================================
# SCHEMA DEFINITION (for validation)
# ============================================================

SCHEMA_VERSION = "1.0.0"

def get_schema_info():
    """Return schema information."""
    return {
        "version": SCHEMA_VERSION,
        "entities": [
            "Course",
            "Section", 
            "CourseWeek",
            "Assignment",
            "Resource",
            "CodeExample",
            "CalendarEvent",
            "SemesterCalendar"
        ],
        "hierarchy": """
        ITPDatabase
          └── Course (ICM-2025-Code, ICM-2025-Media)
                └── Section (01-Mimi, 02-Mimi, 03-Shawn, ...)
                      └── CourseWeek (Week 1-7)
                            └── Assignment
                                  ├── readings[]
                                  ├── worksheets[]
                                  └── examples[]
        
        Calendar Integration:
          Assignment → CalendarEvent → SemesterCalendar
        """,
        "source_mapping": {
            "github_readme": ["course_name", "sections", "week_topics"],
            "wiki_homework_page": ["assignments", "resources", "examples"],
            "week_syllabus": ["topic", "readings", "videos"]
        }
    }


def to_dict(obj) -> dict:
    """Convert dataclass to dict."""
    from dataclasses import asdict
    if hasattr(obj, '__dataclass_fields__'):
        return asdict(obj)
    return obj


if __name__ == "__main__":
    info = get_schema_info()
    print("ITP SCHEMA v" + info["version"])
    print(info["hierarchy"])
