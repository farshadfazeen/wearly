from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD = 12 * 1024 * 1024
MAX_PIXELS = 30_000_000


def decode_image(upload):
    if not upload or upload.size > MAX_UPLOAD:
        raise ValueError('Choose an image under 12 MB.')
    try:
        with Image.open(upload) as source:
            if source.format not in ('PNG', 'JPEG', 'WEBP'):
                raise ValueError('Choose a JPG, PNG or WebP image.')
            if source.width * source.height > MAX_PIXELS:
                raise ValueError('Choose an image under 30 megapixels.')
            image = ImageOps.exif_transpose(source).convert('RGBA')
            image.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
            return image
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError('This image could not be opened.') from exc


def encode_image(image):
    image = image.copy()
    image.thumbnail((800, 800), Image.Resampling.LANCZOS)
    buffer = BytesIO()
    image.save(buffer, format='WEBP', quality=85, method=3, alpha_quality=95)
    return buffer.getvalue()


def center_cutout(image):
    bounds = image.getchannel('A').point(lambda p: 255 if p > 30 else 0).getbbox()
    if not bounds:
        raise ValueError('No clothing was isolated.')
    cropped = image.crop(bounds)
    cropped.thumbnail((850, 850), Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', (1000, 1000))
    canvas.alpha_composite(cropped, ((1000 - cropped.width) // 2, (1000 - cropped.height) // 2))
    return canvas
