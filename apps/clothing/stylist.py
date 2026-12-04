"""Rank compatible looks using garment attributes and optional FashionCLIP inference."""
import logging
from collections import defaultdict
from itertools import product
from io import BytesIO

from PIL import Image
from django.conf import settings

from .models import ClothingItem

logger = logging.getLogger(__name__)
OCCASIONS = ('Everyday', 'Work', 'Date night', 'Party', 'Exercise', 'Special occasion')
STYLES = ('Minimalist', 'Casual', 'Smart casual', 'Streetwear', 'Formal', 'Sportswear')
WEATHER = ('Any weather', 'Hot', 'Mild', 'Cold', 'Rainy')
NEUTRALS = {'black', 'white', 'grey', 'navy', 'beige', 'cream', 'brown'}


def compatibility(a, b):
    a, b = a.lower(), b.lower()
    if not a or not b:
        return 0
    if a == b or a in NEUTRALS or b in NEUTRALS:
        return 2
    return 0


def garment_score(item, occasion, style, weather):
    kind = item.subcategory.lower()
    score = 2 * item.favourite
    score += 3 * (item.style.lower() == style.lower())
    score += 3 * (item.occasion.lower() == occasion.lower())
    if style in ('Formal', 'Smart casual') or occasion == 'Work':
        score += 3 if kind in ('shirt', 'polo shirt', 'trousers', 'loafers', 'formal shoes', 'blazer') else 0
        score -= 3 if kind in ('tank top', 'shorts', 'joggers', 'sandals') else 0
    if style == 'Sportswear' or occasion == 'Exercise':
        score += 4 if kind in ('t-shirt', 'tank top', 'shorts', 'joggers', 'sneakers') else 0
    if style == 'Streetwear':
        score += 3 if kind in ('hoodie', 'jeans', 'sneakers', 'cap') else 0
    if weather == 'Hot':
        score += 3 if kind in ('t-shirt', 'polo shirt', 'shorts', 'sandals', 'tank top') else 0
        score -= 5 if kind in ('coat', 'hoodie', 'sweater') else 0
    if weather in ('Cold', 'Rainy'):
        score += 3 if kind in ('boots', 'coat', 'jacket', 'hoodie', 'trousers', 'jeans') else 0
        score -= 5 if kind in ('sandals', 'shorts', 'tank top') else 0
    return score


def visual_scores(items, occasion, style, weather):
    """Use one bounded batch, sharing the installed classification model."""
    try:
        import torch
        from .ai import MODEL_LOCK, fashion_model, text_features

        with MODEL_LOCK, torch.inference_mode():
            model, transform, _ = fashion_model()
            tensors, ids = [], []
            for item in items:
                try:
                    with Image.open(BytesIO(bytes(item.image))) as source:
                        rgba = source.convert('RGBA')
                        canvas = Image.new('RGB', rgba.size, 'white')
                        canvas.paste(rgba, mask=rgba.getchannel('A'))
                        tensors.append(transform(canvas))
                        ids.append(item.pk)
                except (OSError, ValueError):
                    continue
            if not tensors:
                return {}, False
            scores = {}
            for start in range(0, len(tensors), 4):
                embeddings = model.encode_image(torch.stack(tensors[start:start + 4]))
                embeddings = embeddings / embeddings.norm(dim=-1, keepdim=True).clamp_min(1e-8)
                prompt = (f'a photo of {style.lower()} fashion for {occasion.lower()}',)
                if weather != 'Any weather':
                    prompt += (f'clothing appropriate for {weather.lower()} weather',)
                values = (embeddings @ text_features(prompt).T).mean(dim=1).tolist()
                scores.update(zip(ids[start:start + 4], values))
            return scores, True
    except Exception:
        logger.warning('FashionCLIP styling inference unavailable', exc_info=True)
        return {}, False


def generate(owner, occasion, style, weather, anchor_id=None, use_visual=True):
    candidates = list(ClothingItem.objects.filter(owner_key=owner, in_laundry=False).defer('image'))
    anchor = next((item for item in candidates if str(item.pk) == str(anchor_id)), None)
    groups = defaultdict(list)
    scores = {item.pk: garment_score(item, occasion, style, weather) for item in candidates}
    for item in candidates:
        groups[item.category].append(item)
    for key, values in groups.items():
        values.sort(key=lambda item: (-scores[item.pk], str(item.pk)))
        groups[key] = values[:5]
    if anchor and anchor not in groups[anchor.category]:
        groups[anchor.category].append(anchor)
    # Bound the image inference workload; metadata ranking remains available offline.
    selected = [item for key in ('Tops', 'Bottoms', 'Footwear', 'Outerwear', 'Accessories', 'Bags', 'Dresses & One-pieces') for item in groups[key][:2]]
    if anchor and anchor not in selected:
        selected.append(anchor)
    visual, used = visual_scores(selected, occasion, style, weather) if use_visual and selected and not settings.ON_VERCEL else ({}, False)
    for pk, score in visual.items():
        scores[pk] += 5 * score
    combinations = []
    base = list(product(groups['Tops'], groups['Bottoms']))
    base.extend((item,) for item in groups['Dresses & One-pieces'] if item.subcategory in ('Suit', 'Traditional garment', 'Jumpsuit', 'Dress'))
    for core in base:
        for shoes in groups['Footwear'] or [None]:
            pieces = list(core) + ([shoes] if shoes else [])
            if anchor and anchor.category in ('Tops', 'Bottoms', 'Footwear', 'Dresses & One-pieces') and anchor not in pieces:
                continue
            for key in ('Outerwear', 'Accessories', 'Bags'):
                if anchor and anchor.category == key:
                    pieces.append(anchor)
                elif key == 'Outerwear' and weather in ('Cold', 'Rainy') and groups[key]:
                    pieces.append(max(groups[key], key=lambda item: scores[item.pk] + compatibility(pieces[0].primary_color, item.primary_color)))
                elif key == 'Accessories' and groups[key]:
                    item = max(groups[key], key=lambda item: scores[item.pk] + compatibility(pieces[0].primary_color, item.primary_color))
                    if scores[item.pk] >= 1:
                        pieces.append(item)
            if anchor and anchor not in pieces:
                continue
            score = sum(scores[item.pk] for item in pieces) + sum(compatibility(a.primary_color, b.primary_color) for i, a in enumerate(pieces) for b in pieces[i + 1:])
            combinations.append((score / len(pieces), pieces))
    combinations.sort(key=lambda pair: -pair[0])
    results, seen = [], set()
    for _, pieces in combinations:
        key = frozenset(item.pk for item in pieces)
        if key in seen:
            continue
        seen.add(key)
        results.append(pieces)
        if len(results) == 3:
            break
    return results, used
