"""FastMCP server for PSET validation."""

from fastmcp import FastMCP, Context
from pset_validator.validator import PSETValidator
import tempfile
import os

mcp = FastMCP("PSET Validator")


@mcp.tool()
async def validate_pset_file(file_path: str, ctx: Context) -> dict:
    """
    Validate a PSET file and return results.
    
    Args:
        file_path: Path to PSET file
    
    Returns:
        Validation result with issues and status
    """
    validator = PSETValidator()
    result = validator.validate_file(file_path)
    return result.model_dump()


@mcp.tool()
async def validate_pset_content(content: str, ctx: Context) -> dict:
    """
    Validate PSET content from string.
    
    Args:
        content: PSET file content as string
    
    Returns:
        Validation result
    """
    # Write content to temp file, validate, return result
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(content)
        temp_path = f.name
    
    try:
        validator = PSETValidator()
        result = validator.validate_file(temp_path)
        return result.model_dump()
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


if __name__ == "__main__":
    """Run the MCP server directly."""
    mcp.run()

