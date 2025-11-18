"""Main entry point for PSET Validator CLI."""

import click
import sys
from pset_validator.validator import PSETValidator


def print_validation_results(result):
    """Print human-readable validation results."""
    print(f"\nValidating: {result.file_path}")
    print(f"Property Sets: {result.property_sets_count}")
    print(f"Properties: {result.total_properties_count}")
    print(f"\n{'='*60}")

    if result.is_valid and result.warnings_count == 0:
        print("[OK] File is valid!")
        return

    if result.errors_count > 0:
        print(f"\n[ERROR] Errors: {result.errors_count}")
        for issue in result.issues:
            if issue.severity.value == "error":
                line_info = f"Line {issue.line_number}: " if issue.line_number else ""
                print(f"  ERROR: {line_info}{issue.message}")
                if issue.suggestion:
                    print(f"    -> {issue.suggestion}")

    if result.warnings_count > 0:
        print(f"\n[WARNING] Warnings: {result.warnings_count}")
        for issue in result.issues:
            if issue.severity.value == "warning":
                line_info = f"Line {issue.line_number}: " if issue.line_number else ""
                print(f"  WARNING: {line_info}{issue.message}")
                if issue.suggestion:
                    print(f"    -> {issue.suggestion}")

    print(f"\n{'='*60}")


@click.command()
@click.argument("pset_file", type=click.Path(exists=True))
@click.option(
    "--format",
    default="text",
    type=click.Choice(["text", "json"]),
    help="Output format (text/json)",
)
@click.option("--exit-code", is_flag=True, help="Exit with non-zero code on errors")
@click.option(
    "--warnings-as-errors",
    is_flag=True,
    help="Treat warnings as errors",
)
def main(pset_file: str, format: str, exit_code: bool, warnings_as_errors: bool):
    """Validate Revit PSET file."""
    validator = PSETValidator()
    result = validator.validate_file(pset_file)

    if format == "json":
        print(result.model_dump_json(indent=2))
    else:
        print_validation_results(result)

    if exit_code:
        exit_code_value = (
            1
            if (
                result.errors_count > 0
                or (warnings_as_errors and result.warnings_count > 0)
            )
            else 0
        )
        sys.exit(exit_code_value)


if __name__ == "__main__":
    main()

