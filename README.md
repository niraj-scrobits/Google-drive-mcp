# Google Drive MCP Server (Python + FastMCP)

Python implementation of a Google Drive MCP server with semantic search capabilities using FastMCP, Pinecone, and Google Gemini.

> **Note**: This is a complete Python rewrite of the original TypeScript implementation. All features have been preserved with improved type safety and error handling.

## Features

- 🔍 **Semantic Search**: Natural language search across your entire Drive using vector embeddings
- 📁 **Folder & File Operations**: List, read, and download files/folders
- 📄 **Multi-Format Support**: PDFs, Google Docs, Sheets, Slides, and text files
- ⚡ **FastMCP Integration**: Modern Python MCP framework with decorators
- 🎯 **2-Tier Search**: Efficient folder → file search strategy
- 🔐 **OAuth 2.0**: Secure Google Drive authentication with token refresh

## Prerequisites

- Python 3.10 or higher
- Google Cloud Platform project with Drive API enabled
- Pinecone account (for semantic search)
- Google Gemini API key (for embeddings)

## Installation

### 1. Clone and Setup Virtual Environment

```bash
cd googleDriveMCP
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
# OR using the package
pip install -e .
```

### 3. Configure Environment Variables

Create a `.env` file in the root directory (or copy from `.env.example`):

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# Google OAuth
CLIENT_ID=your-google-client-id
CLIENT_SECRET=your-google-client-secret
REDIRECT_URI=http://localhost:3000

# Pinecone (optional, for semantic search)
PINECONE_API_KEY=your-pinecone-api-key
PINECONE_FOLDERS_HOST=https://your-folders-index.pinecone.io
PINECONE_FILES_HOST=https://your-files-index.pinecone.io
PINECONE_INDEX_FOLDERS=drive-folders
PINECONE_INDEX_FILES=drive-files

# Google Gemini (optional, for semantic search)
GEMINI_API_KEY=your-gemini-api-key
EMBEDDING_MODEL=text-embedding-004
```

### 4. Generate OAuth Token

```bash
python -m src.scripts.generate_token
```

This will:
- Open your browser for Google authentication
- Save credentials to `token.json`

## Usage

### Basic Setup (Without Semantic Search)

The server works with basic folder/file operations even without Pinecone/Gemini configured.

### Semantic Search Setup (Recommended)

#### 1. Create Pinecone Indexes

Create two indexes in your [Pinecone dashboard](https://www.pinecone.io/):

- **Index 1**: `drive-folders`
  - Dimensions: 768 (for `text-embedding-004`) or 3072 (for `gemini-embedding-001`)
  - Metric: cosine

- **Index 2**: `drive-files`
  - Dimensions: 768 (for `text-embedding-004`) or 3072 (for `gemini-embedding-001`)
  - Metric: cosine

#### 2. Index Your Drive

```bash
# Full sync (folders + files) - recommended for first time
python -m src.scripts.index_drive full

# Index folders only
python -m src.scripts.index_drive folders

# Index specific folder
python -m src.scripts.index_drive folder <folder_id>
```

### Running the MCP Server

```bash
python -m src.server
```

The server runs on stdio and communicates via JSON-RPC with MCP clients like Claude Desktop.

### Claude Desktop Integration

Add to your `claude_desktop_config.json`:

**macOS/Linux**: `~/Library/Application Support/Claude/claude_desktop_config.json`

**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "googleDrive": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/absolute/path/to/googleDriveMCP",
      "env": {
        "PYTHONPATH": "/absolute/path/to/googleDriveMCP",
        "CLIENT_ID": "your-client-id",
        "CLIENT_SECRET": "your-client-secret",
        "REDIRECT_URI": "http://localhost:3000",
        "PINECONE_API_KEY": "your-pinecone-api-key",
        "PINECONE_FOLDERS_HOST": "https://...",
        "PINECONE_FILES_HOST": "https://...",
        "GEMINI_API_KEY": "your-gemini-api-key",
        "EMBEDDING_MODEL": "text-embedding-004"
      }
    }
  }
}
```

Then restart Claude Desktop.

## Available Tools

The MCP server exposes 7 tools to Claude:

### Semantic Search Tools

1. **`semantic_drive_query`** ⭐ (Primary tool)
   - Complete workflow: search folders → search files → read content
   - Use: "Find a file which contains DSA questions"

2. **`semantic_search_folders`**
   - Find folders by natural language
   - Use: "Find my college notes folder"

3. **`semantic_search_files`**
   - Search files within specific folders
   - Use: Search for "machine learning" in folder X

### Basic Drive Tools

4. **`list_all_folders_tool`**
   - Returns all Drive folders with IDs and names

5. **`list_files_in_folder`**
   - Lists files in a specific folder

6. **`read_file_content`**
   - Reads file content (PDF, Docs, Text, etc.)

7. **`get_file_download_link`**
   - Returns download/view links for a file

## Development

### Project Structure

```
google_drive_mcp/
├── src/
│   ├── server.py           # FastMCP server entry point
│   ├── config/             # Settings and configuration
│   ├── auth/               # Google OAuth client
│   ├── models/             # Pydantic data models
│   ├── lib/                # Pinecone & embeddings clients
│   ├── functions/          # Core Drive operations
│   ├── services/           # Semantic indexing service
│   ├── tools/              # MCP tool definitions
│   └── scripts/            # CLI utilities
├── tests/                  # Unit and integration tests
├── pyproject.toml          # Project configuration
├── requirements.txt        # Dependencies
└── .env                    # Environment variables
```

### Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=src tests/
```

### Code Quality

```bash
# Format code
black src/

# Lint
ruff check src/

# Type check
mypy src/
```

## Migration from TypeScript

This Python implementation is a complete rewrite of the original TypeScript version with the following improvements:

- ✅ **Type Safety**: Full Pydantic models with validation
- ✅ **Better Error Handling**: Structured exceptions and detailed messages
- ✅  **Async/Await**: Proper asyncio integration
- ✅ **Configuration Management**: Pydantic Settings with validation
- ✅ **Modern Python**: FastMCP decorators, type hints throughout

All 7 tools maintain identical functionality and parameter signatures.

## Troubleshooting

### OAuth Errors

If you see `403: access_denied`:
1. Go to [Google Cloud Console OAuth consent screen](https://console.cloud.google.com/apis/credentials/consent)
2. Add your email as a test user
3. Re-run `python -m src.scripts.generate_token`

### Pinecone Connection Issues

Ensure `PINECONE_FOLDERS_HOST` and `PINECONE_FILES_HOST` are set correctly:
```bash
# Get host from Pinecone dashboard for each index
# Format: https://your-index-name-xxxxx.svc.region.pinecone.io
```

### Import Errors

Ensure `PYTHONPATH` is set when running:
```bash
export PYTHONPATH=/path/to/googleDriveMCP
python -m src.server
```

## License

MIT

## Contributing

Pull requests are welcome! For major changes, please open an issue first.

## Credits

Original TypeScript implementation converted to Python with FastMCP framework.
