"""Main FastMCP server for Google Drive integration.

Initializes Pinecone and Gemini embeddings (if configured),
registers all MCP tools, and runs the server with stdio transport.

Port of: src/index.ts
"""

import sys
import asyncio
from fastmcp import FastMCP

from .config.settings import get_settings
from .lib.pinecone_client import init_pinecone
from .lib.embeddings import init_embeddings
from .tools.semantic_tools import register_semantic_tools
from .tools.drive_tools import register_basic_tools


# Create FastMCP server
mcp = FastMCP("Google Drive")


async def initialize_services():
    """Initialize Pinecone and embeddings if configured."""
    settings = get_settings()

    # Initialize Pinecone if configured
    api_key = settings.pinecone_api_key
    index_folders = settings.pinecone_index_folders
    index_files = settings.pinecone_index_files
    folders_host = settings.pinecone_folders_host
    files_host = settings.pinecone_files_host

    if api_key and folders_host and files_host:
        try:
            init_pinecone(api_key, index_folders, index_files, folders_host, files_host)
            print("Pinecone initialized successfully", file=sys.stderr)
        except Exception as e:
            print(f"Warning: Failed to initialize Pinecone: {e}", file=sys.stderr)
            print("Semantic search tools will not be available", file=sys.stderr)
    else:
        print(
            "Warning: PINECONE_API_KEY or hosts not set. Semantic search tools will not be available.",
            file=sys.stderr,
        )

    # Initialize embeddings if configured
    gemini_api_key = settings.gemini_api_key
    embedding_model = settings.embedding_model

    if gemini_api_key:
        try:
            init_embeddings(gemini_api_key, embedding_model)
            print("Gemini embeddings initialized successfully", file=sys.stderr)
        except Exception as e:
            print(f"Warning: Failed to initialize embeddings: {e}", file=sys.stderr)
            print("Semantic search tools will not be available", file=sys.stderr)
    else:
        print(
            "Warning: GEMINI_API_KEY not set. Semantic search tools will not be available.",
            file=sys.stderr,
        )


# Register all tools
register_semantic_tools(mcp)
register_basic_tools(mcp)


def main():
    """Main entry point for the server."""
    # Run initialization before server starts
    asyncio.run(initialize_services())

    # Run the MCP server
    print("Google Drive MCP Server running on stdio", file=sys.stderr)
    mcp.run()


if __name__ == "__main__":
    main()
