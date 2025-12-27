# MCP Configuration Setup for Claude Desktop

## Quick Setup

1. **Copy the configuration to Claude's config directory:**

   On macOS, the Claude Desktop configuration file is located at:
   ```
   ~/Library/Application Support/Claude/claude_desktop_config.json
   ```

2. **If the file doesn't exist, create it. If it exists, merge the configuration:**

   The configuration should look like this:

```json
{
  "mcpServers": {
    "mes-database": {
      "command": "/Users/nsingh/Documents/code/mes-database-mcp/.venv/bin/python",
      "args": [
        "/Users/nsingh/Documents/code/mes-database-mcp/server.py"
      ],
      "cwd": "/Users/nsingh/Documents/code/mes-database-mcp"
    }
  }
}
```

3. **If you already have other MCP servers configured, add `mes-database` to the existing `mcpServers` object:**

```json
{
  "mcpServers": {
    "existing-server": { ... },
    "mes-database": {
      "command": "/Users/nsingh/Documents/code/mes-database-mcp/.venv/bin/python",
      "args": [
        "/Users/nsingh/Documents/code/mes-database-mcp/server.py"
      ],
      "cwd": "/Users/nsingh/Documents/code/mes-database-mcp"
    }
  }
}
```

4. **Restart Claude Desktop** for the changes to take effect.

## Verify Setup

After restarting Claude Desktop, you should be able to:
- See the MES database tools available in Claude
- Ask Claude to query the database (e.g., "Show me workorders for ASML")
- Claude will automatically call `get_schema()` to understand the database structure

## Troubleshooting

### If the server doesn't start:

1. **Verify Python path:**
   ```bash
   ls -la /Users/nsingh/Documents/code/mes-database-mcp/.venv/bin/python
   ```
   If the path is different, update the `command` in the config.

2. **Verify dependencies are installed:**
   ```bash
   cd /Users/nsingh/Documents/code/mes-database-mcp
   source .venv/bin/activate
   pip list | grep mcp
   ```
   If mcp is not installed:
   ```bash
   pip install -r requirements.txt
   ```

3. **Test the server manually:**
   ```bash
   cd /Users/nsingh/Documents/code/mes-database-mcp
   source .venv/bin/activate
   python server.py
   ```
   (It will wait for input via stdio - this is normal. Press Ctrl+C to exit.)

4. **Check Claude Desktop logs:**
   - Look for error messages in Claude Desktop's console/logs
   - Common issues: Python path incorrect, dependencies missing, database file not found

### Alternative: Use system Python

If you prefer to use system Python instead of the virtual environment:

```json
{
  "mcpServers": {
    "mes-database": {
      "command": "python3",
      "args": [
        "/Users/nsingh/Documents/code/mes-database-mcp/server.py"
      ],
      "cwd": "/Users/nsingh/Documents/code/mes-database-mcp"
    }
  }
}
```

Make sure system Python has the required packages installed:
```bash
pip3 install mcp pydantic python-dateutil
```

