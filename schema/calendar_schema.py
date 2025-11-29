"""
University Calendar Schema
--------------------------
Defines the data structure for a university calendar system.

HIERARCHY:
  Year (2025, 2026, 2027)
    └── Semester (Fall, Spring, Summer)
          └── Week (1-16)
                └── Day (Mon-Sun)
                      └── Assignment/Event

Designed for:
- University semester system
- Homework tracking
- Cloudflare deployment
"""

from dataclasses import dataclass, field, asdict
from datetime import date, datetime
from typing import Optional
from enum import Enum
import json


# ============================================================
# ENUMS - Fixed values in the system
# ============================================================

class Semester(str, Enum):
    FALL = "fall"
    SPRING = "spring"
    SUMMER = "summer"
    WINTER = "winter"  # J-term / Winter session


class DayOfWeek(str, Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


class AssignmentStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    GRADED = "graded"
    LATE = "late"


# ============================================================
# CORE SCHEMA - The data structures
# ============================================================

@dataclass
class Assignment:
    """A homework assignment or task."""
    id: str
    title: str
    description: str
    
    # Time fields
    due_date: str  # ISO format: YYYY-MM-DD
    due_time: Optional[str] = None  # HH:MM (24hr)
    
    # University context
    week_number: Optional[int] = None
    semester: Optional[str] = None
    year: Optional[int] = None
    
    # Course info
    course_name: Optional[str] = None
    instructor: Optional[str] = None
    section: Optional[str] = None
    
    # Content
    readings: list = field(default_factory=list)
    resources: list = field(default_factory=list)
    
    # Status tracking
    status: str = AssignmentStatus.NOT_STARTED.value
    
    # Metadata
    source_url: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class CalendarDay:
    """A single day in the calendar."""
    date: str  # YYYY-MM-DD
    day_of_week: str
    
    # University context
    week_number: Optional[int] = None
    semester: Optional[str] = None
    year: int = 2025
    
    # Flags
    is_holiday: bool = False
    is_break: bool = False
    holiday_name: Optional[str] = None
    
    # Items on this day
    assignments: list = field(default_factory=list)  # List of assignment IDs


@dataclass 
class SemesterWeek:
    """A week within a semester."""
    week_number: int
    semester: str
    year: int
    
    # Date range
    start_date: str  # YYYY-MM-DD (Monday)
    end_date: str    # YYYY-MM-DD (Sunday)
    
    # Week info
    topic: Optional[str] = None
    is_finals_week: bool = False
    is_break_week: bool = False
    
    # Days in this week
    days: list = field(default_factory=list)  # List of CalendarDay


@dataclass
class SemesterInfo:
    """A university semester."""
    semester: str  # fall, spring, summer
    year: int
    
    # Dates
    start_date: str  # YYYY-MM-DD
    end_date: str    # YYYY-MM-DD
    
    # Structure
    total_weeks: int = 16
    weeks: list = field(default_factory=list)  # List of SemesterWeek
    
    # Important dates
    add_drop_deadline: Optional[str] = None
    withdrawal_deadline: Optional[str] = None
    finals_start: Optional[str] = None
    finals_end: Optional[str] = None
    
    # Breaks
    breaks: list = field(default_factory=list)


@dataclass
class AcademicYear:
    """A full academic year."""
    year: int  # e.g., 2025 for 2025-2026 academic year
    
    # Semesters in this year
    fall: Optional[SemesterInfo] = None
    spring: Optional[SemesterInfo] = None
    summer: Optional[SemesterInfo] = None
    winter: Optional[SemesterInfo] = None


@dataclass
class UniversityCalendar:
    """Root schema for the entire calendar system."""
    
    # Metadata
    university_name: str = "NYU"
    program_name: str = "ITP"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    # Years covered
    years: list = field(default_factory=list)  # List of AcademicYear
    
    # All assignments (flat list for easy access)
    assignments: list = field(default_factory=list)  # List of Assignment
    
    # Source tracking
    sources: list = field(default_factory=list)  # URLs we scraped from


# ============================================================
# SCHEMA EXPORT - JSON Schema for validation
# ============================================================

def get_json_schema() -> dict:
    """Returns JSON Schema for validation and documentation."""
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "University Calendar Schema",
        "description": "Schema for university calendar with semesters, weeks, and assignments",
        
        "definitions": {
            "assignment": {
                "type": "object",
                "required": ["id", "title", "due_date"],
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "due_date": {"type": "string", "format": "date"},
                    "due_time": {"type": ["string", "null"]},
                    "week_number": {"type": ["integer", "null"], "minimum": 1, "maximum": 20},
                    "semester": {"type": ["string", "null"], "enum": ["fall", "spring", "summer", "winter", None]},
                    "year": {"type": ["integer", "null"], "minimum": 2024, "maximum": 2030},
                    "course_name": {"type": ["string", "null"]},
                    "instructor": {"type": ["string", "null"]},
                    "section": {"type": ["string", "null"]},
                    "readings": {"type": "array", "items": {"type": "string"}},
                    "resources": {"type": "array", "items": {"type": "string"}},
                    "status": {"type": "string", "enum": ["not_started", "in_progress", "submitted", "graded", "late"]},
                    "source_url": {"type": ["string", "null"]}
                }
            },
            
            "semester_week": {
                "type": "object",
                "required": ["week_number", "semester", "year", "start_date", "end_date"],
                "properties": {
                    "week_number": {"type": "integer", "minimum": 1},
                    "semester": {"type": "string"},
                    "year": {"type": "integer"},
                    "start_date": {"type": "string", "format": "date"},
                    "end_date": {"type": "string", "format": "date"},
                    "topic": {"type": ["string", "null"]},
                    "is_finals_week": {"type": "boolean"},
                    "is_break_week": {"type": "boolean"}
                }
            },
            
            "semester": {
                "type": "object",
                "required": ["semester", "year", "start_date", "end_date"],
                "properties": {
                    "semester": {"type": "string", "enum": ["fall", "spring", "summer", "winter"]},
                    "year": {"type": "integer"},
                    "start_date": {"type": "string", "format": "date"},
                    "end_date": {"type": "string", "format": "date"},
                    "total_weeks": {"type": "integer"},
                    "weeks": {"type": "array", "items": {"$ref": "#/definitions/semester_week"}}
                }
            }
        },
        
        "type": "object",
        "required": ["university_name", "years"],
        "properties": {
            "university_name": {"type": "string"},
            "program_name": {"type": "string"},
            "created_at": {"type": "string", "format": "date-time"},
            "updated_at": {"type": "string", "format": "date-time"},
            "years": {"type": "array"},
            "assignments": {"type": "array", "items": {"$ref": "#/definitions/assignment"}},
            "sources": {"type": "array", "items": {"type": "string"}}
        }
    }


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def to_dict(obj) -> dict:
    """Convert dataclass to dictionary."""
    if hasattr(obj, '__dataclass_fields__'):
        return asdict(obj)
    return obj


def to_json(obj, indent: int = 2) -> str:
    """Convert to JSON string."""
    return json.dumps(to_dict(obj), indent=indent, default=str)


def save_schema(filepath: str = "calendar_schema.json"):
    """Save the JSON schema to a file."""
    schema = get_json_schema()
    with open(filepath, 'w') as f:
        json.dump(schema, f, indent=2)
    print(f"✓ Schema saved to {filepath}")


if __name__ == "__main__":
    # Print schema when run directly
    print(json.dumps(get_json_schema(), indent=2))
