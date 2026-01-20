"""List all folders from Google Drive.

Port of: src/functions/listAllFolders.ts
"""

from typing import List
from googleapiclient.errors import HttpError

from ..auth.google_oauth import get_drive_service
from ..models.types import Folder, ListFoldersResponse


async def list_all_folders() -> ListFoldersResponse:
    """List all folders in Google Drive.

    Returns:
        ListFoldersResponse with success status and folders list

    Raises:
        Exception: If API call fails
    """
    try:
        drive = get_drive_service()

        # Query for folders only
        query = "mimeType='application/vnd.google-apps.folder' and trashed=false"

        folders: List[Folder] = []
        page_token = None

        while True:
            try:
                # List folders with pagination
                response = drive.files().list(
                    q=query,
                    fields="nextPageToken, files(id, name)",
                    pageSize=1000,
                    pageToken=page_token
                ).execute()

                # Extract folders
                for file in response.get('files', []):
                    folders.append(Folder(
                        id=file.get('id'),
                        name=file.get('name')
                    ))

                # Check for next page
                page_token = response.get('nextPageToken')
                if not page_token:
                    break

            except HttpError as e:
                return ListFoldersResponse(
                    success=False,
                    message=f"Failed to list folders: {e}"
                )

        return ListFoldersResponse(
            success=True,
            folders=folders
        )

    except Exception as e:
        return ListFoldersResponse(
            success=False,
            message=f"Error listing folders: {str(e)}"
        )
