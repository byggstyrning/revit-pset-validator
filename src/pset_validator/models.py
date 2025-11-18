"""Pydantic models for validation results."""

from pydantic import BaseModel
from enum import Enum
from typing import List, Optional


class IssueSeverity(str, Enum):
    """Severity level for validation issues."""

    ERROR = "error"
    WARNING = "warning"


class ValidationIssue(BaseModel):
    """A single validation issue found in a PSET file."""

    severity: IssueSeverity
    line_number: Optional[int] = None
    message: str
    entity: Optional[str] = None
    property_name: Optional[str] = None
    property_set: Optional[str] = None
    suggestion: Optional[str] = None  # Suggested fix


class ValidationResult(BaseModel):
    """Complete validation result for a PSET file."""

    file_path: str
    is_valid: bool
    errors_count: int
    warnings_count: int
    issues: List[ValidationIssue]
    property_sets_count: int
    total_properties_count: int



