"""
Brightspace (NYU LMS) Adapter
-----------------------------
Fetches assignments from NYU Brightspace.
Requires NYU credentials/API access.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import os

from .base import BaseAdapter, UnifiedAssignment, AdapterRegistry


class BrightspaceAdapter(BaseAdapter):
    """
    Adapter for NYU Brightspace LMS.
    
    NOTE: Brightspace requires authentication via NYU SSO.
    This adapter supports:
    1. API access (if you have API credentials)
    2. Manual CSV export import
    3. Future: Browser automation with user session
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.source_type = "brightspace"
        self.name = "NYU Brightspace"
        
        # Config
        self.api_url = config.get("api_url", "https://brightspace.nyu.edu/d2l/api")
        self.oauth_token = config.get("oauth_token")
        self.csv_path = config.get("csv_path")  # For manual import
        
    def test_connection(self) -> bool:
        """
        Test connection to Brightspace.
        Returns True if we can connect (or if using CSV mode).
        """
        if self.csv_path:
            return os.path.exists(self.csv_path)
        
        if not self.oauth_token:
            print("⚠️  Brightspace requires OAuth token or CSV file")
            return False
        
        # TODO: Test API connection
        return False
    
    def fetch_raw(self) -> List[Dict]:
        """
        Fetch assignments from Brightspace.
        """
        if self.csv_path and os.path.exists(self.csv_path):
            return self._load_from_csv()
        
        if self.oauth_token:
            return self._fetch_from_api()
        
        return []
    
    def _load_from_csv(self) -> List[Dict]:
        """Load assignments from exported CSV file."""
        import csv
        
        assignments = []
        
        try:
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    assignments.append(dict(row))
        except Exception as e:
            print(f"Error loading CSV: {e}")
        
        return assignments
    
    def _fetch_from_api(self) -> List[Dict]:
        """
        Fetch from Brightspace API.
        
        Brightspace D2L API endpoints:
        - /d2l/api/le/{version}/courses/ - List courses
        - /d2l/api/le/{version}/{orgUnitId}/grades/ - Get grades
        - /d2l/api/le/{version}/{orgUnitId}/dropbox/ - Get assignments
        """
        # TODO: Implement API calls
        # This requires OAuth 2.0 authentication
        print("⚠️  Brightspace API integration not yet implemented")
        return []
    
    def normalize(self, raw_data: Dict) -> UnifiedAssignment:
        """Convert Brightspace data to unified schema."""
        
        # Map Brightspace fields to unified schema
        # Brightspace CSV typically has:
        # - Name, Description, Due Date, Points, etc.
        
        due_date = raw_data.get("Due Date", raw_data.get("due_date", ""))
        if due_date:
            # Try to parse various date formats
            try:
                from dateutil import parser
                dt = parser.parse(due_date)
                due_date = dt.strftime("%Y-%m-%d")
            except:
                due_date = None
        
        return UnifiedAssignment(
            id=f"brightspace_{raw_data.get('Id', raw_data.get('id', ''))}",
            title=raw_data.get("Name", raw_data.get("name", "")),
            description=raw_data.get("Description", raw_data.get("description", "")),
            due_date=due_date,
            course_id=raw_data.get("Course", raw_data.get("course_id", "")),
            course_name=raw_data.get("Course Name", raw_data.get("course_name", "")),
            source_type="brightspace",
            source_url=f"https://brightspace.nyu.edu/d2l/home",
            source_raw=raw_data
        )


class ManualEntryAdapter(BaseAdapter):
    """
    Adapter for manually entered assignments.
    Stores data in a local JSON file.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.source_type = "manual"
        self.name = "Manual Entry"
        
        self.data_file = config.get("data_file", "manual_assignments.json")
    
    def test_connection(self) -> bool:
        return True
    
    def fetch_raw(self) -> List[Dict]:
        import json
        
        if os.path.exists(self.data_file):
            with open(self.data_file, 'r') as f:
                return json.load(f)
        return []
    
    def normalize(self, raw_data: Dict) -> UnifiedAssignment:
        return UnifiedAssignment(
            id=f"manual_{raw_data.get('id', datetime.now().timestamp())}",
            title=raw_data.get("title", ""),
            description=raw_data.get("description", ""),
            due_date=raw_data.get("due_date"),
            course_id=raw_data.get("course_id", ""),
            course_name=raw_data.get("course_name", ""),
            instructor=raw_data.get("instructor", ""),
            source_type="manual",
            source_raw=raw_data
        )
    
    def add_assignment(self, assignment: Dict) -> bool:
        """Add a new manual assignment."""
        import json
        
        assignments = self.fetch_raw()
        assignment["id"] = str(datetime.now().timestamp())
        assignments.append(assignment)
        
        with open(self.data_file, 'w') as f:
            json.dump(assignments, f, indent=2)
        
        return True


# Register adapters
AdapterRegistry.register("brightspace", BrightspaceAdapter)
AdapterRegistry.register("manual", ManualEntryAdapter)
