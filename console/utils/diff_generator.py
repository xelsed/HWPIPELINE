"""
Diff Generator - Compare JSON objects and generate transformation metadata
"""

import json
from typing import Dict, List, Any, Tuple


def generate_diff(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate a diff between two JSON objects.
    
    Returns:
        {
            "changes": [
                {
                    "type": "added|removed|modified|renamed",
                    "field": "field_name",
                    "before": value,
                    "after": value,
                    "path": "nested.field.path"
                }
            ],
            "summary": {
                "added": count,
                "removed": count,
                "modified": count
            }
        }
    """
    changes = []
    
    # Track all keys
    before_keys = set(before.keys()) if before else set()
    after_keys = set(after.keys()) if after else set()
    
    # Added fields
    for key in after_keys - before_keys:
        changes.append({
            "type": "added",
            "field": key,
            "before": None,
            "after": after[key],
            "path": key
        })
    
    # Removed fields
    for key in before_keys - after_keys:
        changes.append({
            "type": "removed",
            "field": key,
            "before": before[key],
            "after": None,
            "path": key
        })
    
    # Modified fields
    for key in before_keys & after_keys:
        before_val = before[key]
        after_val = after[key]
        
        if before_val != after_val:
            # Check if it's a rename (similar values)
            change_type = "modified"
            if isinstance(before_val, str) and isinstance(after_val, str):
                # Simple heuristic: if strings are similar, might be renamed
                if len(before_val) > 0 and len(after_val) > 0:
                    if before_val.lower() in after_val.lower() or after_val.lower() in before_val.lower():
                        change_type = "renamed"
            
            changes.append({
                "type": change_type,
                "field": key,
                "before": before_val,
                "after": after_val,
                "path": key
            })
    
    # Generate summary
    summary = {
        "added": len([c for c in changes if c["type"] == "added"]),
        "removed": len([c for c in changes if c["type"] == "removed"]),
        "modified": len([c for c in changes if c["type"] in ["modified", "renamed"]])
    }
    
    return {
        "changes": changes,
        "summary": summary
    }


def detect_ai_inferences(changes: List[Dict[str, Any]], inferences: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Mark fields that were AI-inferred based on inference metadata.
    
    Args:
        changes: List of change objects from generate_diff
        inferences: List of inference metadata from AI extraction
        
    Returns:
        Updated changes list with inference markers
    """
    if not inferences:
        return changes
    
    inference_fields = {inf.get("field"): inf for inf in inferences}
    
    for change in changes:
        field = change["field"]
        if field in inference_fields:
            change["is_inferred"] = True
            change["inference_confidence"] = inference_fields[field].get("confidence", "unknown")
            change["inference_reasoning"] = inference_fields[field].get("reasoning", "")
    
    return changes


def format_value_for_display(value: Any, max_length: int = 100) -> str:
    """
    Format a value for display in diff view.
    """
    if value is None:
        return "null"
    elif isinstance(value, bool):
        return str(value).lower()
    elif isinstance(value, (int, float)):
        return str(value)
    elif isinstance(value, str):
        if len(value) > max_length:
            return value[:max_length] + "..."
        return value
    elif isinstance(value, (list, dict)):
        json_str = json.dumps(value, indent=2)
        if len(json_str) > max_length:
            return json_str[:max_length] + "..."
        return json_str
    else:
        return str(value)
