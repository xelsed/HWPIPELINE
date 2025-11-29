"""
Console utilities
"""

from .diff_generator import generate_diff, detect_ai_inferences, format_value_for_display
from .question_generator import QuestionGenerator, generate_questions_for_run
from .learning_applier import LearningApplier, create_learning_from_answer

__all__ = [
    'generate_diff', 'detect_ai_inferences', 'format_value_for_display',
    'QuestionGenerator', 'generate_questions_for_run',
    'LearningApplier', 'create_learning_from_answer'
]
