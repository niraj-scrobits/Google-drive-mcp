#!/usr/bin/env python3
"""Script to index Google Drive for semantic search.

Usage:
    python -m src.scripts.index_drive full      # Full sync
    python -m src.scripts.index_drive folders   # Index folders only
    python -m src.scripts.index_drive folder <id>  # Index specific folder

Port of: src/scripts/indexDrive.ts
"""

import sys
import asyncio
import argparse

from ..config.settings import get_settings
from ..lib.pinecone_client import init_pinecone
from ..lib.embeddings import init_embeddings
from ..services.indexer import (
    full_sync,
    index_all_folders,
    index_files_in_folder,
)
from ..auth.google_oauth import get_drive_service


async def main_async(args):
    """Main async function."""
    settings = get_settings()

    # Initialize Pinecone
    pinecone_api_key = settings.pinecone_api_key
    pinecone_index_folders = settings.pinecone_index_folders
    pinecone_index_files = settings.pinecone_index_files
    folders_host = settings.pinecone_folders_host
    files_host = settings.pinecone_files_host

    if not pinecone_api_key:
        print("Error: PINECONE_API_KEY not set in environment")
        sys.exit(1)

    if not folders_host or not files_host:
        print("Error: PINECONE_FOLDERS_HOST and PINECONE_FILES_HOST must be set")
        sys.exit(1)

    try:
        init_pinecone(
            pinecone_api_key,
            pinecone_index_folders,
            pinecone_index_files,
            folders_host,
            files_host,
        )
        print("✓ Pinecone initialized")
    except Exception as e:
        print(f"Error initializing Pinecone: {e}")
        sys.exit(1)

    # Initialize embeddings
    gemini_api_key = settings.gemini_api_key
    embedding_model = settings.embedding_model

    if not gemini_api_key:
        print("Error: GEMINI_API_KEY not set in environment")
        sys.exit(1)

    try:
        init_embeddings(gemini_api_key, embedding_model)
        print("✓ Gemini embeddings initialized")
    except Exception as e:
        print(f"Error initializing embeddings: {e}")
        sys.exit(1)

    # Execute command
    try:
        if args.command in ["full", "sync"]:
            print("\n🔄 Starting full Drive sync...")
            await full_sync()
            print("\n✅ Full sync completed!")

        elif args.command == "folders":
            print("\n📁 Indexing all folders...")
            await index_all_folders()
            print("\n✅ Folder indexing completed!")

        elif args.command == "folder":
            if not args.folder_id:
                print("Error: Folder ID required")
                print("Usage: python -m src.scripts.index_drive folder <folderId>")
                sys.exit(1)

            # Get folder name
            try:
                drive = get_drive_service()
                folder_res = drive.files().get(
                    fileId=args.folder_id, fields="id, name"
                ).execute()
                folder_name = folder_res.get("name", args.folder_id)

                print(f"\n📁 Indexing folder: {folder_name}")
                await index_files_in_folder(args.folder_id, folder_name)
                print(f"\n✅ Folder indexing completed!")

            except Exception as e:
                print(f"Error indexing folder {args.folder_id}: {e}")
                sys.exit(1)

        else:
            print("Unknown command. Use 'full', 'folders', or 'folder <id>'")
            sys.exit(1)

    except Exception as e:
        print(f"\n❌ Error during indexing: {e}")
        sys.exit(1)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Index Google Drive for semantic search"
    )
    parser.add_argument(
        "command",
        choices=["full", "sync", "folders", "folder"],
        help="Indexing command to execute",
    )
    parser.add_argument(
        "folder_id", nargs="?", help="Folder ID (required for 'folder' command)"
    )

    args = parser.parse_args()

    # Run async main
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
