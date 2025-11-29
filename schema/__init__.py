"""Schema module for university calendar system."""

from .calendar_schema import (
    UniversityCalendar,
    AcademicYear,
    SemesterInfo,
    SemesterWeek,
    CalendarDay,
    Assignment,
    Semester,
    AssignmentStatus,
    get_json_schema,
    to_dict,
    to_json
)

from .calendar_builder import build_calendar, save_calendar

__all__ = [
    "UniversityCalendar",
    "AcademicYear", 
    "SemesterInfo",
    "SemesterWeek",
    "CalendarDay",
    "Assignment",
    "Semester",
    "AssignmentStatus",
    "get_json_schema",
    "to_dict",
    "to_json",
    "build_calendar",
    "save_calendar"
]
