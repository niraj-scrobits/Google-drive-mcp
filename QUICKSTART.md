# Python FastMCP Implementation - Quick Start

This directory contains the **Python implementation** of the Google Drive MCP server using FastMCP.

## Location

- **Python Project**: `/Users/nirajvaijinathmore/Desktop/work/google-drive-mcp-python/`
- **TypeScript Project**: `/Users/nirajvaijinathmore/Desktop/work/googleDriveMCP/` (original)

## Quick Start

```bash
cd /Users/nirajvaijinathmore/Desktop/work/google-drive-mcp-python

# Run setup script
./setup.sh

# Or manually:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Generate OAuth token
python -m src.scripts.generate_token

# (Optional) Index Drive for semantic search
python -m src.scripts.index_drive full

# Run server
python -m src.server
```

## Complete Documentation

See `README.md` in the Python project directory for full documentation.

## Claude Desktop Configuration

```json
{
  "mcpServers": {
    "googleDrive": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/Users/nirajvaijinathmore/Desktop/work/google-drive-mcp-python",
      "env": {
        "PYTHONPATH": "/Users/nirajvaijinathmore/Desktop/work/google-drive-mcp-python",
        "CLIENT_ID": "your-client-id",
        "CLIENT_SECRET": "your-client-secret",
        "REDIRECT_URI": "http://localhost:3000",
        "PINECONE_API_KEY": "your-pinecone-api-key",
        "PINECONE_FOLDERS_HOST": "https://...",
        "PINECONE_FILES_HOST": "https://...",
        "GEMINI_API_KEY": "your-gemini-api-key"
      }
    }
  }
}
```

## Migration Complete

All TypeScript functionality has been preserved in the Python implementation:
- ✅ 7 MCP tools (identical signatures)
- ✅ OAuth authentication with token refresh
- ✅ Semantic search (Pinecone + Gemini)
- ✅ PDF, Docs, Sheets, Text file support
- ✅ All features working
