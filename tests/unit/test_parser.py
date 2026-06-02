"""Tests for PSET file parser."""

import pytest
import tempfile
import os
from pset_validator.parser import (
    parse_pset_file,
    parse_ifc_property_types,
    parse_revit_parameter,
    extract_raw_property_type_tokens,
    strip_ifc_type_prefix,
    PropertyValueType,
)


def test_parse_propertyset_line(temp_pset_file):
    """Test PropertySet line parsing matches Revit behavior."""
    content = "PropertySet:\tTestPset\tI\tIfcSpace,IfcWall\n"
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = parse_pset_file(temp_pset_file)
    assert len(result) == 1
    assert result[0].name == "TestPset"
    assert result[0].level == "I"
    assert "IfcSpace" in result[0].entities
    assert "IfcWall" in result[0].entities


def test_parse_propertyset_case_insensitive(temp_pset_file):
    """Test PropertySet prefix is case-insensitive."""
    content = "propertyset:\tTestPset\tI\tIfcSpace\n"
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = parse_pset_file(temp_pset_file)
    assert len(result) == 1
    assert result[0].name == "TestPset"


def test_parse_property_line(temp_pset_file):
    """Test property line parsing."""
    content = "PropertySet:\tTestPset\tI\tIfcSpace\n\tPropertyName\tLABEL\tRevitParam\n"
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = parse_pset_file(temp_pset_file)
    assert len(result) == 1
    assert len(result[0].properties) == 1
    assert result[0].properties[0].name == "PropertyName"
    assert result[0].properties[0].raw_data_type == "LABEL"
    assert result[0].properties[0].revit_parameter == "RevitParam"


def test_parse_data_type_simple():
    """Test simple data type parsing (LABEL)."""
    value_type, types = parse_ifc_property_types("LABEL")
    assert value_type == PropertyValueType.SINGLE_VALUE
    assert types == ["LABEL"]


def test_parse_data_type_complex():
    """Test complex data type parsing (PropertySingleValue.LABEL/TEXT)."""
    value_type, types = parse_ifc_property_types("PropertySingleValue.LABEL/TEXT")
    assert value_type == PropertyValueType.SINGLE_VALUE
    assert "LABEL" in types
    assert "TEXT" in types


def test_parse_data_type_without_property_prefix():
    """Test data type parsing without Property prefix."""
    value_type, types = parse_ifc_property_types("SingleValue.LABEL")
    assert value_type == PropertyValueType.SINGLE_VALUE
    assert types == ["LABEL"]


def test_parse_data_type_with_ifc_prefix():
    """Test data type parsing with Ifc prefix (Revit strips it; validator rejects it in files)."""
    value_type, types = parse_ifc_property_types("IfcLabel")
    assert value_type == PropertyValueType.SINGLE_VALUE
    assert types == ["Label"]
    assert extract_raw_property_type_tokens("IfcLabel") == ["IfcLabel"]
    assert strip_ifc_type_prefix("IfcLabel") == "Label"


def test_extract_raw_property_type_tokens_complex():
    """Test raw token extraction for compound type strings."""
    assert extract_raw_property_type_tokens("PropertySingleValue.IfcLabel/IfcText") == [
        "IfcLabel",
        "IfcText",
    ]


def test_parse_revit_parameter_builtin():
    """Test BuiltInParameter parsing."""
    param, is_builtin, builtin_name = parse_revit_parameter("BuiltInParameter.ELEMENT_ID")
    assert param is None
    assert is_builtin is True
    assert builtin_name == "ELEMENT_ID"


def test_parse_revit_parameter_custom():
    """Test custom parameter parsing."""
    param, is_builtin, builtin_name = parse_revit_parameter("CustomParameter")
    assert param == "CustomParameter"
    assert is_builtin is False
    assert builtin_name is None


def test_parse_revit_parameter_case_insensitive():
    """Test BuiltInParameter prefix is case-insensitive."""
    param, is_builtin, builtin_name = parse_revit_parameter("builtinparameter.ELEMENT_ID")
    assert is_builtin is True
    assert builtin_name == "ELEMENT_ID"


def test_skip_comments_and_empty_lines(temp_pset_file):
    """Test that comments and empty lines are skipped."""
    content = "# Comment line\n\nPropertySet:\tTestPset\tI\tIfcSpace\n\tProp\tLABEL\n"
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = parse_pset_file(temp_pset_file)
    assert len(result) == 1
    assert len(result[0].properties) == 1


def test_entities_separated_by_comma_semicolon_space(temp_pset_file):
    """Test entity list parsing with different separators."""
    content = "PropertySet:\tTestPset\tI\tIfcSpace,IfcWall;IfcDoor IfcWindow\n"
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = parse_pset_file(temp_pset_file)
    assert len(result) == 1
    entities = result[0].entities
    assert "IfcSpace" in entities
    assert "IfcWall" in entities
    assert "IfcDoor" in entities
    assert "IfcWindow" in entities


def test_property_outside_propertyset_skipped(temp_pset_file):
    """Test that properties outside PropertySet block are skipped."""
    content = "\tProp\tLABEL\nPropertySet:\tTestPset\tI\tIfcSpace\n\tProp2\tLABEL\n"
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = parse_pset_file(temp_pset_file)
    assert len(result) == 1
    assert len(result[0].properties) == 1
    assert result[0].properties[0].name == "Prop2"


def test_property_without_revit_parameter(temp_pset_file):
    """Test property without Revit parameter."""
    content = "PropertySet:\tTestPset\tI\tIfcSpace\n\tProp\tLABEL\n"
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = parse_pset_file(temp_pset_file)
    assert len(result[0].properties) == 1
    assert result[0].properties[0].revit_parameter is None


def test_multiple_property_sets(temp_pset_file):
    """Test parsing multiple property sets."""
    content = """PropertySet:\tPset1\tI\tIfcSpace
\tProp1\tLABEL
PropertySet:\tPset2\tT\tIfcWall
\tProp2\tTEXT
"""
    with open(temp_pset_file, "w", encoding="utf-8") as f:
        f.write(content)

    result = parse_pset_file(temp_pset_file)
    assert len(result) == 2
    assert result[0].name == "Pset1"
    assert result[1].name == "Pset2"



