"""
Calendar Builder
----------------
Builds the calendar structure for 2025, 2026, 2027
with NYU ITP semester dates.
"""

from datetime import date, timedelta
from calendar_schema import (
    UniversityCalendar, AcademicYear, SemesterInfo, 
    SemesterWeek, CalendarDay, Assignment, Semester,
    to_dict, to_json
)
import json


# ============================================================
# NYU ITP SEMESTER DATES (approximate - update as needed)
# ============================================================

NYU_SEMESTERS = {
    2025: {
        "spring": {
            "start": "2025-01-21",
            "end": "2025-05-12",
            "weeks": 16,
            "add_drop": "2025-02-04",
            "finals_start": "2025-05-05",
            "finals_end": "2025-05-12",
            "breaks": [
                {"name": "Spring Break", "start": "2025-03-15", "end": "2025-03-23"}
            ]
        },
        "summer": {
            "start": "2025-05-27",
            "end": "2025-08-08",
            "weeks": 12,
        },
        "fall": {
            "start": "2025-09-02",
            "end": "2025-12-19",
            "weeks": 16,
            "add_drop": "2025-09-16",
            "finals_start": "2025-12-12",
            "finals_end": "2025-12-19",
            "breaks": [
                {"name": "Thanksgiving", "start": "2025-11-26", "end": "2025-11-30"}
            ]
        }
    },
    2026: {
        "spring": {
            "start": "2026-01-20",
            "end": "2026-05-11",
            "weeks": 16,
        },
        "summer": {
            "start": "2026-05-26",
            "end": "2026-08-07",
            "weeks": 12,
        },
        "fall": {
            "start": "2026-09-08",
            "end": "2026-12-18",
            "weeks": 16,
        }
    },
    2027: {
        "spring": {
            "start": "2027-01-19",
            "end": "2027-05-10",
            "weeks": 16,
        },
        "summer": {
            "start": "2027-05-25",
            "end": "2027-08-06",
            "weeks": 12,
        },
        "fall": {
            "start": "2027-09-07",
            "end": "2027-12-17",
            "weeks": 16,
        }
    }
}


def parse_date(date_str: str) -> date:
    """Parse YYYY-MM-DD string to date object."""
    return date.fromisoformat(date_str)


def build_weeks(semester_name: str, year: int, start_date: str, num_weeks: int) -> list:
    """Build week objects for a semester."""
    weeks = []
    current_date = parse_date(start_date)
    
    # Adjust to Monday if needed
    days_since_monday = current_date.weekday()
    if days_since_monday != 0:
        current_date = current_date - timedelta(days=days_since_monday)
    
    for week_num in range(1, num_weeks + 1):
        week_start = current_date
        week_end = current_date + timedelta(days=6)
        
        # Build days for this week
        days = []
        for day_offset in range(7):
            day_date = week_start + timedelta(days=day_offset)
            days.append(CalendarDay(
                date=day_date.isoformat(),
                day_of_week=day_date.strftime("%A").lower(),
                week_number=week_num,
                semester=semester_name,
                year=year
            ))
        
        week = SemesterWeek(
            week_number=week_num,
            semester=semester_name,
            year=year,
            start_date=week_start.isoformat(),
            end_date=week_end.isoformat(),
            is_finals_week=(week_num == num_weeks),
            days=days
        )
        weeks.append(week)
        
        current_date = current_date + timedelta(days=7)
    
    return weeks


def build_semester(semester_name: str, year: int, config: dict) -> SemesterInfo:
    """Build a semester object from config."""
    
    weeks = build_weeks(
        semester_name=semester_name,
        year=year,
        start_date=config["start"],
        num_weeks=config["weeks"]
    )
    
    return SemesterInfo(
        semester=semester_name,
        year=year,
        start_date=config["start"],
        end_date=config["end"],
        total_weeks=config["weeks"],
        weeks=weeks,
        add_drop_deadline=config.get("add_drop"),
        finals_start=config.get("finals_start"),
        finals_end=config.get("finals_end"),
        breaks=config.get("breaks", [])
    )


def build_academic_year(year: int) -> AcademicYear:
    """Build an academic year from config."""
    
    config = NYU_SEMESTERS.get(year, {})
    
    academic_year = AcademicYear(year=year)
    
    if "fall" in config:
        academic_year.fall = build_semester("fall", year, config["fall"])
    if "spring" in config:
        academic_year.spring = build_semester("spring", year, config["spring"])
    if "summer" in config:
        academic_year.summer = build_semester("summer", year, config["summer"])
    
    return academic_year


def build_calendar() -> UniversityCalendar:
    """Build the complete calendar for 2025-2027."""
    
    calendar = UniversityCalendar(
        university_name="NYU",
        program_name="ITP - Interactive Telecommunications Program"
    )
    
    # Build each year
    for year in [2025, 2026, 2027]:
        academic_year = build_academic_year(year)
        calendar.years.append(academic_year)
    
    return calendar


def save_calendar(filepath: str = "university_calendar.json"):
    """Build and save the calendar."""
    
    calendar = build_calendar()
    
    # Convert to dict (handling nested dataclasses)
    def dataclass_to_dict(obj):
        if hasattr(obj, '__dataclass_fields__'):
            result = {}
            for field_name in obj.__dataclass_fields__:
                value = getattr(obj, field_name)
                result[field_name] = dataclass_to_dict(value)
            return result
        elif isinstance(obj, list):
            return [dataclass_to_dict(item) for item in obj]
        elif isinstance(obj, dict):
            return {k: dataclass_to_dict(v) for k, v in obj.items()}
        else:
            return obj
    
    calendar_dict = dataclass_to_dict(calendar)
    
    with open(filepath, 'w') as f:
        json.dump(calendar_dict, f, indent=2)
    
    print(f"✓ Calendar saved to {filepath}")
    
    # Print summary
    print(f"\n📅 CALENDAR SUMMARY:")
    print(f"   University: {calendar.university_name}")
    print(f"   Program: {calendar.program_name}")
    print(f"   Years: 2025, 2026, 2027")
    
    for year_obj in calendar.years:
        year = year_obj.year
        print(f"\n   {year}:")
        if year_obj.fall:
            print(f"      Fall: {year_obj.fall.total_weeks} weeks ({year_obj.fall.start_date} - {year_obj.fall.end_date})")
        if year_obj.spring:
            print(f"      Spring: {year_obj.spring.total_weeks} weeks ({year_obj.spring.start_date} - {year_obj.spring.end_date})")
        if year_obj.summer:
            print(f"      Summer: {year_obj.summer.total_weeks} weeks ({year_obj.summer.start_date} - {year_obj.summer.end_date})")
    
    return calendar


if __name__ == "__main__":
    save_calendar()
