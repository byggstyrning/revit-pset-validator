"""PSET file parser matching Revit PropertyMap.cs LoadUserDefinedPset() exactly."""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from enum import Enum


class PropertyValueType(str, Enum):
    """IFC Property Value Types (from PropertyMap.cs ParseIfcPropertyTypes)."""

    SINGLE_VALUE = "SingleValue"
    ENUMERATED_VALUE = "EnumeratedValue"
    BOUNDED_VALUE = "BoundedValue"
    LIST_VALUE = "ListValue"
    TABLE_VALUE = "TableValue"
    REFERENCE_VALUE = "ReferenceValue"


@dataclass
class Property:
    """A single property definition."""

    name: str
    raw_data_type: str  # Original string from file
    property_value_type: PropertyValueType  # Parsed value type
    property_types: List[str]  # Parsed types after stripping prefixes
    line_number: int
    revit_parameter: Optional[str] = None
    is_builtin_parameter: bool = False  # True if "BuiltInParameter.<Name>" format
    builtin_parameter_name: Optional[str] = None  # Extracted BuiltInParameter name


@dataclass
class PropertySet:
    """A property set definition."""

    name: str
    level: str  # 'I' or 'T'
    entities: List[str]  # Can be separated by comma, semicolon, or space
    properties: List[Property]
    line_number: int


def extract_raw_property_type_tokens(raw_ifc_property_types: str) -> List[str]:
    """
    Return data-type tokens exactly as written in the file (before Ifc-prefix stripping).

    Matches the type segment of PropertyMap.cs ParseIfcPropertyTypes.
    """
    if not raw_ifc_property_types or not raw_ifc_property_types.strip():
        return []

    split = raw_ifc_property_types.split(".")
    data_type_part_to_parse = split[0] if len(split) == 1 else split[1]

    tokens: List[str] = []
    for raw_property_type in data_type_part_to_parse.split("/"):
        raw_property_type = raw_property_type.strip()
        if raw_property_type:
            tokens.append(raw_property_type)
    return tokens


def strip_ifc_type_prefix(raw_property_type: str) -> str:
    """Strip optional Ifc prefix from a single type token (Revit exporter behavior)."""
    prefix = "Ifc"
    if raw_property_type.upper().startswith(prefix.upper()):
        return raw_property_type[len(prefix) :]
    return raw_property_type


def parse_ifc_property_types(raw_ifc_property_types: str) -> Tuple[PropertyValueType, List[str]]:
    """
    Parse IFC property types matching PropertyMap.cs ParseIfcPropertyTypes (lines 107-142).
    
    Args:
        raw_ifc_property_types: Raw data type string from file
    
    Returns:
        Tuple of (PropertyValueType, list of property type strings after Ifc-prefix stripping)
    """
    if not raw_ifc_property_types or not raw_ifc_property_types.strip():
        return PropertyValueType.SINGLE_VALUE, []

    # Format: <PropertyValueType>.<ValueType>/<ValueType>/...
    property_types: List[str] = []
    property_value_type = PropertyValueType.SINGLE_VALUE

    split = raw_ifc_property_types.split(".")
    if len(split) >= 2:
        prefix = "Property"
        with_prefix = split[0].upper().startswith(prefix.upper())
        raw_value_type = split[0][len(prefix) :] if with_prefix else split[0]

        try:
            property_value_type = PropertyValueType(raw_value_type)
        except ValueError:
            property_value_type = PropertyValueType.SINGLE_VALUE

    for raw_property_type in extract_raw_property_type_tokens(raw_ifc_property_types):
        property_types.append(strip_ifc_type_prefix(raw_property_type))

    return property_value_type, property_types


def parse_revit_parameter(raw_parameter: str) -> Tuple[Optional[str], bool, Optional[str]]:
    """
    Parse Revit parameter matching PropertyMap.cs UserDefinedPropertyRevitParameter.Create (lines 53-75).
    
    Args:
        raw_parameter: Raw parameter string from file
    
    Returns:
        Tuple of (parameter_name, is_builtin, builtin_name)
    """
    if not raw_parameter or not raw_parameter.strip():
        return None, False, None

    prefix = "BuiltInParameter."
    if raw_parameter.upper().startswith(prefix.upper()):
        builtin_parameter_name = raw_parameter[len(prefix) :]
        return None, True, builtin_parameter_name
    else:
        return raw_parameter, False, None


def parse_pset_file(file_path: str) -> List[PropertySet]:
    """
    Parse PSET file matching Revit PropertyMap.cs LoadUserDefinedPset() exactly (lines 327-393).
    
    EXACT PARSING RULES:
    1. Line Processing: Trim leading spaces/tabs, skip empty lines and comments
    2. PropertySet Line: Case-insensitive "PropertySet:" prefix, at least 4 tab-separated parts
    3. Property Line: At least 2 tab-separated parts, only processed inside PropertySet block
    4. Entities separated by comma, semicolon, or space
    5. Properties outside PropertySet blocks are silently skipped
    
    Args:
        file_path: Path to PSET file
    
    Returns:
        List of PropertySet objects
    """
    property_sets: List[PropertySet] = []
    current_property_set: Optional[PropertySet] = None

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, start=1):
                # Trim leading spaces/tabs (line 353)
                line = line.lstrip(" \t")

                # Skip empty lines and comments (lines 355-356)
                if not line or line[0] == "#":
                    continue

                # Split by tabs with RemoveEmptyEntries behavior, strip whitespace
                split = [s.strip() for s in line.split("\t") if s.strip()]

                # PropertySet line (lines 358-368)
                if (
                    len(split) >= 4
                    and split[0].upper() == "PROPERTYSET:"
                ):
                    # Parse entities: split by comma, semicolon, or space
                    entity_str = split[3].strip()
                    entities = [
                        e.strip()
                        for e in entity_str.replace(",", " ").replace(";", " ").split()
                        if e.strip()
                    ]
                    current_property_set = PropertySet(
                        name=split[1],
                        level=split[2],
                        entities=entities,
                        properties=[],
                        line_number=line_num,
                    )
                    property_sets.append(current_property_set)

                # Property line (lines 370-381)
                elif len(split) >= 2 and current_property_set is not None:
                    property_value_type, property_types = parse_ifc_property_types(split[1])

                    revit_param = None
                    is_builtin = False
                    builtin_name = None
                    if len(split) >= 3:
                        revit_param, is_builtin, builtin_name = parse_revit_parameter(split[2])

                    property_obj = Property(
                        name=split[0],
                        raw_data_type=split[1],
                        property_value_type=property_value_type,
                        property_types=property_types,
                        revit_parameter=revit_param,
                        is_builtin_parameter=is_builtin,
                        builtin_parameter_name=builtin_name,
                        line_number=line_num,
                    )
                    current_property_set.properties.append(property_obj)

    except Exception as e:
        raise ValueError(f"Error parsing PSET file: {str(e)}") from e

    return property_sets

