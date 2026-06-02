"""Core validation logic for PSET files."""

from typing import List
from pset_validator.models import ValidationResult, ValidationIssue, IssueSeverity
from pset_validator.parser import (
    PropertySet,
    Property,
    parse_pset_file,
    extract_raw_property_type_tokens,
    strip_ifc_type_prefix,
)

# Valid Revit PropertyType names (parsed form after Ifc-prefix stripping; PropertyMap.cs / PropertySetEntry.cs)
VALID_DATA_TYPES = {
    "LABEL",
    "TEXT",
    "BOOLEAN",
    "INTEGER",
    "REAL",
    "AREA",
    "VOLUME",
    "POSITIVELENGTH",
    "LENGTH",
    "IDENTIFIER",
    "THERMALTRANSMITTANCE",
    "COUNT",
    "CURRENCY",
    "ELECTRICALCURRENT",
    "FORCE",
    "FREQUENCY",
    "ILLUMINANCE",
    "LOGICAL",
    "LUMINOUSFLUX",
    "NORMALISEDRATIO",
    "PLANEANGLE",
    "POSITIVEPLANEANGLE",
    "POSITIVERATIO",
    "POWER",
    "PRESSURE",
    "RATIO",
    "THERMODYNAMICTEMPERATURE",
    "VOLUMETRICFLOWRATE",
    "COLORTEMPERATURE",
    "ELECTRICALEFFICACY",
    "ELECTRICALVOLTAGE",
    "CLASSIFICATIONREFERENCE",
}

_VALID_DATA_TYPES_UPPER = {data_type.upper() for data_type in VALID_DATA_TYPES}


class PSETValidator:
    """Validator for Revit PSET files."""

    def validate_entity_names(self, entities: List[str], line_num: int) -> List[ValidationIssue]:
        """
        Check entity name case (IfcSpace not IFCSPACE) - CRITICAL.
        Matches Revit's case-sensitive behavior from REVIT_EXPORT_PSET_LESSONS.md.
        """
        issues = []
        for entity in entities:
            if entity.startswith("IFC"):
                proper = self._convert_to_proper_case(entity)
                msg = f"Entity name '{entity}' uses wrong case (all uppercase)"
                sug = f"Use '{proper}' instead of '{entity}'"
            elif entity.startswith("Ifc") and entity[3:].isupper():
                proper = self._convert_to_proper_case("IFC" + entity[3:])
                msg = f"Entity name '{entity}' uses wrong case (mixed case after 'Ifc')"
                sug = f"Use '{proper}' instead of '{entity}'"
            elif not entity.startswith("Ifc"):
                msg = f"Entity name '{entity}' doesn't follow IFC naming convention"
                sug = f"Use 'Ifc{entity}' format"
            else:
                continue  # Valid entity
            
            issues.append(ValidationIssue(
                severity=IssueSeverity.ERROR,
                line_number=line_num,
                message=msg,
                entity=entity,
                suggestion=sug,
            ))
        return issues

    def _convert_to_proper_case(self, entity: str) -> str:
        """Convert IFCSPACE to IfcSpace."""
        if entity.startswith("IFC"):
            rest = entity[3:]
            if rest:
                return f"Ifc{rest[0]}{rest[1:].lower()}"
        return entity

    def validate_entity_format(self, entity: str, line_num: int) -> ValidationIssue:
        """Check proper IFC naming format (Ifc + EntityName)."""
        if not entity.startswith("Ifc"):
            return ValidationIssue(
                severity=IssueSeverity.ERROR,
                line_number=line_num,
                message=f"Entity '{entity}' doesn't start with 'Ifc'",
                entity=entity,
                suggestion=f"Use 'Ifc{entity}' format",
            )
        return None

    def validate_data_types(self, property: Property) -> List[ValidationIssue]:
        """
        Validate Revit exporter data types using parsed tokens only.

        The Ifc prefix (e.g. IfcLabel) is accepted by Revit but should not appear in PSET files;
        authors must use the parsed Revit PropertyType name (e.g. Label).
        """
        issues: List[ValidationIssue] = []
        issues.extend(self._validate_no_ifc_prefixed_data_types(property))

        for prop_type in property.property_types:
            if prop_type.upper() not in _VALID_DATA_TYPES_UPPER:
                issues.append(
                    ValidationIssue(
                        severity=IssueSeverity.ERROR,
                        line_number=property.line_number,
                        message=(
                            f"Invalid data type '{prop_type}' for property '{property.name}' "
                            f"(not a supported Revit PropertyType)"
                        ),
                        property_name=property.name,
                        suggestion=f"Use one of: {', '.join(sorted(VALID_DATA_TYPES))}",
                    )
                )
        return issues

    def _validate_no_ifc_prefixed_data_types(self, property: Property) -> List[ValidationIssue]:
        """Reject Ifc-prefixed type tokens; only parsed Revit PropertyType names are allowed."""
        issues: List[ValidationIssue] = []
        prefix = "IFC"

        for raw_token in extract_raw_property_type_tokens(property.raw_data_type):
            if not raw_token.upper().startswith(prefix) or len(raw_token) <= len(prefix):
                continue

            parsed = strip_ifc_type_prefix(raw_token)
            issues.append(
                ValidationIssue(
                    severity=IssueSeverity.ERROR,
                    line_number=property.line_number,
                    message=(
                        f"Data type '{raw_token}' uses unnecessary 'Ifc' prefix "
                        f"for property '{property.name}'"
                    ),
                    property_name=property.name,
                    suggestion=f"Use Revit exporter type '{parsed}' instead of '{raw_token}'",
                )
            )
        return issues

    def validate_property_set_structure(self, pset: PropertySet) -> List[ValidationIssue]:
        """Check property set format (tabs, required fields)."""
        issues = []
        if not pset.name:
            issues.append(
                ValidationIssue(
                    severity=IssueSeverity.ERROR,
                    line_number=pset.line_number,
                    message="PropertySet missing name",
                    property_set=pset.name,
                )
            )
        if pset.level not in ["I", "T"]:
            issues.append(
                ValidationIssue(
                    severity=IssueSeverity.ERROR,
                    line_number=pset.line_number,
                    message=f"PropertySet level must be 'I' or 'T', got '{pset.level}'",
                    property_set=pset.name,
                )
            )
        if not pset.entities:
            issues.append(
                ValidationIssue(
                    severity=IssueSeverity.ERROR,
                    line_number=pset.line_number,
                    message="PropertySet missing entity list",
                    property_set=pset.name,
                )
            )
        return issues

    def validate_propertyset_line_format(self, line: str, line_num: int) -> List[ValidationIssue]:
        """
        Validate PropertySet line matches Revit's requirements:
        - Case-insensitive "PropertySet:" prefix
        - At least 4 tab-separated parts
        """
        issues = []
        split = [s for s in line.split("\t") if s]
        if len(split) < 4:
            issues.append(
                ValidationIssue(
                    severity=IssueSeverity.ERROR,
                    line_number=line_num,
                    message=f"PropertySet line must have at least 4 tab-separated parts, got {len(split)}",
                    suggestion="Format: PropertySet:\\t<name>\\t<I/T>\\t<entities>",
                )
            )
        return issues

    def validate_property_line_format(
        self, line: str, line_num: int, inside_propertyset: bool
    ) -> List[ValidationIssue]:
        """
        Validate property line format:
        - At least 2 tab-separated parts
        - Warn if property defined outside PropertySet block
        """
        issues = []
        split = [s for s in line.split("\t") if s]
        if len(split) < 2:
            issues.append(
                ValidationIssue(
                    severity=IssueSeverity.ERROR,
                    line_number=line_num,
                    message="Property line must have at least 2 tab-separated parts",
                    suggestion="Format: <property_name>\\t<data_type>\\t[revit_parameter]",
                )
            )
        if not inside_propertyset and len(split) >= 2:
            issues.append(
                ValidationIssue(
                    severity=IssueSeverity.WARNING,
                    line_number=line_num,
                    message="Property defined outside PropertySet block (will be skipped by Revit)",
                    suggestion="Define property inside a PropertySet block",
                )
            )
        return issues

    def validate_duplicates(self, psets: List[PropertySet]) -> List[ValidationIssue]:
        """Check for duplicate properties and property sets."""
        issues = []
        # Check duplicate properties within property sets
        for pset in psets:
            seen_properties = {}
            for prop in pset.properties:
                if prop.name in seen_properties:
                    issues.append(
                        ValidationIssue(
                            severity=IssueSeverity.WARNING,
                            line_number=prop.line_number,
                            message=f"Duplicate property '{prop.name}' in PropertySet '{pset.name}'",
                            property_name=prop.name,
                            property_set=pset.name,
                            suggestion=f"Remove duplicate property (first defined at line {seen_properties[prop.name]})",
                        )
                    )
                else:
                    seen_properties[prop.name] = prop.line_number

        # Check duplicate property sets for same entities
        seen_psets = {}
        for pset in psets:
            key = (pset.name, tuple(sorted(pset.entities)))
            if key in seen_psets:
                issues.append(
                    ValidationIssue(
                        severity=IssueSeverity.WARNING,
                        line_number=pset.line_number,
                        message=f"Duplicate PropertySet '{pset.name}' for same entities",
                        property_set=pset.name,
                        suggestion=f"Merge with PropertySet defined at line {seen_psets[key]}",
                    )
                )
            else:
                seen_psets[key] = pset.line_number

        return issues

    def validate_empty_property_sets(self, psets: List[PropertySet]) -> List[ValidationIssue]:
        """Warn about property sets with no properties."""
        issues = []
        for pset in psets:
            if not pset.properties:
                issues.append(
                    ValidationIssue(
                        severity=IssueSeverity.WARNING,
                        line_number=pset.line_number,
                        message=f"PropertySet '{pset.name}' has no properties defined",
                        property_set=pset.name,
                        suggestion="Add properties to this PropertySet or remove it",
                    )
                )
        return issues

    def validate_revit_parameter_mapping(self, pset: PropertySet) -> List[ValidationIssue]:
        """Warn if Revit parameter names are missing."""
        issues = []
        for prop in pset.properties:
            if not prop.revit_parameter and not prop.is_builtin_parameter:
                issues.append(
                    ValidationIssue(
                        severity=IssueSeverity.WARNING,
                        line_number=prop.line_number,
                        message=f"Property '{prop.name}' missing Revit parameter mapping",
                        property_name=prop.name,
                        property_set=pset.name,
                        suggestion="Add Revit parameter name in third column (optional but recommended)",
                    )
                )
        return issues

    def validate_file(self, file_path: str) -> ValidationResult:
        """Run all validations on PSET file."""
        issues: List[ValidationIssue] = []

        try:
            property_sets = parse_pset_file(file_path)
        except Exception as e:
            return ValidationResult(
                file_path=file_path,
                is_valid=False,
                errors_count=1,
                warnings_count=0,
                issues=[
                    ValidationIssue(
                        severity=IssueSeverity.ERROR,
                        message=f"Failed to parse file: {str(e)}",
                    )
                ],
                property_sets_count=0,
                total_properties_count=0,
            )

        # Validate each property set
        for pset in property_sets:
            # Entity name validation (CRITICAL)
            issues.extend(self.validate_entity_names(pset.entities, pset.line_number))

            # Property set structure validation
            issues.extend(self.validate_property_set_structure(pset))

            # Data type validation
            for prop in pset.properties:
                issues.extend(self.validate_data_types(prop))

            # Revit parameter mapping validation
            issues.extend(self.validate_revit_parameter_mapping(pset))

        # Cross-property-set validations
        issues.extend(self.validate_duplicates(property_sets))
        issues.extend(self.validate_empty_property_sets(property_sets))

        # Count errors and warnings
        errors_count = sum(1 for issue in issues if issue.severity == IssueSeverity.ERROR)
        warnings_count = sum(1 for issue in issues if issue.severity == IssueSeverity.WARNING)

        total_properties = sum(len(pset.properties) for pset in property_sets)

        return ValidationResult(
            file_path=file_path,
            is_valid=errors_count == 0,
            errors_count=errors_count,
            warnings_count=warnings_count,
            issues=issues,
            property_sets_count=len(property_sets),
            total_properties_count=total_properties,
        )



