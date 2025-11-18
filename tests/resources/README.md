# Test Resources

This folder contains test resources for the PSET validator.

## Files

- **DefaultUserDefinedParameterSets.txt** - Official default PSET template from Autodesk Revit IFC repository
  - Source: https://github.com/Autodesk/revit-ifc/blob/master/Install/Program%20Files%20to%20Install/DefaultUserDefinedParameterSets.txt
  - This is a template file with examples (mostly commented out)
  
- **test_sample.pset.txt** - Test PSET file with actual PropertySet definitions for unit/integration tests
  - Based on the Autodesk template examples
  - Contains valid PropertySet definitions for testing

## Usage

Tests should reference files in this directory using `Path(__file__).parent.parent / "resources"` to ensure portability.



