from fastapi import status

from src.exceptions import DomainError, NotFound


class InvalidImage(DomainError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = "invalid_image"
    message = "Image must be PNG, JPEG or WebP"


class ImageTooLarge(DomainError):
    status_code = status.HTTP_413_CONTENT_TOO_LARGE
    code = "image_too_large"
    message = "Image is too large"


class StoredFileNotFound(NotFound):
    code = "file_not_found"
    message = "File not found"
