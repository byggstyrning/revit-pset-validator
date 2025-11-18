# MCP Server Configuration Guide

This guide shows how to add the PSET Validator as an MCP server to Claude Desktop.

## Claude Desktop Configuration

Edit your Claude Desktop configuration file (location depends on OS):

- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

Add the following to the `mcpServers` section:

```json
{
  "mcpServers": {
    "pset-validator": {
      "command": "python",
      "args": ["-m", "pset_validator.server_main"],
      "env": {}
    }
  }
}
```

### Alternative: Using Full Python Path

If Python is not in your PATH, use the full path:

```json
{
  "mcpServers": {
    "pset-validator": {
      "command": "C:\\Python313\\python.exe",
      "args": ["-m", "pset_validator.server_main"],
      "env": {}
    }
  }
}
```

### Alternative: Using Installed Script

If you've installed the package and the script is in your PATH:

```json
{
  "mcpServers": {
    "pset-validator": {
      "command": "pset-validator-server",
      "args": [],
      "env": {}
    }
  }
}
```

## Complete Example Configuration

```json
{
  "mcpServers": {
    "pset-validator": {
      "command": "python",
      "args": ["-m", "pset_validator.server_main"],
      "env": {}
    },
    "other-server": {
      "command": "python",
      "args": ["-m", "other_module"],
      "env": {}
    }
  }
}
```

## Available Tools

Once configured, Claude Desktop will have access to these tools:

### `validate_pset_file`

Validates a PSET file from disk.

**Parameters:**
- `file_path` (string): Path to the PSET file to validate

**Returns:**
- Validation result with `is_valid`, `errors_count`, `warnings_count`, `issues`, etc.

**Example:**
```json
{
  "file_path": "C:\\path\\to\\PSET-SPECIFIC.txt"
}
```

### `validate_pset_content`

Validates PSET content from a string.

**Parameters:**
- `content` (string): PSET file content as a string

**Returns:**
- Validation result with `is_valid`, `errors_count`, `warnings_count`, `issues`, etc.

**Example:**
```json
{
  "content": "PropertySet:\tTest\tI\tIfcSpace\n\tProp\tLABEL"
}
```

## Testing the Configuration

After adding the configuration:

1. Restart Claude Desktop
2. Check the MCP server status in Claude Desktop settings
3. Try asking Claude to validate a PSET file using the tools

## Troubleshooting

### Server Not Starting

- Check that Python is installed and accessible
- Verify the package is installed: `pip install -e .`
- Check Claude Desktop logs for error messages

### Tools Not Available

- Ensure the server is listed as "connected" in Claude Desktop
- Restart Claude Desktop after configuration changes
- Check that the module path is correct

### Path Issues

- Use absolute paths for the Python executable if needed
- Ensure the package is installed in the Python environment being used
- Check that `pset_validator` module can be imported: `python -c "import pset_validator"`

