# Wearly

Wear smarter. Every day.

Python-first Django digital wardrobe, outfit planner and illustrated character studio. Mobile-first PWA with an adaptive desktop interface.

## Run locally (Windows PowerShell)

Extract into a new folder. Copy your existing `static/images` artwork into this folder. For a fresh install:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py runserver
```

Open http://127.0.0.1:8000/. Local development login: `admin` / `123`. Regular registration and login also work once migrations are applied. Do not use the demo credentials in production.

If using your existing Python environment, activate that environment rather than reinstalling it. Stop the server before replacing files. Back up the entire original project and its database first. This archive includes a new settings module and does not contain your private settings, `.env`, database, or environment. To preserve an existing SQLite database and anonymous demo cookie, copy your database and set `DJANGO_SECRET_KEY` in `.env` to the original secret key. Retain the existing DATABASE_URL for PostgreSQL. Real accounts use separate account-based ownership; legacy browser-owned clothes are not automatically attached to new accounts. Keep the original project backup.

## Artwork

The included logo is from the supplied transparent logo image. The following are user-managed files in `static/images/`; copy the latest versions from the existing project. The UI gracefully uses its background when artwork is absent. No replacement fashion illustrations are generated or included.

- Modern Orange Wardrobe Collection.png
- Urban Orange Fashion Duo.png
- Modern Fashion App Poster.png
- Golden Rimlight Silhouette in Orange Haze.png
- Orange Rim-Lit Hooded Silhouette.png
- reset-password.png (optional)

## AI setup

The existing environment already contains the main libraries if the previous installation steps succeeded. Do not reinstall unnecessarily. Fresh environment:

```powershell
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-ai.txt
python -c "from rembg import new_session; new_session('birefnet-general-lite')"
python -c "import open_clip; open_clip.create_model_and_transforms('hf-hub:Marqo/marqo-fashionCLIP')"
python -m pip check
```

Optional brand OCR: install the compatible PaddlePaddle CPU build and PaddleOCR, then set `WEARLY_ENABLE_OCR=1`. Test inference separately. The app uses a manual review fallback if AI processing fails. Garment photos work better than photos of people wearing clothes. Visual styling uses FashionCLIP and compatibility rules, not a generative try-on model.

## Deployment preparation

Set `.env` based on `.env.example`. Production requires `DJANGO_DEBUG=False`, `WEARLY_DEMO_ENABLED=False`, a strong unique `DJANGO_SECRET_KEY`, explicit `DJANGO_ALLOWED_HOSTS`, HTTPS and configured SMTP for password recovery. Set `DATABASE_URL` to a persistent PostgreSQL database for multi-user deployment. Never commit `.env`. If using a trusted TLS reverse proxy that strips untrusted forwarded headers, set `DJANGO_TRUST_PROXY_SSL=True`. Configure the proxy for upload sizes of at least 12 MB and sufficient AI processing time. Do not expose the Gunicorn port directly. Set edge rate limiting for public authentication and expensive AI endpoints; the built-in account throttle is process-local.

For Docker, install Docker, configure `.env`, then run `docker compose up --build -d`. The compose file binds port 8000 to localhost and includes a persistent volume for model caches and the default SQLite database. Use a TLS reverse proxy and PostgreSQL for a public deployment. The AI Docker build is large; use `WITH_AI=0` to test a manual-only deployment. Model files are not bundled. Production memory and inference throughput need measurement; free hosting may not be adequate.

For a standard Linux host, install requirements and run migrations, collectstatic and Gunicorn:

```sh
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py check --deploy
gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 1 --threads 4 --timeout 300
```

## Verification before launch

```powershell
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test apps.clothing
```

Test registration, login, reset email, every navigation tab, real garment upload and AI inference, search, editing, favourites, laundry, calendar, avatar and mobile camera on HTTPS. Run deployment checks with production settings. The PWA has a manifest and a network-only service worker; offline private wardrobe access is deliberately not implemented.

Current limitations: Google/Apple/GitHub sign-in is not connected; controls are disabled. Email verification, live weather, Smart Packing, Shopping Assistant, true 3D/AI virtual try-on, production monitoring, and deployment on an actual host remain outstanding. The avatar is a configurable 2D illustration. Django runtime and browser testing were not available during packaging; this is a consolidated source release with deployment configuration, not a verified production release. Review AI model licenses before commercial use.
