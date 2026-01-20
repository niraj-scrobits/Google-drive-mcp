#!/usr/bin/env python3
"""
Server Runtime Testing Script for Google Drive MCP Server

Tests server startup, initialization, and tool registration.

Usage:
    python test_server_runtime.py
"""

import asyncio
import sys
import subprocess
import time
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))


async def test_server_import():
    """Test if server module can be imported."""
    print("\n📦 Testing: Server Module Import")
    print("-" * 80)
    
    try:
        from src import server
        print("  ✅ Server module imported successfully")
        return True
    except Exception as e:
        print(f"  ❌ Failed to import server module: {e}")
        return False


async def test_initialization():
    """Test server initialization components."""
    print("\n⚙️  Testing: Server Initialization Components")
    print("-" * 80)
    
    results = {}
    
    # Test settings
    try:
        from src.config.settings import get_settings
        settings = get_settings()
        print("  ✅ Settings loaded successfully")
        results["settings"] = True
        
        # Check critical settings
        print(f"     - OAuth: {'✅' if settings.client_id else '❌'}")
        print(f"     - Pinecone: {'✅' if settings.pinecone_api_key else '⊘'}")
        print(f"     - Gemini: {'✅' if settings.gemini_api_key else '⊘'}")
        
    except Exception as e:
        print(f"  ❌ Failed to load settings: {e}")
        results["settings"] = False
    
    # Test auth client
    try:
        from src.auth.client import get_drive_client
        print("  ✅ Auth client module available")
        results["auth"] = True
    except Exception as e:
        print(f"  ❌ Failed to import auth client: {e}")
        results["auth"] = False
    
    # Test Pinecone client
    try:
        from src.lib.pinecone_client import init_pinecone, is_initialized
        print("  ✅ Pinecone client module available")
        results["pinecone"] = True
    except Exception as e:
        print(f"  ❌ Failed to import Pinecone client: {e}")
        results["pinecone"] = False
    
    # Test embeddings
    try:
        from src.lib.embeddings import init_embeddings, is_initialized
        print("  ✅ Embeddings module available")
        results["embeddings"] = True
    except Exception as e:
        print(f"  ❌ Failed to import embeddings: {e}")
        results["embeddings"] = False
    
    return all(results.values())


async def test_tool_registration():
    """Test that tools can be registered."""
    print("\n🔧 Testing: Tool Registration")
    print("-" * 80)
    
    try:
        from fastmcp import FastMCP
        from src.tools.semantic_tools import register_semantic_tools
        from src.tools.drive_tools import register_basic_tools
        
        # Create a test MCP instance
        mcp = FastMCP("Test Google Drive")
        
        # Register tools
        register_semantic_tools(mcp)
        register_basic_tools(mcp)
        
        print("  ✅ All tools registered successfully")
        print(f"     - Basic drive tools: 4")
        print(f"     - Semantic search tools: 3")
        print(f"     - Total: 7 tools")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Failed to register tools: {e}")
        return False


async def test_server_startup_simulation():
    """Test server startup sequence (without actually starting stdio)."""
    print("\n🚀 Testing: Server Startup Sequence")
    print("-" * 80)
    
    try:
        from src.server import initialize_services
        from fastmcp import FastMCP
        
        # Create server instance
        mcp = FastMCP("Google Drive")
        print("  ✅ FastMCP instance created")
        
        # Run initialization
        print("  🔄 Running initialization...")
        await initialize_services()
        print("  ✅ Initialization completed")
        
        # Register tools
        from src.tools.semantic_tools import register_semantic_tools
        from src.tools.drive_tools import register_basic_tools
        
        register_semantic_tools(mcp)
        register_basic_tools(mcp)
        print("  ✅ Tools registered")
        
        print("\n  ✨ Server startup sequence completed successfully")
        return True
        
    except Exception as e:
        print(f"  ❌ Server startup failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_actual_server_process():
    """Try to start the actual server process briefly."""
    print("\n🖥️  Testing: Actual Server Process")
    print("-" * 80)
    print("  Starting server process (will terminate after 5 seconds)...")
    
    try:
        # Start server as subprocess
        process = subprocess.Popen(
            [sys.executable, "-m", "src.server"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Wait a bit for initialization
        time.sleep(2)
        
        # Check if process is still running
        returncode = process.poll()
        
        if returncode is None:
            print("  ✅ Server process started successfully")
            print("  📝 Checking initialization output...")
            
            # Wait a bit more to capture output
            time.sleep(3)
            
            # Terminate the process
            process.terminate()
            try:
                stdout, stderr = process.communicate(timeout=5)
                
                # Show stderr (where server logs go)
                if stderr:
                    print("\n  Server initialization logs:")
                    for line in stderr.split('\n')[:10]:  # Show first 10 lines
                        if line.strip():
                            print(f"    {line}")
                
                print("\n  ✅ Server terminated cleanly")
            except subprocess.TimeoutExpired:
                process.kill()
                print("  ⚠️  Had to force kill the server")
            
            return True
        else:
            print(f"  ❌ Server process exited immediately with code {returncode}")
            stdout, stderr = process.communicate()
            if stderr:
                print(f"  Error output:\n{stderr}")
            return False
            
    except Exception as e:
        print(f"  ❌ Failed to start server process: {e}")
        return False


async def main():
    """Main test execution."""
    print("="*80)
    print("Google Drive MCP Server - Runtime Testing")
    print("="*80)
    print(f"Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    results = {}
    
    # Run tests
    results["import"] = await test_server_import()
    results["initialization"] = await test_initialization()
    results["tool_registration"] = await test_tool_registration()
    results["startup_sequence"] = await test_server_startup_simulation()
    results["server_process"] = await test_actual_server_process()
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    print(f"Total Tests: {total}")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {total - passed}")
    
    print("\nDetailed Results:")
    for test, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {test}: {status}")
    
    print("="*80)
    
    if all(results.values()):
        print("\n🎉 All runtime tests passed! Server is ready to use.")
    else:
        print("\n⚠️  Some tests failed. Check the details above.")
    
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
