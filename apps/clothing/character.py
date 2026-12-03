"""Independent character appearance for the profile and dashboard."""
from .models import PersonalProfile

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


def character_context(key):
    profile = PersonalProfile.objects.filter(owner_key=key).first() if key else None
    profile = profile or PersonalProfile()
    return {
        'character_profile': profile,
        'avatar': {
            'skin': SKINS.get(profile.skin, SKINS['warm']),
            'hair': HAIR.get(profile.hair_color, HAIR['black']),
            'eyes': EYES.get(profile.eyes, EYES['brown']),
        },
    }
