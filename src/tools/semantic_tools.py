"""Semantic search MCP tools using FastMCP.

Provides three semantic search tools for Google Drive:
1. semantic_search_folders - Find folders by natural language
2. semantic_search_files - Find files within specific folders  
3. semantic_drive_query - Primary orchestrator tool

Port of: src/tools/semantic.tools.ts
"""

import json
from typing import List, Optional

from ..lib.embeddings import embed_text, is_initialized as embeddings_initialized
from ..lib.pinecone_client import (
    query_index,
    get_folder_index_name,
    get_file_index_name,
    is_initialized as pinecone_initialized,
)
from ..functions.read_content import read_file_content
from ..models.types import (
    SemanticFolderResult,
    SemanticFileResult,
    SemanticQueryResult,
    FileContent,
)


async def semantic_search_folders_impl(query: str, top_k: int = 5) -> dict:
    """Search folders using semantic similarity.

    Args:
        query: Natural language query
        top_k: Number of top results to return

    Returns:
        Dict with folders or error message
    """
    try:
        if not query or not isinstance(query, str):
            return {"error": "Query is required"}

        # Check if embeddings are initialized
        if not embeddings_initialized():
            return {
                "error": "Semantic search not available. Please configure GEMINI_API_KEY and run indexing."
            }

        # Generate embedding for query
        query_embedding = await embed_text(query)

        # Search Pinecone folder index
        results = await query_index(get_folder_index_name(), query_embedding, top_k)

        folders = [
            SemanticFolderResult(
                folderId=result["id"],
                name=result["metadata"].get("name", ""),
                path=result["metadata"].get("path", ""),
                score=result["score"],
            )
            for result in results
        ]

        return {"folders": [f.model_dump(by_alias=True) for f in folders]}

    except Exception as e:
        print(f"Error in semantic_search_folders: {e}")
        return {"error": f"Failed to search folders: {str(e)}"}


async def semantic_search_files_impl(
    folder_ids: List[str], query: str, top_k: int = 3
) -> dict:
    """Search files within specific folders using semantic similarity.

    Args:
        folder_ids: Array of folder IDs to search within
        query: Natural language query
        top_k: Number of top results to return per folder

    Returns:
        Dict with files or error message
    """
    try:
        # Check if embeddings are initialized
        if not embeddings_initialized():
            return {
                "error": "Semantic search not available. Please configure GEMINI_API_KEY and run indexing."
            }

        # Generate embedding for query
        query_embedding = await embed_text(query)

        # Search files in each folder
        all_files: List[SemanticFileResult] = []

        for folder_id in folder_ids:
            try:
                results = await query_index(
                    get_file_index_name(),
                    query_embedding,
                    top_k,
                    filter_dict={"folderId": {"$eq": folder_id}},
                )

                files = [
                    SemanticFileResult(
                        fileId=result["id"],
                        name=result["metadata"].get("name", ""),
                        folderId=result["metadata"].get("folderId", folder_id),
                        folderName=result["metadata"].get("folderName"),
                        score=result["score"],
                    )
                    for result in results
                ]

                all_files.extend(files)

            except Exception as e:
                print(f"Error searching files in folder {folder_id}: {e}")

        # Sort by score and return top results
        all_files.sort(key=lambda x: x.score, reverse=True)
        top_files = all_files[: top_k * len(folder_ids)]

        return {"files": [f.model_dump(by_alias=True) for f in top_files]}

    except Exception as e:
        print(f"Error in semantic_search_files: {e}")
        return {"error": f"Failed to search files: {str(e)}"}


async def semantic_drive_query_impl(
    query: str,
    max_folders: int = 2,
    max_files: int = 3,
    include_content: bool = True,
) -> dict:
    """Primary orchestrator for semantic search across Google Drive.

    Args:
        query: Natural language query
        max_folders: Maximum number of folders to search
        max_files: Maximum number of files to read
        include_content: Whether to include file contents in response

    Returns:
        Dict with folders, files, and optionally content
    """
    try:
        # Check if embeddings and Pinecone are initialized
        if not embeddings_initialized() or not pinecone_initialized():
            return {
                "error": "Semantic search not available. Please configure PINECONE_API_KEY, GEMINI_API_KEY and run indexing.",
                "suggestion": "Use list-all-folders and list-files-in-folder tools instead.",
            }

        # Step 1: Generate embedding for query
        query_embedding = await embed_text(query)

        # Step 2: Search folders
        folder_results = await query_index(
            get_folder_index_name(), query_embedding, max_folders
        )

        folders = [
            SemanticFolderResult(
                folderId=result["id"],
                name=result["metadata"].get("name", ""),
                path=result["metadata"].get("path", ""),
                score=result["score"],
            )
            for result in folder_results
        ]

        if not folders:
            return {
                "folders": [],
                "files": [],
                "message": "No matching folders found",
            }

        # Step 3: Search files in top folders
        folder_ids = [f.folder_id for f in folders]
        all_files: List[SemanticFileResult] = []

        for folder_id in folder_ids:
            try:
                file_results = await query_index(
                    get_file_index_name(),
                    query_embedding,
                    max_files,
                    filter_dict={"folderId": {"$eq": folder_id}},
                )

                files = [
                    SemanticFileResult(
                        fileId=result["id"],
                        name=result["metadata"].get("name", ""),
                        folderId=result["metadata"].get("folderId", folder_id),
                        folderName=result["metadata"].get("folderName"),
                        score=result["score"],
                    )
                    for result in file_results
                ]

                all_files.extend(files)

            except Exception as e:
                print(f"Error searching files in folder {folder_id}: {e}")

        # Sort by score and get top files
        all_files.sort(key=lambda x: x.score, reverse=True)
        top_files = all_files[:max_files]

        # Step 4: Read file contents if requested
        content: List[FileContent] = []

        if include_content and top_files:
            for file in top_files:
                try:
                    content_result = await read_file_content(file.file_id)
                    if content_result.success and content_result.content:
                        content.append(
                            FileContent(
                                fileId=file.file_id,
                                fileName=file.name,
                                content=content_result.content,
                                isTruncated=content_result.is_truncated,
                            )
                        )
                except Exception as e:
                    print(f"Error reading content for file {file.name}: {e}")

        # Build result
        result = SemanticQueryResult(
            folders=folders,
            files=top_files,
            content=content if include_content else None,
        )

        return result.model_dump(by_alias=True, exclude_none=True)

    except Exception as e:
        print(f"Error in semantic_drive_query: {e}")
        return {"error": f"Failed to execute semantic query: {str(e)}"}


# Tool registration functions for FastMCP
def register_semantic_tools(mcp):
    """Register all semantic search tools with FastMCP.

    Args:
        mcp: FastMCP server instance
    """

    @mcp.tool()
    async def semantic_search_folders(query: str, topK: int = 5):
        """Search Google Drive folders using semantic similarity.
        
        This is the preferred method for finding folders by natural language query.
        Returns top matching folders with relevance scores.
        Always use this before searching for files.

        Args:
            query: Natural language query describing the folder you want to find
                (e.g., "DSA questions", "college notes", "project documents")
            topK: Number of top results to return (default: 5)
        """
        result = await semantic_search_folders_impl(query, topK)
        return json.dumps(result, indent=2)

    @mcp.tool()
    async def semantic_search_files(folderIds: list[str], query: str, topK: int = 3):
        """Search files within specific folders using semantic similarity.
        
        Use this after finding relevant folders with semantic_search_folders.
        Returns top matching files with relevance scores.

        Args:
            folderIds: Array of folder IDs to search within
            query: Natural language query describing the file you want to find
            topK: Number of top results to return per folder (default: 3)
        """
        result = await semantic_search_files_impl(folderIds, query, topK)
        return json.dumps(result, indent=2)

    @mcp.tool()
    async def semantic_drive_query(
        query: str,
        maxFolders: int = 2,
        maxFiles: int = 3,
        includeContent: bool = True,
    ):
        """Primary tool for semantic search across Google Drive.
        
        This is the recommended entry point for finding files by natural language query.
        It automatically:
        1) Finds relevant folders
        2) Searches files within those folders
        3) Reads the top matching file contents
        
        Always use this tool first when searching for files or information in Drive.
        Falls back to individual tools if needed.

        Args:
            query: Natural language query describing what you want to find
                (e.g., "find a file which contains DSA questions",
                "show me notes about machine learning",
                "where are my project documents")
            maxFolders: Maximum number of folders to search (default: 2)
            maxFiles: Maximum number of files to read (default: 3)
            includeContent: Whether to include file contents in response (default: true)
        """
        result = await semantic_drive_query_impl(
            query, maxFolders, maxFiles, includeContent
        )
        return json.dumps(result, indent=2)
