"""Pydantic data models for Google Drive MCP server.

Port of: src/types.ts
"""

from typing import Optional, List
from pydantic import BaseModel, Field


class Folder(BaseModel):
    """Represents a Google Drive folder."""

    id: Optional[str] = Field(None, description="Folder ID")
    name: Optional[str] = Field(None, description="Folder name")


class File(BaseModel):
    """Represents a Google Drive file."""

    id: Optional[str] = Field(None, description="File ID")
    name: Optional[str] = Field(None, description="File name")
    view_link: Optional[str] = Field(None, alias="viewLink", description="Web view link")
    download_link: Optional[str] = Field(None, alias="downloadLink", description="Download link")

    class Config:
        populate_by_name = True


class ListFoldersResponse(BaseModel):
    """Response for list folders operation."""

    success: bool
    folders: Optional[List[Folder]] = None
    message: Optional[str] = None


class ListFilesResponse(BaseModel):
    """Response for list files operation."""

    success: bool
    files: Optional[List[File]] = None
    message: Optional[str] = None


class ReturnFileResponse(BaseModel):
    """Response for return file operation."""

    success: bool
    file: Optional[File] = None
    message: Optional[str] = None


class FileContentResult(BaseModel):
    """Result of reading file content."""

    success: bool
    content: Optional[str] = None
    file_name: Optional[str] = Field(None, alias="fileName")
    mime_type: Optional[str] = Field(None, alias="mimeType")
    is_truncated: Optional[bool] = Field(None, alias="isTruncated")
    message: Optional[str] = None

    class Config:
        populate_by_name = True


class SemanticFolderResult(BaseModel):
    """Semantic search result for a folder."""

    folder_id: str = Field(..., alias="folderId")
    name: str
    path: str
    score: float

    class Config:
        populate_by_name = True


class SemanticFileResult(BaseModel):
    """Semantic search result for a file."""

    file_id: str = Field(..., alias="fileId")
    name: str
    folder_id: str = Field(..., alias="folderId")
    folder_name: Optional[str] = Field(None, alias="folderName")
    score: float

    class Config:
        populate_by_name = True


class FileContent(BaseModel):
    """File content with metadata."""

    file_id: str = Field(..., alias="fileId")
    file_name: str = Field(..., alias="fileName")
    content: str
    is_truncated: Optional[bool] = Field(None, alias="isTruncated")

    class Config:
        populate_by_name = True


class SemanticQueryResult(BaseModel):
    """Complete semantic query result."""

    folders: List[SemanticFolderResult]
    files: List[SemanticFileResult]
    content: Optional[List[FileContent]] = None
