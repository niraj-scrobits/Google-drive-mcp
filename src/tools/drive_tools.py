"""Basic folder and file operation MCP tools using FastMCP.

Provides tools for listing folders and files, reading content, and getting download links.

Port of: src/tools/listAllFolders.tools.ts, listFilesInFolder.tools.ts, 
         returnFile.tools.ts, readFileContent.tools.ts
"""

import json

from ..functions.list_folders import list_all_folders
from ..functions.list_files import list_files_in_folder
from ..functions.read_content import read_file_content
from ..functions.download_link import get_file_download_link


def register_basic_tools(mcp):
    """Register all basic Drive operation tools with FastMCP.

    Args:
        mcp: FastMCP server instance
    """

    @mcp.tool()
    async def list_all_folders_tool():
        """List all folders in Google Drive.
        
        Returns a list of all folders accessible in the user's Google Drive.
        Each folder includes its ID and name.
        """
        result = await list_all_folders()
        return json.dumps(result.model_dump(by_alias=True), indent=2)

    @mcp.tool()
    async def list_files_in_folder(folderId: str):
        """List all files in a specific Google Drive folder.
        
        Args:
            folderId: The ID of the folder to list files from
        
        Returns a list of files in the specified folder with their IDs and names.
        """
        result = await list_files_in_folder(folderId)
        return json.dumps(result.model_dump(by_alias=True), indent=2)

    @mcp.tool()
    async def read_file_content(fileId: str):
        """Read and return the textual content of a file in Google Drive.
        
        For Google Docs/Sheets/Slides it exports as plain text.
        Supports PDFs, text files, and Google Workspace files.
        For non-text files it returns an explanatory error.
        
        Args:
            fileId: The ID of the file to read the contents of
        
        Returns the file content along with metadata (name, MIME type, truncation status).
        """
        result = await read_file_content(fileId)

        if not result.success:
            return json.dumps(
                {
                    "error": result.message
                    or "Failed to read the requested file. Please check the file ID and try again."
                },
                indent=2,
            )

        # Format response similar to TypeScript version
        header_lines = [
            f"File: {result.file_name or 'unknown'}",
            f"MIME type: {result.mime_type or 'unknown'}",
        ]

        if result.is_truncated:
            header_lines.append("Note: Content truncated for length.")

        header_lines.extend(["", ""])
        header = "\n".join(header_lines)

        return f"{header}{result.content or ''}"

    @mcp.tool()
    async def get_file_download_link(fileId: str):
        """Get download and view links for a Google Drive file.
        
        Args:
            fileId: The ID of the file to get links for
        
        Returns the file's web view link and download link.
        """
        result = await get_file_download_link(fileId)
        return json.dumps(result.model_dump(by_alias=True), indent=2)
