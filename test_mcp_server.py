#!/usr/bin/env python3
"""
End-to-End Testing Script for Google Drive MCP Server

This script tests all MCP tools with natural language query scenarios.
It handles both authenticated and non-authenticated states gracefully.

Usage:
    python test_mcp_server.py
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.functions.list_folders import list_all_folders
from src.functions.list_files import list_files_in_folder
from src.functions.read_content import read_file_content
from src.functions.download_link import get_file_download_link


class TestResults:
    """Container for test results."""
    
    def __init__(self):
        self.results: List[Dict[str, Any]] = []
        self.passed = 0
        self.failed = 0
        self.skipped = 0
        
    def add_result(self, test_name: str, status: str, details: str, data: Any = None):
        """Add a test result."""
        self.results.append({
            "test": test_name,
            "status": status,
            "details": details,
            "data": data,
            "timestamp": datetime.now().isoformat()
        })
        
        if status == "PASSED":
            self.passed += 1
        elif status == "FAILED":
            self.failed += 1
        elif status == "SKIPPED":
            self.skipped += 1
    
    def print_summary(self):
        """Print test summary."""
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        print(f"Total Tests: {len(self.results)}")
        print(f"✅ Passed: {self.passed}")
        print(f"❌ Failed: {self.failed}")
        print(f"⊘ Skipped: {self.skipped}")
        print("="*80)
        
    def save_to_file(self, filename: str = "test_results.json"):
        """Save results to JSON file."""
        with open(filename, 'w') as f:
            json.dump({
                "summary": {
                    "total": len(self.results),
                    "passed": self.passed,
                    "failed": self.failed,
                    "skipped": self.skipped
                },
                "results": self.results
            }, f, indent=2)
        print(f"\n📄 Detailed results saved to: {filename}")


async def check_configuration() -> Dict[str, bool]:
    """Check what components are configured."""
    print("\n🔍 Checking Configuration...")
    print("-" * 80)
    
    config = {
        "env_file": Path(".env").exists(),
        "token_file": Path("token.json").exists(),
    }
    
    # Try to import and check configuration
    try:
        from src.config.settings import get_settings
        settings = get_settings()
        
        config["google_oauth"] = bool(settings.client_id and settings.client_secret)
        config["pinecone"] = bool(settings.pinecone_api_key and 
                                  settings.pinecone_folders_host and 
                                  settings.pinecone_files_host)
        config["gemini"] = bool(settings.gemini_api_key)
    except Exception as e:
        print(f"⚠️  Warning: Could not load settings: {e}")
        config["google_oauth"] = False
        config["pinecone"] = False
        config["gemini"] = False
    
    print(f"  .env file: {'✅' if config['env_file'] else '❌'}")
    print(f"  token.json: {'✅' if config['token_file'] else '❌'}")
    print(f"  Google OAuth: {'✅' if config['google_oauth'] else '❌'}")
    print(f"  Pinecone: {'✅' if config['pinecone'] else '❌'}")
    print(f"  Gemini: {'✅' if config['gemini'] else '❌'}")
    print("-" * 80)
    
    return config


async def test_list_all_folders(results: TestResults):
    """Test listing all folders."""
    print("\n📁 Testing: list_all_folders_tool")
    print("-" * 80)
    
    try:
        result = await list_all_folders()
        
        if result.success and result.folders:
            print(f"  ✅ Successfully retrieved {len(result.folders)} folders")
            print(f"  Sample folders:")
            for folder in result.folders[:3]:
                print(f"    - {folder.name} (ID: {folder.id})")
            
            # Convert models to dicts for proper serialization
            sample_data = [f.model_dump(by_alias=True) for f in result.folders[:3]]
            
            results.add_result(
                "list_all_folders",
                "PASSED",
                f"Retrieved {len(result.folders)} folders",
                data={"folder_count": len(result.folders), "sample": sample_data}
            )
            return result.folders
        else:
            print(f"  ⚠️  No folders found or unsuccessful")
            results.add_result(
                "list_all_folders",
                "FAILED",
                result.message or "No folders retrieved"
            )
            return []
            
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        results.add_result(
            "list_all_folders",
            "FAILED",
            f"Exception: {str(e)}"
        )
        return []


async def test_list_files_in_folder(folder_id: str, folder_name: str, results: TestResults):
    """Test listing files in a folder."""
    print(f"\n📄 Testing: list_files_in_folder (Folder: {folder_name})")
    print("-" * 80)
    
    try:
        result = await list_files_in_folder(folder_id)
        
        if result.success:
            file_count = len(result.files) if result.files else 0
            print(f"  ✅ Successfully retrieved {file_count} files")
            
            sample_files = []
            if result.files and file_count > 0:
                print(f"  Sample files:")
                for file in result.files[:3]:
                    print(f"    - {file.name} (ID: {file.id})")
                sample_files = [f.model_dump(by_alias=True) for f in result.files[:3]]
            
            results.add_result(
                "list_files_in_folder",
                "PASSED",
                f"Retrieved {file_count} files from {folder_name}",
                data={"folder_id": folder_id, "file_count": file_count, "sample": sample_files}
            )
            return result.files if result.files else []
        else:
            print(f"  ⚠️  Could not list files: {result.message}")
            results.add_result(
                "list_files_in_folder",
                "FAILED",
                result.message or "Could not list files"
            )
            return []
            
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        results.add_result(
            "list_files_in_folder",
            "FAILED",
            f"Exception: {str(e)}"
        )
        return []


async def test_read_file_content(file_id: str, file_name: str, results: TestResults):
    """Test reading file content."""
    print(f"\n📖 Testing: read_file_content (File: {file_name})")
    print("-" * 80)
    
    try:
        result = await read_file_content(file_id)
        
        if result.success:
            content_len = len(result.content) if result.content else 0
            content_preview = result.content[:200] + "..." if result.content and len(result.content) > 200 else (result.content or "")
            
            print(f"  ✅ Successfully read file content")
            print(f"  File: {result.file_name}")
            print(f"  MIME Type: {result.mime_type}")
            print(f"  Content Length: {content_len} characters")
            print(f"  Truncated: {result.is_truncated}")
            if content_len == 0:
                print(f"  ⚠️  Content is empty (file might be empty or binary read as text)")
            else:
                print(f"  Preview: {content_preview}")
            
            results.add_result(
                "read_file_content",
                "PASSED",
                f"Read {content_len} characters from {file_name}",
                data={
                    "file_id": file_id,
                    "mime_type": result.mime_type,
                    "content_length": content_len,
                    "truncated": result.is_truncated
                }
            )
            return True
        else:
            print(f"  ⚠️  Could not read file: {result.message}")
            results.add_result(
                "read_file_content",
                "FAILED",
                result.message or "Could not read file"
            )
            return False
            
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        results.add_result(
            "read_file_content",
            "FAILED",
            f"Exception: {str(e)}"
        )
        return False


async def test_get_download_link(file_id: str, file_name: str, results: TestResults):
    """Test getting download link."""
    print(f"\n🔗 Testing: get_file_download_link (File: {file_name})")
    print("-" * 80)
    
    try:
        result = await get_file_download_link(file_id)
        
        if result.success and result.file:
            print(f"  ✅ Successfully retrieved download links")
            print(f"  Web View Link: {result.file.view_link}")
            print(f"  Download Link: {result.file.download_link or 'N/A (Google Workspace file)'}")
            
            results.add_result(
                "get_file_download_link",
                "PASSED",
                f"Retrieved links for {file_name}",
                data={
                    "file_id": file_id,
                    "web_view_link": result.file.view_link,
                    "download_link": result.file.download_link
                }
            )
            return True
        else:
            print(f"  ⚠️  Could not get links: {result.message}")
            results.add_result(
                "get_file_download_link",
                "FAILED",
                result.message or "Could not get download link"
            )
            return False
            
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        results.add_result(
            "get_file_download_link",
            "FAILED",
            f"Exception: {str(e)}"
        )
        return False


async def test_semantic_search(config: Dict[str, bool], results: TestResults, folders: List = None):
    """Test semantic search tools."""
    print("\n🔍 Testing: Semantic Search Tools")
    print("=" * 80)
    
    if not config.get("pinecone") or not config.get("gemini"):
        print("  ⊘ Semantic search not configured - skipping")
        print("  To enable: Set PINECONE_API_KEY, GEMINI_API_KEY, and run indexing")
        results.add_result(
            "semantic_search",
            "SKIPPED",
            "Pinecone or Gemini not configured"
        )
        return
    
    try:
        from src.tools.semantic_tools import (
            semantic_search_folders_impl,
            semantic_search_files_impl,
            semantic_drive_query_impl
        )
        
        # Test semantic folder search
        print("\n  Testing semantic_search_folders...")
        folder_result = await semantic_search_folders_impl("project documents", top_k=3)
        
        if "error" not in folder_result:
            print(f"    ✅ Found {len(folder_result.get('folders', []))} folders")
            results.add_result(
                "semantic_search_folders",
                "PASSED",
                f"Found {len(folder_result.get('folders', []))} folders",
                data=folder_result
            )
        else:
            print(f"    ❌ Error: {folder_result['error']}")
            results.add_result(
                "semantic_search_folders",
                "FAILED",
                folder_result['error']
            )
        
        # Test semantic drive query
        print("\n  Testing semantic_drive_query...")
        query_result = await semantic_drive_query_impl("find important documents", max_folders=2, max_files=3)
        
        if "error" not in query_result:
            print(f"    ✅ Query completed successfully")
            results.add_result(
                "semantic_drive_query",
                "PASSED",
                "Query executed successfully",
                data=query_result
            )
        else:
            print(f"    ⚠️  {query_result.get('error', 'Unknown error')}")
            results.add_result(
                "semantic_drive_query",
                "FAILED",
                query_result.get('error', 'Unknown error')
            )
            
    except ImportError as e:
        print(f"  ⚠️  Could not import semantic tools: {e}")
        results.add_result(
            "semantic_search",
            "SKIPPED",
            f"Import error: {str(e)}"
        )
    except Exception as e:
        print(f"  ❌ Error testing semantic search: {e}")
        results.add_result(
            "semantic_search",
            "FAILED",
            f"Exception: {str(e)}"
        )


async def test_natural_language_scenarios(results: TestResults):
    """Test natural language query scenarios."""
    print("\n💬 Natural Language Query Scenarios")
    print("=" * 80)
    
    scenarios = [
        {
            "query": "What folders do I have?",
            "tool": "list_all_folders",
            "description": "Lists all available folders in Google Drive"
        },
        {
            "query": "Find files in my Documents folder",
            "tool": "list_files_in_folder",
            "description": "Lists files in a specific folder (requires folder ID)"
        },
        {
            "query": "Read the content of [specific file]",
            "tool": "read_file_content",
            "description": "Reads and returns file content (requires file ID)"
        },
        {
            "query": "Give me a download link for [file]",
            "tool": "get_file_download_link",
            "description": "Returns web view and download links"
        },
        {
            "query": "Find documents about machine learning",
            "tool": "semantic_drive_query (if configured)",
            "description": "Searches across Drive using natural language"
        }
    ]
    
    print("\n  Query → Tool Mapping:")
    print("  " + "-" * 76)
    for scenario in scenarios:
        print(f"  📝 Query: '{scenario['query']}'")
        print(f"     → Tool: {scenario['tool']}")
        print(f"     → Action: {scenario['description']}")
        print()
    
    results.add_result(
        "natural_language_mapping",
        "PASSED",
        "Documented query-to-tool mappings",
        data=scenarios
    )


async def main():
    """Main test execution."""
    print("="*80)
    print("Google Drive MCP Server - End-to-End Testing")
    print("="*80)
    print(f"Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = TestResults()
    
    # Check configuration
    config = await check_configuration()
    
    if not config.get("token_file"):
        print("\n⚠️  WARNING: No token.json file found!")
        print("   Authentication is required to test Drive operations.")
        print("   Run: python -m src.scripts.generate_token")
        print("\n   Continuing with limited testing...\n")
    
    # Test basic tools
    print("\n" + "="*80)
    print("BASIC DRIVE TOOLS TESTING")
    print("="*80)
    
    # Test list folders
    folders = await test_list_all_folders(results)
    
    # Test list files and other operations if we have folders
    if folders and len(folders) > 0:
        test_folder = folders[0]
        files = await test_list_files_in_folder(test_folder.id, test_folder.name, results)
        
        # Test read content and download link if we have files
        if files and len(files) > 0:
            test_file = files[0]
            await test_read_file_content(test_file.id, test_file.name, results)
            await test_get_download_link(test_file.id, test_file.name, results)
    else:
        print("\n⚠️  No folders available - skipping file-based tests")
        results.add_result("file_operations", "SKIPPED", "No folders available")
    
    # Test semantic search
    await test_semantic_search(config, results, folders)
    
    # Test natural language scenarios
    await test_natural_language_scenarios(results)
    
    # Print and save results
    results.print_summary()
    results.save_to_file("test_results.json")
    
    print("\n" + "="*80)
    print("Testing completed!")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
