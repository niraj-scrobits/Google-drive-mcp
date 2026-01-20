#!/usr/bin/env python3
"""
Test MCP Server with a real query once authentication is configured.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

async def test_with_query():
    """Test the MCP server with a simple Drive query."""
    print("="*60)
    print("Testing Google Drive MCP Server with Query")
    print("="*60)
    
    # Check if authentication is configured
    if not Path("token.json").exists():
        print("\n❌ token.json not found!")
        print("Please run the setup first:")
        print("  chmod +x setup_auth.sh")
        print("  ./setup_auth.sh")
        print("")
        return
    
    print("\n✅ Authentication found")
    print("\n🔄 Testing: List all folders in Google Drive")
    print("-" * 60)
    
    try:
        from src.functions.list_folders import list_all_folders
        
        result = await list_all_folders()
        
        if result.success and result.folders:
            print(f"\n✅ SUCCESS! Found {len(result.folders)} folders:")
            print()
            for i, folder in enumerate(result.folders[:10], 1):
                print(f"  {i}. {folder.name}")
                print(f"     ID: {folder.id}")
            
            if len(result.folders) > 10:
                print(f"\n  ... and {len(result.folders) - 10} more folders")
            
            print("\n" + "="*60)
            print("🎉 MCP Server is working correctly!")
            print("="*60)
            print("\n✨ Example natural language queries you can now use:")
            print('  • "What folders do I have?"')
            print('  • "Show me files in [folder name]"')
            print('  • "Read the content of [file name]"')
            print()
            
        else:
            print(f"\n⚠️  No folders found or error: {result.message}")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTroubleshooting:")
        print("  1. Check .env has CLIENT_ID and CLIENT_SECRET")
        print("  2. Ensure token.json was generated successfully")
        print("  3. Verify Google Drive API is enabled in Cloud Console")

if __name__ == "__main__":
    asyncio.run(test_with_query())
