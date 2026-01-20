"""Get download link for a Google Drive file.

Port of: src/functions/returnFile.ts
"""

from googleapiclient.errors import HttpError

from ..auth.google_oauth import get_drive_service
from ..models.types import File, ReturnFileResponse


async def get_file_download_link(file_id: str) -> ReturnFileResponse:
    """Get download/view link for a file.

    Args:
        file_id: Google Drive file ID

    Returns:
        ReturnFileResponse with file metadata and links
    """
    try:
        drive = get_drive_service()

        # Get file metadata
        try:
            file_metadata = drive.files().get(
                fileId=file_id,
                fields="id, name, webViewLink, webContentLink"
            ).execute()
        except HttpError as e:
            return ReturnFileResponse(
                success=False,
                message=f"File not found or inaccessible: {e}"
            )

        file = File(
            id=file_metadata.get("id"),
            name=file_metadata.get("name"),
            view_link=file_metadata.get("webViewLink"),
            download_link=file_metadata.get("webContentLink")
        )

        return ReturnFileResponse(
            success=True,
            file=file
        )

    except Exception as e:
        return ReturnFileResponse(
            success=False,
            message=f"Error getting file link: {str(e)}"
        )
