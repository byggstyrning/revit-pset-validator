"""Tests for validation models."""

import pytest
from pset_validator.models import ValidationIssue, ValidationResult, IssueSeverity


def test_validation_issue_creation():
    """Test creating a validation issue."""
    issue = ValidationIssue(
        severity=IssueSeverity.ERROR,
        line_number=10,
        message="Test error",
        entity="IfcSpace",
        suggestion="Fix it",
    )
    assert issue.severity == IssueSeverity.ERROR
    assert issue.line_number == 10
    assert issue.message == "Test error"
    assert issue.entity == "IfcSpace"
    assert issue.suggestion == "Fix it"


def test_validation_result_creation():
    """Test creating a validation result."""
    result = ValidationResult(
        file_path="test.txt",
        is_valid=True,
        errors_count=0,
        warnings_count=1,
        issues=[
            ValidationIssue(
                severity=IssueSeverity.WARNING,
                message="Test warning",
            )
        ],
        property_sets_count=1,
        total_properties_count=5,
    )
    assert result.is_valid is True
    assert result.errors_count == 0
    assert result.warnings_count == 1
    assert len(result.issues) == 1


def test_validation_result_json_serialization():
    """Test JSON serialization of validation result."""
    result = ValidationResult(
        file_path="test.txt",
        is_valid=True,
        errors_count=0,
        warnings_count=0,
        issues=[],
        property_sets_count=1,
        total_properties_count=5,
    )
    json_str = result.model_dump_json()
    assert "test.txt" in json_str
    assert "is_valid" in json_str



