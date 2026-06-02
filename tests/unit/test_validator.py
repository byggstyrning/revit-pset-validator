"""Tests for PSET validator."""

import pytest
import tempfile
import os
from pset_validator.validator import PSETValidator
from pset_validator.models import IssueSeverity


@pytest.fixture
def validator():
    """Create a validator instance."""
    return PSETValidator()


def test_entity_case_validation(validator):
    """Test that IFCSPACE is flagged as error."""
    issues = validator.validate_entity_names(["IFCSPACE"], 1)
    assert len(issues) == 1
    assert issues[0].severity == IssueSeverity.ERROR
    assert "IFCSPACE" in issues[0].message
    assert "IfcSpace" in issues[0].suggestion


def test_valid_entity_names(validator):
    """Test that IfcSpace passes validation."""
    issues = validator.validate_entity_names(["IfcSpace", "IfcWall"], 1)
    assert len(issues) == 0


def test_entity_without_ifc_prefix(validator):
    """Test entity without Ifc prefix is flagged."""
    issues = validator.validate_entity_names(["Space"], 1)
    assert len(issues) == 1
    assert issues[0].severity == IssueSeverity.ERROR


def test_data_type_validation(validator, temp_pset_file):
    """Test valid/invalid data types."""
    from pset_validator.parser import Property, PropertyValueType

    # Valid data type
    prop = Property(
        name="TestProp",
        raw_data_type="LABEL",
        property_value_type=PropertyValueType.SINGLE_VALUE,
        property_types=["LABEL"],
        line_number=1,
    )
    issues = validator.validate_data_types(prop)
    assert len(issues) == 0

    # Invalid data type
    prop_invalid = Property(
        name="TestProp",
        raw_data_type="INVALID_TYPE",
        property_value_type=PropertyValueType.SINGLE_VALUE,
        property_types=["INVALID_TYPE"],
        line_number=1,
    )
    issues = validator.validate_data_types(prop_invalid)
    assert len(issues) == 1
    assert issues[0].severity == IssueSeverity.ERROR


def test_ifc_prefixed_data_type_rejected(validator):
    """Test that Ifc-prefixed data types are rejected (use parsed Revit PropertyType names)."""
    from pset_validator.parser import Property, PropertyValueType

    prop = Property(
        name="TestProp",
        raw_data_type="IfcLabel",
        property_value_type=PropertyValueType.SINGLE_VALUE,
        property_types=["Label"],
        line_number=1,
    )
    issues = validator.validate_data_types(prop)
    assert len(issues) == 1
    assert issues[0].severity == IssueSeverity.ERROR
    assert "Ifc" in issues[0].message
    assert "Label" in issues[0].suggestion


def test_ifc_prefixed_data_type_in_file(validator, temp_pset_file):
    """Test file validation flags Ifc-prefixed types."""
    content = """PropertySet:\tTestPset\tI\tIfcSpace
\tProp\tIfcText\tRevitParam
"""
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = validator.validate_file(temp_pset_file)
    assert result.is_valid is False
    ifc_prefix_issues = [
        issue for issue in result.issues if "unnecessary 'Ifc' prefix" in issue.message
    ]
    assert len(ifc_prefix_issues) == 1


def test_duplicate_properties(validator, temp_pset_file):
    """Test detection of duplicate properties."""
    content = """PropertySet:\tTestPset\tI\tIfcSpace
\tProp1\tLABEL
\tProp1\tTEXT
"""
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = validator.validate_file(temp_pset_file)
    duplicate_issues = [
        issue for issue in result.issues if "Duplicate property" in issue.message
    ]
    assert len(duplicate_issues) == 1
    assert duplicate_issues[0].severity == IssueSeverity.WARNING


def test_empty_property_set(validator, temp_pset_file):
    """Test warning for empty property sets."""
    content = "PropertySet:\tTestPset\tI\tIfcSpace\n"
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = validator.validate_file(temp_pset_file)
    empty_issues = [
        issue for issue in result.issues if "no properties" in issue.message
    ]
    assert len(empty_issues) == 1
    assert empty_issues[0].severity == IssueSeverity.WARNING


def test_missing_revit_parameter(validator, temp_pset_file):
    """Test warning for missing Revit parameter mapping."""
    content = """PropertySet:\tTestPset\tI\tIfcSpace
\tProp1\tLABEL
\tProp2\tLABEL\tRevitParam
"""
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = validator.validate_file(temp_pset_file)
    missing_param_issues = [
        issue for issue in result.issues if "missing Revit parameter" in issue.message
    ]
    assert len(missing_param_issues) == 1
    assert missing_param_issues[0].severity == IssueSeverity.WARNING


def test_propertyset_line_format(validator):
    """Test PropertySet line format validation."""
    # Valid format
    issues = validator.validate_propertyset_line_format(
        "PropertySet:\tName\tI\tIfcSpace", 1
    )
    assert len(issues) == 0

    # Invalid format (too few parts)
    issues = validator.validate_propertyset_line_format("PropertySet:\tName\tI", 1)
    assert len(issues) == 1
    assert issues[0].severity == IssueSeverity.ERROR


def test_property_outside_propertyset(validator):
    """Test warning for properties outside PropertySet block."""
    issues = validator.validate_property_line_format("\tProp\tLABEL", 1, False)
    assert len(issues) == 1
    assert issues[0].severity == IssueSeverity.WARNING
    assert "outside PropertySet block" in issues[0].message


def test_validate_file_complete(validator, temp_pset_file):
    """Test complete file validation."""
    content = """PropertySet:\tByggpartner\tI\tIfcSpace
\tBSABe\t\tLABEL\t\tBSABe
\tBSABwr\t\tLABEL\t\tBSABwr
\tTypeID\t\tLABEL\t\tType Mark
"""
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = validator.validate_file(temp_pset_file)
    assert result.is_valid is True
    assert result.property_sets_count == 1
    assert result.total_properties_count == 3


def test_validate_file_with_errors(validator, temp_pset_file):
    """Test file validation with errors."""
    content = """PropertySet:\tTestPset\tI\tIFCSPACE
\tProp\tINVALID_TYPE
"""
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = validator.validate_file(temp_pset_file)
    assert result.is_valid is False
    assert result.errors_count > 0



