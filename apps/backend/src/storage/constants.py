from enum import StrEnum


class ImageFormat(StrEnum):
    PNG = "png"
    JPEG = "jpg"
    WEBP = "webp"

    @property
    def media_type(self) -> str:
        return {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}[self.value]


class StorageFolder(StrEnum):
    USER_PHOTOS = "users"
    SOURCE_LOGOS = "sources"
