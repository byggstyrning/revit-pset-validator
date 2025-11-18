"""Pytest configuration and fixtures."""

import pytest
import tempfile
import os
from pathlib import Path


def get_resource_path(filename: str) -> Path:
    """Get path to a test resource file."""
    resources_dir = Path(__file__).parent / "resources"
    return resources_dir / filename


@pytest.fixture
def temp_pset_file():
    """Create a temporary PSET file for testing."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        yield f.name
    if os.path.exists(f.name):
        os.unlink(f.name)


@pytest.fixture
def sample_pset_content():
    """Sample PSET file content for testing."""
    return """# User Defined PropertySet Definition File
PropertySet:	Byggpartner	I	IfcSpace
	BSABe			LABEL		BSABe
	BSABwr			LABEL		BSABwr
	TypeID			LABEL		Type Mark
"""


@pytest.fixture
def default_pset_file():
    """Get path to the default PSET template from Autodesk."""
    return str(get_resource_path("DefaultUserDefinedParameterSets.txt"))

