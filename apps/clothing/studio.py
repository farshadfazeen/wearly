"""Validated, account-owned Wearly Studio state."""
import json
from pathlib import Path
from django.http import JsonResponse
from django.db import transaction
from .models import PersonalProfile
from .character import CHOICES
from .views import owner_key

_CONFIG = json.loads(Path(__file__).with_name('studio_options.json').read_text(encoding='utf-8'))
OPTIONS = _CONFIG['options']
DEFAULTS = _CONFIG['defaults']


def reply(payload, status=200):
    response = JsonResponse(payload, status=status)
    response['Cache-Control'] = 'private, no-store'
    return response


def clean_state(raw):
    if not isinstance(raw, dict):
        raise ValueError('Invalid character settings.')
    state = {key: raw.get(key, DEFAULTS[key]) for key in OPTIONS}
    for key, value in state.items():
        if not isinstance(value, str) or value not in OPTIONS[key]:
            raise ValueError('Invalid character option: ' + key)
    return state


@transaction.atomic
def studio_action(request):
    if not request.user.is_authenticated:
        return reply({'error': 'Sign in to save your character.'}, 403)
    key = owner_key(request)
    if not key:
        return reply({'error': 'Sign in again to save your character.'}, 403)
    try:
        payload = request.POST.get('studio_state', '')
        if len(payload) > 16000:
            raise ValueError('Character settings are too large.')
        raw = json.loads(payload)
        if not isinstance(raw, dict):
            raise ValueError('Invalid character settings.')
        action = request.POST.get('action')
        profile, _ = PersonalProfile.objects.select_for_update().get_or_create(owner_key=key)
        if action == 'studio_portrait':
            base = {field: getattr(profile, field) for field in CHOICES}
            base.update(profile.studio_state or {})
            if not profile.studio_state:
                base.update({k: v for k, v in raw.items() if k in OPTIONS})
            if 'portrait_pose' not in raw:
                raise ValueError('Choose a portrait pose.')
            # Older legacy choices may not exist in the new catalogue.
            base = {k: v for k, v in base.items() if k in OPTIONS and isinstance(v, str) and v in OPTIONS[k]}
            base['portrait_pose'] = raw['portrait_pose']
            state = clean_state(base)
        elif action == 'studio_save':
            state = clean_state(raw)
        else:
            return reply({'error': 'Unknown character action.'}, 400)
    except (ValueError, TypeError) as exc:
        return reply({'error': str(exc)}, 400)
    profile.studio_state = state
    fields = ['studio_state', 'updated_at']
    for field, choices in CHOICES.items():
        value = state.get(field)
        if value in choices:
            setattr(profile, field, value)
            fields.append(field)
        elif field == 'hair_style':
            profile.hair_style = 'short'
            fields.append(field)
        elif field == 'beard':
            profile.beard = 'stubble'
            fields.append(field)
    profile.save(update_fields=fields)
    return reply({'saved': True, 'state': state})
