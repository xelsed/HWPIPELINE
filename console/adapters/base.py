"""
Base Adapter - Abstract interface for all data source adapters
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional, Dict, Any
import json


# ============================================================
# UNIFIED SCHEMA - All sources normalize to this
# ============================================================

@dataclass
class UnifiedAssignment:
    """
    Normalized assignment schema that all adapters output.
    This is the single source of truth for the pipeline.
    """
    # Identity
    id: str                          # Unique ID: "{source}_{source_id}"
    title: str
    
    # Description
    description: str = ""
    requirements: List[str] = field(default_factory=list)
    
    # Timing
    due_date: Optional[str] = None   # ISO format: YYYY-MM-DD
    due_time: Optional[str] = None   # HH:MM (24hr)
    
    # Course context
    course_id: str = ""
    course_name: str = ""
    instructor: str = ""
    section: str = ""
    
    # Calendar mapping
    semester: str = ""               # fall, spring, summer
    year: int = 2025
    week_number: Optional[int] = None
    
    # Resources
    readings: List[str] = field(default_factory=list)
    resources: List[Dict] = field(default_factory=list)
    
    # Source tracking
    source_type: str = ""            # github, brightspace, manual
    source_url: str = ""
    source_raw: Dict = field(default_factory=dict)  # Original data
    
    # Metadata
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, default=str)


@dataclass
class SyncResult:
    """Result of a sync operation."""
    source_type: str
    source_name: str
    status: str                      # success, error, partial
    assignments_found: int = 0
    assignments_new: int = 0
    assignments_updated: int = 0
    errors: List[str] = field(default_factory=list)
    started_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None
    duration_seconds: float = 0.0


# ============================================================
# BASE ADAPTER - All source adapters inherit from this
# ============================================================

class BaseAdapter(ABC):
    """
    Abstract base class for all data source adapters.
    
    Each adapter must implement:
    - test_connection(): Verify we can connect to the source
    - fetch_assignments(): Get assignments from the source
    - normalize(): Convert source data to UnifiedAssignment
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.name = self.__class__.__name__
        self.source_type = "unknown"
    
    @abstractmethod
    def test_connection(self) -> bool:
        """Test if we can connect to the data source."""
        pass
    
    @abstractmethod
    def fetch_raw(self) -> List[Dict]:
        """Fetch raw data from the source."""
        pass
    
    @abstractmethod
    def normalize(self, raw_data: Dict) -> UnifiedAssignment:
        """Convert raw source data to unified schema."""
        pass
    
    def sync(self) -> SyncResult:
        """
        Full sync operation: fetch, normalize, return results.
        """
        result = SyncResult(
            source_type=self.source_type,
            source_name=self.name,
            status="in_progress"
        )
        
        start_time = datetime.now()
        
        try:
            # Test connection
            if not self.test_connection():
                result.status = "error"
                result.errors.append("Connection test failed")
                return result
            
            # Fetch raw data
            raw_items = self.fetch_raw()
            result.assignments_found = len(raw_items)
            
            # Normalize each item
            assignments = []
            for item in raw_items:
                try:
                    normalized = self.normalize(item)
                    assignments.append(normalized)
                except Exception as e:
                    result.errors.append(f"Normalize error: {str(e)}")
            
            result.status = "success" if not result.errors else "partial"
            result.assignments_new = len(assignments)
            
        except Exception as e:
            result.status = "error"
            result.errors.append(str(e))
        
        result.completed_at = datetime.now().isoformat()
        result.duration_seconds = (datetime.now() - start_time).total_seconds()
        
        return result
    
    def get_assignments(self) -> List[UnifiedAssignment]:
        """Fetch and normalize all assignments."""
        raw_items = self.fetch_raw()
        return [self.normalize(item) for item in raw_items]


# ============================================================
# ADAPTER REGISTRY - Track all available adapters
# ============================================================

class AdapterRegistry:
    """Registry of all available data source adapters."""
    
    _adapters: Dict[str, type] = {}
    
    @classmethod
    def register(cls, name: str, adapter_class: type):
        """Register an adapter class."""
        cls._adapters[name] = adapter_class
    
    @classmethod
    def get(cls, name: str) -> Optional[type]:
        """Get an adapter class by name."""
        return cls._adapters.get(name)
    
    @classmethod
    def list_all(cls) -> List[str]:
        """List all registered adapter names."""
        return list(cls._adapters.keys())
    
    @classmethod
    def create(cls, name: str, config: Dict = None) -> Optional[BaseAdapter]:
        """Create an adapter instance by name."""
        adapter_class = cls.get(name)
        if adapter_class:
            return adapter_class(config)
        return None
