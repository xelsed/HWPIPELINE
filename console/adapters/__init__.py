"""Adapters package - normalizes data from multiple sources."""

from .base import (
    BaseAdapter,
    UnifiedAssignment,
    SyncResult,
    AdapterRegistry
)

from .github_adapter import GitHubITPAdapter
from .brightspace_adapter import BrightspaceAdapter, ManualEntryAdapter

__all__ = [
    "BaseAdapter",
    "UnifiedAssignment",
    "SyncResult", 
    "AdapterRegistry",
    "GitHubITPAdapter",
    "BrightspaceAdapter",
    "ManualEntryAdapter"
]
