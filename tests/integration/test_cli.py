"""Integration tests for CLI."""

import pytest
import subprocess
import tempfile
import os
import json
from pathlib import Path


@pytest.fixture
def sample_pset_file():
    """Use a test PSET file from resources folder."""
    # Use test file based on Autodesk default template
    resources_dir = Path(__file__).parent.parent / "resources"
    pset_file = resources_dir / "test_sample.pset.txt"
    return str(pset_file)


def test_cli_validation(sample_pset_file):
    """Test CLI validation workflow."""
    from pset_validator.validator import PSETValidator
    from pset_validator.__main__ import print_validation_results

    validator = PSETValidator()
    result = validator.validate_file(sample_pset_file)
    
    assert result.is_valid is True
    assert result.property_sets_count == 2
    assert result.total_properties_count == 10


def test_cli_json_output(sample_pset_file):
    """Test CLI JSON output format."""
    from pset_validator.validator import PSETValidator

    validator = PSETValidator()
    result = validator.validate_file(sample_pset_file)
    
    # Test JSON serialization
    json_output = result.model_dump_json(indent=2)
    parsed = json.loads(json_output)
    
    assert parsed["is_valid"] is True
    assert parsed["property_sets_count"] == 2
    assert "issues" in parsed

