import pytest

from src.storage import service
from src.storage.constants import ImageFormat, StorageFolder
from src.storage.exceptions import ImageTooLarge, InvalidImage, StoredFileNotFound

PNG = b"\x89PNG\r\n\x1a\n" + bytes(32)


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (PNG, ImageFormat.PNG),
        (b"\xff\xd8\xff\xe0" + bytes(16), ImageFormat.JPEG),
        (b"RIFF\x00\x00\x00\x00WEBPVP8 ", ImageFormat.WEBP),
        (b"RIFF\x00\x00\x00\x00WAVEfmt ", None),
        (b"<svg xmlns='http://www.w3.org/2000/svg'/>", None),
        (b"GIF89a", None),
        (b"", None),
    ],
    ids=["png", "jpeg", "webp", "riff-not-webp", "svg", "gif", "empty"],
)
def test_detect_image_format(data: bytes, expected: ImageFormat | None) -> None:
    assert service.detect_image_format(data) == expected


async def test_saved_image_can_be_opened_and_deleted() -> None:
    path = await service.save_image(PNG, StorageFolder.USER_PHOTOS, "owner")

    assert path.startswith("users/owner-")
    assert path.endswith(".png")
    stored = service.open_image(path)
    assert stored.media_type == "image/png"
    assert stored.path.read_bytes() == PNG

    await service.delete(path)
    with pytest.raises(StoredFileNotFound):
        service.open_image(path)


async def test_each_upload_gets_a_new_name() -> None:
    first = await service.save_image(PNG, StorageFolder.SOURCE_LOGOS, "same")
    second = await service.save_image(PNG, StorageFolder.SOURCE_LOGOS, "same")

    assert first != second


async def test_rejects_non_images_and_oversize_files() -> None:
    with pytest.raises(InvalidImage):
        await service.save_image(b"not an image", StorageFolder.USER_PHOTOS, "x")
    with pytest.raises(ImageTooLarge):
        await service.save_image(PNG + bytes(3 * 1024 * 1024), StorageFolder.USER_PHOTOS, "x")


@pytest.mark.parametrize("path", ["../../etc/passwd", "/etc/passwd", "users/../../secret"])
def test_paths_outside_media_dir_are_refused(path: str) -> None:
    with pytest.raises(StoredFileNotFound):
        service.open_image(path)
