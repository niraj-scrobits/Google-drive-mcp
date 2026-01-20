"""Read file content from Google Drive with support for multiple file types.

Handles Google Workspace files, PDFs, text files, and provides appropriate
error messages for binary files.

Port of: src/functions/readFileContent.ts
"""

import io
from typing import Optional
from googleapiclient.errors import HttpError
from pypdf import PdfReader

from ..auth.google_oauth import get_drive_service
from ..models.types import FileContentResult
from ..config.settings import get_settings


# MIME type constants
TEXT_MIME_TYPES = [
    "text/",
    "application/json",
    "application/xml",
    "application/javascript",
    "application/typescript",
    "application/x-sh",
    "application/x-bash",
    "application/x-python",
    "application/x-yaml",
    "application/x-toml",
    "application/csv",
    "text/csv",
    "application/x-csv",
]

BINARY_MIME_TYPES = [
    "image/",
    "video/",
    "audio/",
    "application/zip",
    "application/x-zip-compressed",
    "application/x-rar-compressed",
    "application/x-tar",
    "application/gzip",
    "application/x-gzip",
]

OFFICE_MIME_TYPES = [
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # .docx
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",  # .pptx
    "application/msword",  # .doc
    "application/vnd.ms-excel",  # .xls
    "application/vnd.ms-powerpoint",  # .ppt
]


def is_text_mime_type(mime_type: str) -> bool:
    """Check if MIME type is text-based."""
    return any(mime_type.startswith(type_prefix) for type_prefix in TEXT_MIME_TYPES)


def is_binary_mime_type(mime_type: str) -> bool:
    """Check if MIME type is binary."""
    return any(mime_type.startswith(type_prefix) for type_prefix in BINARY_MIME_TYPES)


def is_office_mime_type(mime_type: str) -> bool:
    """Check if MIME type is Microsoft Office."""
    return mime_type in OFFICE_MIME_TYPES


def can_export_to_text(mime_type: str) -> bool:
    """Check if file can be exported to text (Google Workspace files)."""
    return mime_type.startswith("application/vnd.google-apps.")


def get_export_mime_type(mime_type: str) -> str:
    """Get export MIME type for Google Workspace files."""
    if mime_type.startswith("application/vnd.google-apps."):
        return "text/plain"
    return "text/plain"


async def read_file_content(file_id: str) -> FileContentResult:
    """Read content from a Google Drive file.

    Args:
        file_id: Google Drive file ID

    Returns:
        FileContentResult with success status, content, and metadata
    """
    settings = get_settings()
    max_content_length = settings.max_content_length

    try:
        drive = get_drive_service()

        # Get file metadata
        try:
            meta_response = drive.files().get(
                fileId=file_id,
                fields="id, name, mimeType"
            ).execute()
        except HttpError as e:
            return FileContentResult(
                success=False,
                message=f"File not found or inaccessible: {e}"
            )

        file_name = meta_response.get("name")
        mime_type = meta_response.get("mimeType", "")

        # Check if file is binary
        if is_binary_mime_type(mime_type):
            return FileContentResult(
                success=False,
                message=f"Cannot read binary file content as text. File type: {mime_type}. "
                        f"Use the download link tool instead."
            )

        # Check if file is native Office file
        if is_office_mime_type(mime_type):
            return FileContentResult(
                success=False,
                message=f"Cannot read native Office file content directly. "
                        f"Please convert the file to Google Workspace format "
                        f"(Google Docs/Sheets/Slides) first, or use the download link tool. "
                        f"File type: {mime_type}"
            )

        raw_content = ""

        # Handle Google Workspace files
        if can_export_to_text(mime_type):
            try:
                export_mime_type = get_export_mime_type(mime_type)
                export_response = drive.files().export(
                    fileId=file_id,
                    mimeType=export_mime_type
                ).execute()

                # Decode bytes to string
                if isinstance(export_response, bytes):
                    raw_content = export_response.decode('utf-8', errors='ignore')
                else:
                    raw_content = str(export_response)

            except HttpError as e:
                return FileContentResult(
                    success=False,
                    message=f"Cannot convert file to text format: {e}. MIME type: {mime_type}"
                )

        # Handle PDF files
        elif mime_type == "application/pdf":
            try:
                # Get file content
                get_response = drive.files().get_media(fileId=file_id).execute()

                # Parse PDF
                pdf_stream = io.BytesIO(get_response)
                pdf_reader = PdfReader(pdf_stream)

                # Extract text from all pages
                text_parts = []
                for page in pdf_reader.pages:
                    text_parts.append(page.extract_text())

                raw_content = "\n".join(text_parts)

            except Exception as e:
                return FileContentResult(
                    success=False,
                    message=f"Failed to read PDF content: {e}"
                )

        # Handle text files
        elif is_text_mime_type(mime_type):
            try:
                get_response = drive.files().get_media(fileId=file_id).execute()

                # Decode bytes to string
                if isinstance(get_response, bytes):
                    raw_content = get_response.decode('utf-8', errors='ignore')
                else:
                    raw_content = str(get_response)

            except HttpError as e:
                return FileContentResult(
                    success=False,
                    message=f"Failed to read file content: {e}. MIME type: {mime_type}"
                )

        # Unknown MIME type - try to read as text
        else:
            try:
                get_response = drive.files().get_media(fileId=file_id).execute()

                # Decode bytes to string
                if isinstance(get_response, bytes):
                    raw_content = get_response.decode('utf-8', errors='ignore')
                else:
                    raw_content = str(get_response)

                # Check if content looks binary (contains null bytes or many non-printable chars)
                if '\x00' in raw_content or len([c for c in raw_content if ord(c) < 32 and c not in '\n\r\t']) > len(raw_content) * 0.05:
                    return FileContentResult(
                        success=False,
                        message=f"File appears to be binary or non-textual. MIME type: {mime_type}. "
                                f"Cannot read as text."
                    )

            except Exception as e:
                return FileContentResult(
                    success=False,
                    message=f"Cannot read file content. File may be binary or in an unsupported format. "
                            f"MIME type: {mime_type}. Error: {e}"
                )

        # Truncate if too long
        content = raw_content
        is_truncated = False

        if len(content) > max_content_length:
            content = content[:max_content_length] + "\n\n...[truncated for length]"
            is_truncated = True

        return FileContentResult(
            success=True,
            content=content,
            file_name=file_name,
            mime_type=mime_type,
            is_truncated=is_truncated
        )

    except Exception as e:
        return FileContentResult(
            success=False,
            message=f"Error reading file content: {str(e)}"
        )
