"""Local image analysis and optional text recognition."""
import logging
import os
from functools import lru_cache
from threading import Lock

from PIL import Image, ImageFilter

from .catalog import BRANDS, CATEGORIES, COLORS
from .imaging import center_cutout

logger = logging.getLogger(__name__)
MODEL_LOCK = Lock()
MODEL_ID = 'hf-hub:Marqo/marqo-fashionCLIP'
LABELS = [(category, label) for category, labels in CATEGORIES.items() for label in labels if label != 'Other']
STYLES = ['Casual', 'Minimalist', 'Streetwear', 'Smart casual', 'Formal', 'Sportswear']
OCCASIONS = ['Everyday', 'Work', 'Evening', 'Exercise', 'Special occasion']


@lru_cache(maxsize=1)
def background_session():
    from rembg import new_session

    return new_session('birefnet-general-lite', providers=['CPUExecutionProvider'])


@lru_cache(maxsize=1)
def fashion_model():
    import open_clip

    model, _, transform = open_clip.create_model_and_transforms(MODEL_ID, device='cpu')
    model.eval()
    return model, transform, open_clip.get_tokenizer(MODEL_ID)


@lru_cache(maxsize=8)
def text_features(prompts):
    import torch

    model, _, tokenizer = fashion_model()
    with torch.inference_mode():
        text = model.encode_text(tokenizer(list(prompts)))
        return text / text.norm(dim=-1, keepdim=True).clamp_min(1e-8)


def classify(image, guide):
    import torch

    model, transform, _ = fashion_model()
    background = Image.new('RGB', image.size, 'white')
    background.paste(image, mask=image.getchannel('A'))
    with torch.inference_mode():
        features = model.encode_image(transform(background).unsqueeze(0))
        features = features / features.norm(dim=-1, keepdim=True).clamp_min(1e-8)

        def best(prompts):
            scores = (100 * features @ text_features(tuple(prompts)).T).softmax(dim=-1)[0]
            values, indices = scores.topk(2)
            if float(values[0]) < 0.24 or float(values[0] - values[1]) < 0.045:
                return None
            return int(indices[0])

        labels = LABELS
        if guide == 'legs':
            labels = [pair for pair in LABELS if pair[0] in ('Bottoms', 'Footwear')]
        elif guide == 'body':
            labels = [pair for pair in LABELS if pair[0] in ('Tops', 'Outerwear', 'Dresses & One-pieces')]
        index = best([f'a photo of a {label}' for _, label in labels])
        style = best([f'a {style.lower()} style fashion garment' for style in STYLES])
        occasion = best([f'clothing suitable for {occasion.lower()}' for occasion in OCCASIONS])
    category, subtype = labels[index] if index is not None else ('', '')
    return category, subtype, STYLES[style] if style is not None else '', OCCASIONS[occasion] if occasion is not None else ''


def detect_colors(image):
    sample = image.copy()
    sample.thumbnail((160, 160))
    pixels = [(r, g, b) for r, g, b, a in sample.getdata() if a > 220]
    if not pixels:
        return '', ''
    strip = Image.new('RGB', (len(pixels), 1))
    strip.putdata(pixels)
    quantized = strip.quantize(colors=8)
    palette = quantized.getpalette()
    counts = {}
    for count, index in quantized.getcolors():
        rgb = palette[index * 3:index * 3 + 3]
        name = min(COLORS, key=lambda c: sum((a - b) ** 2 for a, b in zip(rgb, COLORS[c])))
        counts[name] = counts.get(name, 0) + count
    ordered = sorted(counts, key=counts.get, reverse=True)
    second = ordered[1] if len(ordered) > 1 and counts[ordered[1]] / len(pixels) >= 0.18 else ''
    return ordered[0], second


@lru_cache(maxsize=1)
def ocr_model():
    from paddleocr import PaddleOCR

    return PaddleOCR(
        text_detection_model_name='PP-OCRv5_mobile_det',
        text_recognition_model_name='en_PP-OCRv5_mobile_rec',
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        device='cpu',
    )


def detect_brand(image):
    if os.environ.get('WEARLY_ENABLE_OCR', '0') != '1':
        return ''
    import numpy as np

    for result in ocr_model().predict(np.asarray(image.convert('RGB'))):
        for text, score in zip(result.get('rec_texts', []), result.get('rec_scores', [])):
            if float(score) >= 0.85:
                for brand in BRANDS:
                    if text.strip().casefold() == brand.casefold():
                        return brand
    return ''


def analyze(image, guide=''):
    output = image.copy()
    status = {'background': False, 'classification': False}
    category = subtype = primary = secondary = brand = style = occasion = ''
    with MODEL_LOCK:
        try:
            from rembg import remove

            cutout = remove(image, session=background_session()).convert('RGBA')
            alpha = cutout.getchannel('A')
            if alpha.getextrema()[0] == 255:
                raise ValueError('No background isolated')
            output = center_cutout(cutout)
            status['background'] = True
        except Exception:
            logger.warning('Background removal unavailable', exc_info=True)
        try:
            category, subtype, style, occasion = classify(output, guide)
            status['classification'] = bool(subtype)
        except Exception:
            logger.warning('Clothing classification unavailable', exc_info=True)
        if status['background'] or image.getchannel('A').getextrema()[0] == 0:
            primary, secondary = detect_colors(output)
        try:
            brand = detect_brand(image)
        except Exception:
            logger.warning('Brand detection unavailable', exc_info=True)
        # Apply mild sharpening without changing the garment colours or alpha mask.
        alpha = output.getchannel('A')
        rgb = output.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1, percent=30, threshold=4))
        output = rgb.convert('RGBA')
        output.putalpha(alpha)
    return output, {
        'category': category, 'subcategory': subtype,
        'primary_color': primary, 'secondary_color': secondary, 'brand': brand,
        'name': ' '.join(filter(None, [primary, subtype])) if subtype else '',
        'style': style, 'occasion': occasion,
    }, status
