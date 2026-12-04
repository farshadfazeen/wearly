from pathlib import Path
from PIL import Image, ImageOps

root = Path(__file__).resolve().parent / 'static' / 'images'
for path in sorted(root.glob('*.png')):
    target = path.with_suffix('.webp')
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert('RGBA' if 'A' in source.getbands() else 'RGB')
        image.thumbnail((1100, 1400), Image.Resampling.LANCZOS)
        image.save(target, 'WEBP', quality=82, method=4)
    print(f'{path.name}: {path.stat().st_size // 1024} KB -> {target.stat().st_size // 1024} KB')
print('Artwork ready. Original PNG files were preserved.')
