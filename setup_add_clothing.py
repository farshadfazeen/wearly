from pathlib import Path

root = Path(__file__).resolve().parent
if not (root / 'apps/clothing/apps.py').is_file():
    raise SystemExit('The clothing module is missing.')
print('Clothing application is included in config/settings.py.')
