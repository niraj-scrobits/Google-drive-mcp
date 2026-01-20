"""Drive semantic indexing service.

Handles indexing Google Drive folders and files into Pinecone vector database
with semantic embeddings from Google Gemini.

Port of: src/services/driveSemanticIndexer.ts
"""

import asyncio
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional

from googleapiclient.errors import HttpError

from ..auth.google_oauth import get_drive_service
from ..functions.list_folders import list_all_folders
from ..functions.list_files import list_files_in_folder
from ..functions.read_content import read_file_content
from ..lib.embeddings import embed_text, embed_texts
from ..lib.pinecone_client import (
    upsert_vectors,
    get_folder_index_name,
    get_file_index_name,
)


# Constants
PREVIEW_TEXT_LENGTH = 5000  # 5KB preview
MAX_FILE_PREVIEW_LENGTH = 2000  # 2KB for folder summary


async def build_folder_semantic_text(
    folder_id: str, folder_name: str, folder_path: str
) -> Tuple[str, List[str]]:
    """Build semantic text representation for a folder.

    Args:
        folder_id: Folder ID
        folder_name: Folder name
        folder_path: Full folder path

    Returns:
        Tuple of (semantic_text, file_names)
    """
    try:
        # Get all files in folder
        files_response = await list_files_in_folder(folder_id)
        files = files_response.files or []
        file_names = [f.name for f in files if f.name]

        # Build preview text from first few files
        preview_text = ""
        files_to_preview = files[:5]  # Preview first 5 files

        for file in files_to_preview:
            if not file.id:
                continue

            try:
                content_result = await read_file_content(file.id)
                if content_result.success and content_result.content:
                    preview = (
                        content_result.content[:MAX_FILE_PREVIEW_LENGTH]
                        .replace("\n", " ")
                        .replace("  ", " ")
                        .strip()
                    )
                    preview_text += f"{file.name}: {preview}\n"

            except Exception as e:
                # Skip files that can't be read
                print(f"Skipping preview for file {file.name}: {e}")

        # Build semantic text
        parts = [
            f"Folder: {folder_name}",
            f"Path: {folder_path}",
            f"Files: {', '.join(file_names)}",
        ]

        if preview_text:
            parts.append(f"Content preview:\n{preview_text}")

        semantic_text = "\n".join(parts)

        return semantic_text, file_names

    except Exception as e:
        print(f"Error building folder semantic text for {folder_name}: {e}")
        # Return basic info even if preview fails
        return f"Folder: {folder_name}\nPath: {folder_path}", []


async def build_file_semantic_text(
    file_id: str,
    file_name: str,
    folder_id: str,
    folder_name: str,
    mime_type: str,
) -> str:
    """Build semantic text representation for a file.

    Args:
        file_id: File ID
        file_name: File name
        folder_id: Parent folder ID
        folder_name: Parent folder name
        mime_type: File MIME type

    Returns:
        Semantic text representation
    """
    try:
        # Get preview text from file
        preview_text = ""
        content_result = await read_file_content(file_id)

        if content_result.success and content_result.content:
            preview_text = (
                content_result.content[:PREVIEW_TEXT_LENGTH]
                .replace("\n", " ")
                .replace("  ", " ")
                .strip()
            )

        # Build semantic text
        parts = [
            f"File: {file_name}",
            f"Folder: {folder_name}",
            f"Type: {mime_type}",
        ]

        if preview_text:
            parts.append(f"Content:\n{preview_text}")

        semantic_text = "\n".join(parts)

        return semantic_text

    except Exception as e:
        print(f"Error building file semantic text for {file_name}: {e}")
        # Return basic info even if content read fails
        return f"File: {file_name}\nFolder: {folder_name}\nType: {mime_type}"


async def index_folder(
    folder_id: str, folder_name: str, folder_path: str
) -> None:
    """Index a single folder.

    Args:
        folder_id: Folder ID
        folder_name: Folder name
        folder_path: Full folder path
    """
    try:
        # Build semantic text
        semantic_text, file_names = await build_folder_semantic_text(
            folder_id, folder_name, folder_path
        )

        # Generate embedding
        embedding = await embed_text(semantic_text)

        # Prepare metadata
        metadata = {
            "type": "folder",
            "name": folder_name,
            "path": folder_path,
            "summary": semantic_text[:1000],  # Store summary in metadata
            "fileNames": ", ".join(file_names),
            "lastSynced": datetime.utcnow().isoformat(),
        }

        # Upsert to Pinecone
        await upsert_vectors(
            get_folder_index_name(),
            [{"id": folder_id, "values": embedding, "metadata": metadata}],
        )

        print(f"Indexed folder: {folder_name} ({folder_id})")

    except Exception as e:
        print(f"Error indexing folder {folder_name}: {e}")
        raise


async def index_file(
    file_id: str,
    file_name: str,
    folder_id: str,
    folder_name: str,
    mime_type: str,
) -> None:
    """Index a single file.

    Args:
        file_id: File ID
        file_name: File name
        folder_id: Parent folder ID
        folder_name: Parent folder name
        mime_type: File MIME type
    """
    try:
        # Build semantic text
        semantic_text = await build_file_semantic_text(
            file_id, file_name, folder_id, folder_name, mime_type
        )

        # Generate embedding
        embedding = await embed_text(semantic_text)

        # Prepare metadata
        metadata = {
            "type": "file",
            "name": file_name,
            "folderId": folder_id,
            "folderName": folder_name,
            "mimeType": mime_type,
            "previewText": semantic_text[:2000],  # Store preview in metadata
            "lastSynced": datetime.utcnow().isoformat(),
        }

        # Upsert to Pinecone
        await upsert_vectors(
            get_file_index_name(),
            [{"id": file_id, "values": embedding, "metadata": metadata}],
        )

        print(f"Indexed file: {file_name} ({file_id})")

    except Exception as e:
        print(f"Error indexing file {file_name}: {e}")
        raise


async def get_folder_path(folder_id: str) -> str:
    """Get folder path by traversing parent folders.

    Args:
        folder_id: Folder ID

    Returns:
        Full folder path
    """
    try:
        drive = get_drive_service()
        path = []
        current_id = folder_id

        while current_id:
            try:
                folder_res = drive.files().get(
                    fileId=current_id, fields="id, name, parents"
                ).execute()

                folder_name = folder_res.get("name")
                if folder_name:
                    path.insert(0, folder_name)

                # Get parent folder
                parents = folder_res.get("parents", [])
                current_id = parents[0] if parents else None

            except HttpError:
                break

        return "/" + "/".join(path)

    except Exception as e:
        print(f"Error getting folder path for {folder_id}: {e}")
        return "/"


async def index_all_folders() -> None:
    """Index all folders in Drive."""
    try:
        print("Starting folder indexing...")
        folders_response = await list_all_folders()

        if not folders_response.success or not folders_response.folders:
            raise RuntimeError("Failed to list folders")

        folders = folders_response.folders
        print(f"Found {len(folders)} folders to index")

        # Process folders in batches
        batch_size = 10
        for i in range(0, len(folders), batch_size):
            batch = folders[i : i + batch_size]

            # Process batch concurrently
            tasks = []
            for folder in batch:
                if not folder.id or not folder.name:
                    continue

                async def index_folder_task(f=folder):
                    try:
                        path = await get_folder_path(f.id)
                        await index_folder(f.id, f.name, path)
                    except Exception as e:
                        print(f"Failed to index folder {f.name}: {e}")

                tasks.append(index_folder_task())

            await asyncio.gather(*tasks, return_exceptions=True)

            print(
                f"Indexed {min(i + batch_size, len(folders))}/{len(folders)} folders"
            )

            # Small delay between batches
            if i + batch_size < len(folders):
                await asyncio.sleep(1)

        print("Folder indexing completed")

    except Exception as e:
        print(f"Error indexing folders: {e}")
        raise


async def index_files_in_folder(folder_id: str, folder_name: str) -> None:
    """Index all files in a specific folder.

    Args:
        folder_id: Folder ID
        folder_name: Folder name
    """
    try:
        files_response = await list_files_in_folder(folder_id)

        if not files_response.success or not files_response.files:
            print(f"No files found in folder {folder_name}")
            return

        files = files_response.files
        print(f"Indexing {len(files)} files in folder {folder_name}")

        # Get file metadata including MIME type
        drive = get_drive_service()
        file_details = []

        for file in files:
            if not file.id:
                continue

            try:
                meta_res = drive.files().get(
                    fileId=file.id, fields="id, name, mimeType"
                ).execute()

                file_details.append(
                    {
                        "id": file.id,
                        "name": file.name or "",
                        "mimeType": meta_res.get("mimeType", "unknown"),
                    }
                )

            except HttpError as e:
                print(f"Error getting metadata for file {file.name}: {e}")

        # Process files in batches
        batch_size = 5
        for i in range(0, len(file_details), batch_size):
            batch = file_details[i : i + batch_size]

            # Process batch concurrently
            tasks = []
            for file in batch:
                async def index_file_task(f=file):
                    try:
                        await index_file(
                            f["id"],
                            f["name"],
                            folder_id,
                            folder_name,
                            f["mimeType"],
                        )
                    except Exception as e:
                        print(f"Failed to index file {f['name']}: {e}")

                tasks.append(index_file_task())

            await asyncio.gather(*tasks, return_exceptions=True)

            print(
                f"Indexed {min(i + batch_size, len(file_details))}/{len(file_details)} files in {folder_name}"
            )

            # Delay between batches to avoid rate limits
            if i + batch_size < len(file_details):
                await asyncio.sleep(2)

        print(f"Completed indexing files in folder {folder_name}")

    except Exception as e:
        print(f"Error indexing files in folder {folder_name}: {e}")
        raise


async def full_sync() -> None:
    """Full sync: index all folders and their files."""
    try:
        print("Starting full Drive sync...")

        # First, index all folders
        await index_all_folders()

        # Then, get folders again and index their files
        folders_response = await list_all_folders()
        if not folders_response.success or not folders_response.folders:
            raise RuntimeError("Failed to list folders for file indexing")

        folders = folders_response.folders
        print(f"Indexing files in {len(folders)} folders...")

        for folder in folders:
            if not folder.id or not folder.name:
                continue

            try:
                await index_files_in_folder(folder.id, folder.name)
            except Exception as e:
                print(f"Failed to index files in folder {folder.name}: {e}")

            # Delay between folders
            await asyncio.sleep(1)

        print("Full sync completed")

    except Exception as e:
        print(f"Error during full sync: {e}")
        raise
