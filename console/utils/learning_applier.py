"""
Learning Applier - Applies source-specific learnings before AI extraction
Part of Phase 12: Proactive AI Schema Learning
"""

import re
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
from dateutil import parser as date_parser


class LearningApplier:
    """Applies learned patterns to improve extraction for a specific source."""
    
    def __init__(self, learnings: List[Dict]):
        """
        Initialize with learnings from database.
        
        Args:
            learnings: List of learning dictionaries from source_learnings table
        """
        # Sort by confidence (highest first)
        self.learnings = sorted(learnings, key=lambda x: x.get('confidence', 0), reverse=True)
        self.applied = []
        self.results = {}
    
    def apply_all(self, raw_data: str, partial_extraction: Dict = None) -> Dict:
        """
        Apply all learnings to raw data.
        
        Args:
            raw_data: Raw scraped content
            partial_extraction: Existing extracted data to enhance
        
        Returns:
            Enhanced extraction with applied learnings
        """
        result = partial_extraction or {}
        
        for learning in self.learnings:
            learning_type = learning.get('learning_type', '')
            
            if learning_type == 'date_format':
                self._apply_date_learning(learning, raw_data, result)
            elif learning_type == 'field_mapping':
                self._apply_field_mapping(learning, raw_data, result)
            elif learning_type == 'instructor':
                self._apply_instructor_learning(learning, raw_data, result)
            elif learning_type == 'selector':
                self._apply_selector_learning(learning, raw_data, result)
            elif learning_type == 'pattern':
                self._apply_pattern_learning(learning, raw_data, result)
            elif learning_type == 'assignment_filter':
                self._apply_filter_learning(learning, raw_data, result)
        
        return result
    
    def _apply_date_learning(self, learning: Dict, raw_data: str, result: Dict):
        """Apply a date format learning."""
        pattern = learning.get('pattern', '')
        if not pattern:
            return
        
        try:
            matches = re.findall(pattern, raw_data, re.IGNORECASE)
            if matches:
                # Try to parse the first match
                date_str = matches[0] if isinstance(matches[0], str) else matches[0][0]
                parsed = date_parser.parse(date_str, fuzzy=True)
                
                if 'due_dates' not in result:
                    result['due_dates'] = []
                
                result['due_dates'].append({
                    'raw': date_str,
                    'parsed': parsed.strftime('%Y-%m-%d'),
                    'from_learning': learning['id']
                })
                
                self.applied.append({
                    'learning_id': learning['id'],
                    'type': 'date_format',
                    'success': True,
                    'matches': len(matches)
                })
        except Exception as e:
            self.applied.append({
                'learning_id': learning['id'],
                'type': 'date_format',
                'success': False,
                'error': str(e)
            })
    
    def _apply_instructor_learning(self, learning: Dict, raw_data: str, result: Dict):
        """Apply instructor identification learning."""
        pattern = learning.get('pattern', '')
        example_output = learning.get('example_output', '')
        
        if pattern:
            try:
                matches = re.findall(pattern, raw_data, re.IGNORECASE)
                if matches:
                    result['instructor'] = matches[0]
                    self.applied.append({
                        'learning_id': learning['id'],
                        'type': 'instructor',
                        'success': True
                    })
                    return
            except:
                pass
        
        # Fallback: use example output if it appears in raw data
        if example_output and example_output.lower() in raw_data.lower():
            result['instructor'] = example_output
            self.applied.append({
                'learning_id': learning['id'],
                'type': 'instructor',
                'success': True,
                'method': 'exact_match'
            })
    
    def _apply_field_mapping(self, learning: Dict, raw_data: str, result: Dict):
        """Apply a field mapping learning."""
        pattern = learning.get('pattern', '')
        description = learning.get('description', '')
        
        if not pattern:
            return
        
        try:
            # Pattern format: "field_name:regex_pattern"
            if ':' in pattern:
                field_name, regex = pattern.split(':', 1)
                matches = re.findall(regex, raw_data, re.IGNORECASE)
                if matches:
                    result[field_name] = matches[0] if len(matches) == 1 else matches
                    self.applied.append({
                        'learning_id': learning['id'],
                        'type': 'field_mapping',
                        'field': field_name,
                        'success': True
                    })
        except Exception as e:
            self.applied.append({
                'learning_id': learning['id'],
                'type': 'field_mapping',
                'success': False,
                'error': str(e)
            })
    
    def _apply_selector_learning(self, learning: Dict, raw_data: str, result: Dict):
        """Apply a CSS/HTML selector learning."""
        # This would be used during scraping phase
        # Store selector for adapter to use
        if 'selectors' not in result:
            result['selectors'] = []
        
        result['selectors'].append({
            'selector': learning.get('pattern', ''),
            'description': learning.get('description', ''),
            'learning_id': learning['id']
        })
        
        self.applied.append({
            'learning_id': learning['id'],
            'type': 'selector',
            'success': True
        })
    
    def _apply_pattern_learning(self, learning: Dict, raw_data: str, result: Dict):
        """Apply a generic pattern learning."""
        pattern = learning.get('pattern', '')
        description = learning.get('description', '')
        
        if not pattern:
            return
        
        try:
            matches = re.findall(pattern, raw_data, re.IGNORECASE)
            if matches:
                # Store in patterns_matched for downstream processing
                if 'patterns_matched' not in result:
                    result['patterns_matched'] = []
                
                result['patterns_matched'].append({
                    'learning_id': learning['id'],
                    'pattern': pattern,
                    'description': description,
                    'matches': matches[:10]  # Limit to 10
                })
                
                self.applied.append({
                    'learning_id': learning['id'],
                    'type': 'pattern',
                    'success': True,
                    'matches': len(matches)
                })
        except Exception as e:
            self.applied.append({
                'learning_id': learning['id'],
                'type': 'pattern',
                'success': False,
                'error': str(e)
            })
    
    def _apply_filter_learning(self, learning: Dict, raw_data: str, result: Dict):
        """Apply assignment filter learning (what to include/exclude)."""
        filter_rule = learning.get('pattern', '')
        
        if 'filters' not in result:
            result['filters'] = []
        
        result['filters'].append({
            'rule': filter_rule,
            'description': learning.get('description', ''),
            'learning_id': learning['id']
        })
        
        self.applied.append({
            'learning_id': learning['id'],
            'type': 'filter',
            'success': True
        })
    
    def get_applied_learnings(self) -> List[Dict]:
        """Return list of learnings that were applied."""
        return self.applied
    
    def get_success_rate(self) -> float:
        """Calculate success rate of applied learnings."""
        if not self.applied:
            return 0.0
        
        successful = sum(1 for a in self.applied if a.get('success', False))
        return successful / len(self.applied)


def create_learning_from_answer(source_id: int, question: Dict, answer: str) -> Dict:
    """
    Create a learning from a user's answer to a question.
    
    Args:
        source_id: ID of the data source
        question: The question dictionary
        answer: User's answer
    
    Returns:
        Learning dictionary ready for database insertion
    """
    question_type = question.get('question_type', '')
    context = json.loads(question.get('context', '{}'))
    
    learning = {
        'source_id': source_id,
        'question_id': question.get('id'),
        'learning_type': question_type,
        'confidence': 0.6,  # Start at 60%
        'times_applied': 0,
        'success_count': 0,
        'created_at': datetime.now().isoformat()
    }
    
    if question_type == 'date_format':
        # User selected a date format
        formats = context.get('found_formats', [])
        selected = next((f for f in formats if f['name'] == answer), None)
        if selected:
            learning['pattern'] = selected['pattern']
            learning['description'] = f"Date format: {answer}"
            learning['example_input'] = selected['examples'][0] if selected['examples'] else ''
    
    elif question_type == 'instructor_identification':
        learning['pattern'] = re.escape(answer)
        learning['description'] = f"Instructor is: {answer}"
        learning['example_output'] = answer
    
    elif question_type == 'assignment_type':
        learning['learning_type'] = 'assignment_filter'
        learning['pattern'] = answer
        learning['description'] = f"Assignment filtering: {answer}"
    
    elif question_type == 'pattern_confirmation':
        if 'Yes' in answer:
            # Extract the pattern they confirmed
            learning['pattern'] = r'Week\s+(\d+)'
            learning['description'] = 'Extract week numbers from "Week X" pattern'
    
    return learning
