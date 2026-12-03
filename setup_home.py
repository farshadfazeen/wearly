from pathlib import Path

if not (Path(__file__).resolve().parent / 'config/settings.py').is_file():
    raise SystemExit('Extract the complete Wearly archive first.')
print('Wearly settings are ready. Run python manage.py migrate.')
