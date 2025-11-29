"""
Question Generator - Generates questions when AI is uncertain
Part of Phase 12: Proactive AI Schema Learning
"""

import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime


class QuestionGenerator:
    """Generates smart questions when AI encounters ambiguity."""
    
    QUESTION_TYPES = {
        'field_identification': 'Identify which data belongs to which field',
        'date_format': 'Clarify date format patterns',
        'instructor_identification': 'Identify the instructor',
        'assignment_type': 'Determine if content is an assignment',
        'pattern_confirmation': 'Confirm a detected pattern',
        'ambiguity_resolution': 'Resolve ambiguous content'
    }
    
    def __init__(self, source_id: int, run_id: int):
        self.source_id = source_id
        self.run_id = run_id
        self.questions = []
    
    def analyze_extraction(self, raw_data: str, extracted_data: Dict, confidence: float) -> List[Dict]:
        """Analyze extraction results and generate questions for uncertainties."""
        
        # Only generate questions if confidence is below threshold
        if confidence > 0.8:
            return []
        
        # Check for various ambiguities
        self._check_date_ambiguity(raw_data, extracted_data)
        self._check_instructor_ambiguity(raw_data, extracted_data)
        self._check_assignment_type(raw_data, extracted_data)
        self._check_field_mapping(raw_data, extracted_data)
        
        return self.questions
    
    def _check_date_ambiguity(self, raw_data: str, extracted_data: Dict):
        """Check for ambiguous date formats."""
        date_patterns = [
            (r'Due[:\s]+(\w+\s+\d{1,2},?\s+\d{4})', 'Due: Month Day, Year'),
            (r'Due[:\s]+(\d{1,2}/\d{1,2}/\d{2,4})', 'Due: MM/DD/YYYY'),
            (r'Due[:\s]+(\d{4}-\d{2}-\d{2})', 'Due: YYYY-MM-DD'),
            (r'(\w+\s+\d{1,2}(?:st|nd|rd|th)?)', 'Month Day'),
            (r'Week\s+\d+[:\s]+(\w+\s+\d{1,2})', 'Week N: Date'),
        ]
        
        found_formats = []
        for pattern, name in date_patterns:
            matches = re.findall(pattern, raw_data, re.IGNORECASE)
            if matches:
                found_formats.append({
                    'name': name,
                    'pattern': pattern,
                    'examples': matches[:3]
                })
        
        if len(found_formats) > 1:
            self._add_question(
                question_type='date_format',
                question_text='I found multiple date formats. Which one represents assignment due dates?',
                context={'found_formats': found_formats, 'raw_excerpt': raw_data[:500]},
                options=[f['name'] for f in found_formats] + ['None of these'],
                confidence_before=0.4
            )
    
    def _check_instructor_ambiguity(self, raw_data: str, extracted_data: Dict):
        """Check for ambiguous instructor identification."""
        # Look for potential instructor names
        name_patterns = [
            r'(?:Professor|Prof\.?|Dr\.?|Instructor)[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
            r'(?:taught by|by)[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
            r'([A-Z][a-z]+\s+[A-Z][a-z]+)(?:\s+Section)',
        ]
        
        candidates = []
        for pattern in name_patterns:
            matches = re.findall(pattern, raw_data)
            candidates.extend(matches)
        
        # Deduplicate
        candidates = list(set(candidates))
        
        if len(candidates) > 1:
            self._add_question(
                question_type='instructor_identification',
                question_text='I found multiple potential instructors. Who teaches this course?',
                context={'candidates': candidates, 'raw_excerpt': raw_data[:300]},
                options=candidates + ['Someone else', 'Multiple instructors'],
                confidence_before=0.5
            )
    
    def _check_assignment_type(self, raw_data: str, extracted_data: Dict):
        """Check if content should be treated as assignment."""
        assignment_indicators = ['homework', 'assignment', 'project', 'exercise', 'task', 'submit']
        reading_indicators = ['reading', 'chapter', 'watch', 'review', 'optional']
        
        has_assignment = any(ind in raw_data.lower() for ind in assignment_indicators)
        has_reading = any(ind in raw_data.lower() for ind in reading_indicators)
        
        if has_assignment and has_reading:
            # Find specific examples
            examples = []
            for line in raw_data.split('\n'):
                if any(ind in line.lower() for ind in assignment_indicators + reading_indicators):
                    examples.append(line.strip()[:100])
                    if len(examples) >= 5:
                        break
            
            self._add_question(
                question_type='assignment_type',
                question_text='Should readings be included as assignments, or only homework/projects?',
                context={'examples': examples},
                options=[
                    'Include both readings and homework',
                    'Only homework/projects (not readings)',
                    'Only items with due dates',
                    'Let me specify which types'
                ],
                confidence_before=0.5
            )
    
    def _check_field_mapping(self, raw_data: str, extracted_data: Dict):
        """Check for unclear field mappings."""
        # Check if week numbers could be inferred
        week_pattern = r'Week\s+(\d+)'
        weeks = re.findall(week_pattern, raw_data, re.IGNORECASE)
        
        if weeks and not extracted_data.get('week_number'):
            self._add_question(
                question_type='pattern_confirmation',
                question_text=f'I see "Week X" patterns (found: Week {", ".join(set(weeks[:5]))}). Should I extract these as week numbers?',
                context={'found_weeks': list(set(weeks))},
                options=['Yes, use Week X as week_number', 'No, ignore week patterns', 'Map differently'],
                confidence_before=0.6
            )
    
    def _add_question(self, question_type: str, question_text: str, 
                      context: Dict, options: List[str], confidence_before: float):
        """Add a question to the list."""
        self.questions.append({
            'source_id': self.source_id,
            'run_id': self.run_id,
            'question_type': question_type,
            'question_text': question_text,
            'context': json.dumps(context),
            'options': json.dumps(options),
            'status': 'pending',
            'confidence_before': confidence_before,
            'created_at': datetime.now().isoformat()
        })
    
    def get_questions(self) -> List[Dict]:
        """Return all generated questions."""
        return self.questions


def generate_questions_for_run(source_id: int, run_id: int, 
                                raw_data: str, extracted_data: Dict,
                                confidence: float = 0.5) -> List[Dict]:
    """
    Convenience function to generate questions for a pipeline run.
    
    Args:
        source_id: ID of the data source
        run_id: ID of the pipeline run
        raw_data: Raw scraped content
        extracted_data: What the AI extracted
        confidence: AI's confidence in extraction (0-1)
    
    Returns:
        List of question dictionaries ready for database insertion
    """
    generator = QuestionGenerator(source_id, run_id)
    return generator.analyze_extraction(raw_data, extracted_data, confidence)
