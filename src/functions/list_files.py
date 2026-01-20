"""List files in a specific Google Drive folder.

Port of: src/functions/listFilesInFolder.ts
"""

from typing import List
from googleapiclient.errors import HttpError

from ..auth.google_oauth import get_drive_service
from ..models.types import File, ListFilesResponse


async def list_files_in_folder(folder_id: str) -> ListFilesResponse:
    """List all files in a specific folder.

    Args:
        folder_id: Google Drive folder ID

    Returns:
        ListFilesResponse with success status and files list
    """
    try:
        drive = get_drive_service()

        # Query for files in folder (exclude folders themselves)
        query = (
            f"'{folder_id}' in parents and "
            f"mimeType!='application/vnd.google-apps.folder' and "
            f"trashed=false"
        )

        files: List[File] = []
        page_token = None

        while True:
            try:
                # List files with pagination
                response = drive.files().list(
                    q=query,
                    fields="nextPageToken, files(id, name)",
                    pageSize=1000,
                    pageToken=page_token
                ).execute()

                # Extract files
                for file_item in response.get('files', []):
                    files.append(File(
                        id=file_item.get('id'),
                        name=file_item.get('name')
                    ))

                # Check for next page
                page_token = response.get('nextPageToken')
                if not page_token:
                    break

            except HttpError as e:
                return ListFilesResponse(
                    success=False,
                    message=f"Failed to list files: {e}"
                )

        return ListFilesResponse(
            success=True,
            files=files
        )

    except Exception as e:
        return ListFilesResponse(
            success=False,
            message=f"Error listing files: {str(e)}"
        )
