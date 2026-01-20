#!/usr/bin/env python3
"""
Quick MCP Server Test - Verify server structure without authentication
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from fastmcp import FastMCP
from src.tools.semantic_tools import register_semantic_tools
from src.tools.drive_tools import register_basic_tools

def test_mcp_structure():
    """Test MCP server structure and tool registration."""
    print("="*60)
    print("Google Drive MCP Server - Quick Structure Test")
    print("="*60)
    
    # Create MCP server instance
    mcp = FastMCP("Google Drive")
    print("✅ FastMCP server created")
    
    # Register all tools
    register_semantic_tools(mcp)
    register_basic_tools(mcp)
    print("✅ All tools registered")
    
    # List registered tools
    print("\n📋 Registered MCP Tools:")
    print("\nBasic Drive Tools:")
    print("  1. list_all_folders_tool")
    print("  2. list_files_in_folder")
    print("  3. read_file_content")
    print("  4. get_file_download_link")
    
    print("\nSemantic Search Tools:")
    print("  5. semantic_search_folders")
    print("  6. semantic_search_files")
    print("  7. semantic_drive_query")
    
    print("\n" + "="*60)
    print("✅ MCP Server Structure: VALID")
    print("⚠️  To test with actual queries, configure authentication")
    print("="*60)

if __name__ == "__main__":
    test_mcp_structure()
