"""Shared character rendering data for Profile and the future Home view."""
from .catalog import COLORS
from .models import CharacterSelection, ClothingItem, OutfitPlan, PersonalProfile
from .wardrobe_views import today

SKINS = {'fair': '#f4c5a3', 'warm': '#d99365', 'tan': '#b9794e', 'brown': '#985b3f', 'deep': '#69412f', 'rich': '#432a21'}
HAIR = {'black': '#252228', 'brown': '#583b2c', 'auburn': '#873f2d', 'blond': '#c49a56', 'silver': '#a7a7ac', 'copper': '#b8431f', 'purple': '#7c5cff', 'teal': '#2fa7a0', 'pink': '#e86aa6'}
EYES = {'brown': '#533b2d', 'black': '#262328', 'green': '#527454', 'blue': '#547b9c', 'hazel': '#8b6738', 'grey': '#777b80'}
CHOICES = {
    'skin': tuple(SKINS), 'hair_color': tuple(HAIR), 'hair_style': ('waves', 'short', 'curly', 'buzz', 'locs', 'long', 'bun', 'bald'),
    'face': ('oval', 'round', 'square'), 'eyes': tuple(EYES), 'beard': ('none', 'stubble', 'full'),
    'glasses': ('none', 'round', 'square', 'sunglasses'),
    'eye_shape': ('natural', 'round', 'narrow'),
    'mouth': ('smile', 'grin', 'calm', 'smirk'),
    'headphones': ('off', 'on'),
}


def color(value, fallback):
    rgb = COLORS.get(value)
    return '#%02x%02x%02x' % rgb if rgb else fallback


def character_context(key, outfit=None, use_selection=True):
    profile = PersonalProfile.objects.filter(owner_key=key).first() if key else None
    profile = profile or PersonalProfile()
    if outfit is None and use_selection and key:
        selection = CharacterSelection.objects.filter(owner_key=key, outfit__owner_key=key).select_related('outfit').first()
        outfit = selection.outfit if selection else None
    items = list(ClothingItem.objects.filter(owner_key=key, outfits=outfit).defer('image')) if key and outfit else []
    slots = {}
    for item in items:
        slots.setdefault(item.category, item)
    top = slots.get('Tops') or slots.get('Dresses & One-pieces')
    bottom, shoes, outer = (slots.get(name) for name in ('Bottoms', 'Footwear', 'Outerwear'))
    def shade(item, default):
        return color(item.primary_color, default) if item else default
    subtype = top.subcategory.lower() if top else ''
    accessories = {item.subcategory.lower(): item for item in items if item.category == 'Accessories'}
    bag = slots.get('Bags')
    hat = accessories.get('hat') or accessories.get('cap')
    watch = accessories.get('watch')
    return {'character_profile': profile, 'character_outfit': outfit, 'character_items': items,
            'avatar': {'skin': SKINS.get(profile.skin, SKINS['warm']), 'hair': HAIR.get(profile.hair_color, HAIR['black']),
                       'eyes': EYES.get(profile.eyes, EYES['brown']), 'top': shade(top, '#f24a08'),
                       'bottom': shade(bottom, '#333a47'), 'shoes': shade(shoes, '#f5f5f5'),
                       'outer': shade(outer, '#444444'), 'has_outer': bool(outer),
                       'long_sleeves': subtype in ('shirt', 'sweater', 'hoodie') or bool(outer),
                       'collar': subtype in ('shirt', 'polo shirt', 'suit'), 'hoodie': subtype == 'hoodie',
                       'shorts': bool(bottom and bottom.subcategory.lower() == 'shorts'),
                       'bag': shade(bag, '#333333'), 'has_bag': bool(bag),
                       'hat': shade(hat, '#333333'), 'has_hat': bool(hat),
                       'watch': shade(watch, '#222222'), 'has_watch': bool(watch),
                       'outfit_sunglasses': 'sunglasses' in accessories}}


def today_character_context(key):
    """Prefer a scheduled look today; otherwise use the selected character outfit."""
    plans = OutfitPlan.objects.filter(outfit__owner_key=key, date=today()).select_related('outfit') if key else OutfitPlan.objects.none()
    selected = CharacterSelection.objects.filter(owner_key=key, outfit__owner_key=key).values_list('outfit_id', flat=True).first() if key else None
    plan = plans.filter(outfit_id=selected).first() if selected else None
    plan = plan or plans.order_by('pk').first()
    return character_context(key, outfit=plan.outfit if plan else None)
