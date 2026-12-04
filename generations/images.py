from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MAX_SIDE = 1536
MAX_PIXELS = 40_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

Image.MAX_IMAGE_PIXELS = MAX_PIXELS


class InvalidImage(Exception):
    pass


def clean_image(file) -> bytes:
    """Validate an upload and return a clean JPEG.

    Re-encoding strips EXIF data (GPS, camera info), fixes phone rotation and
    shrinks the image to a sensible size.
    """
    if file.size > MAX_UPLOAD_BYTES:
        raise InvalidImage("Image is too large. Maximum size is 8MB.")

    try:
        img = Image.open(file)
        if img.format not in ALLOWED_FORMATS:
            raise InvalidImage("Only JPEG, PNG and WebP images are allowed.")
        if img.width * img.height > MAX_PIXELS:
            raise InvalidImage("Image resolution is too high.")
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise InvalidImage("That file is not a valid image.")

    img = ImageOps.exif_transpose(img)

    if img.mode in ("RGBA", "LA") or "transparency" in img.info:
        img = img.convert("RGBA")
        background = Image.new("RGB", img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])
        img = background
    else:
        img = img.convert("RGB")

    img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)

    out = BytesIO()
    img.save(out, "JPEG", quality=90, optimize=True)
    return out.getvalue()