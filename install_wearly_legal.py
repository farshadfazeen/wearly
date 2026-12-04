from pathlib import Path

root = Path(__file__).resolve().parent
urls = root / 'config/urls.py'
auth = root / 'templates/accounts/authentication.html'
splash = root / 'templates/onboarding/splash.html'
source = urls.read_text(encoding='utf-8')
route = '    path("", include("config.legal_urls")),\n'
if 'config.legal_urls' not in source:
    if 'urlpatterns = [' not in source:
        raise SystemExit('Add the legal URL include manually in config/urls.py.')
    if 'from django.urls import include, path' not in source:
        if 'from django.urls import path' in source:
            source = source.replace('from django.urls import path', 'from django.urls import include, path', 1)
        else:
            raise SystemExit('Check the django.urls imports in config/urls.py.')
    source = source.replace('urlpatterns = [', 'urlpatterns = [\n' + route, 1)
links = '{% include "legal/links.html" %}'
updates = [(urls, source)]
for target in (auth, splash):
    if not target.exists():
        raise SystemExit(f'Missing {target}; no existing files were modified.')
    content = target.read_text(encoding='utf-8')
    if links not in content:
        if target == auth and '<p id="client-notice"' in content:
            content = content.replace('<p id="client-notice"', links + '\n            <p id="client-notice"', 1)
        elif '</main>' in content:
            content = content.replace('</main>', links + '</main>', 1)
        else:
            raise SystemExit(f'Add the legal links manually to {target}; no existing files were modified.')
    updates.append((target, content))
for target, content in updates:
    target.write_text(content, encoding='utf-8')
print('Wearly public pages connected. Run python manage.py check.')
