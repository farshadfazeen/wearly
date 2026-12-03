<div align="center">
  <img src="static/branding/icon-192.png" alt="Wearly logo" width="96" />
  <h1>Wearly</h1>
  <h3>Wear smarter. Every day.</h3>
  <p>A Python-first digital wardrobe, intelligent outfit planner and personal styling companion.</p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge&logo=django&logoColor=white" alt="Django" />
    <img src="https://img.shields.io/badge/PWA-Mobile_First-F24A08?style=for-the-badge" alt="PWA" />
    <img src="https://img.shields.io/badge/PostgreSQL-Supported-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  </p>
  <p><img src="https://img.shields.io/badge/Initial_release-32_tests_passed-238636?style=flat-square" alt="Initial release: 32 automated tests passed locally" /> <img src="https://img.shields.io/badge/Release-Portfolio_Preview-F24A08?style=flat-square" alt="Portfolio preview" /></p>
  <p><a href="https://github.com/farshadfazeen/wearly">Repository</a> · <a href="#getting-started">Getting Started</a> · <a href="#deployment">Deployment</a></p>
</div>

## Overview

Wearly helps users organize the clothes they own, discover outfit combinations, plan what to wear, and track clothing usage. It combines a mobile-first interface with a Python/Django backend and optional local computer vision models.

## Features

| Module | Capabilities |
| --- | --- |
| Home | Daily outfit, wardrobe insights, suggested looks and upcoming plans |
| Add Clothing | Mobile camera, desktop uploads, image preview and editable garment details |
| Wardrobe | Search, filters, sorting, favourites, collections, laundry and dated wear records |
| Outfits | Outfit builder, saved looks, calendar scheduling and recommendation engine |
| Profile | Animated customizable illustrated avatar, favourites and preferences |
| Accounts | Registration, login, logout and password reset (email configuration required) |
| PWA | Responsive layouts, manifest, service worker and installable-app configuration |

## Intelligent image processing

| Technology | Role |
| --- | --- |
| Rembg / BiRefNet | Background removal and garment cutouts |
| Marqo FashionCLIP / OpenCLIP | Optional visual garment recognition and outfit ranking |
| Pillow | Image validation, resizing, centering, sharpening and colour analysis |
| PaddleOCR | Optional brand-label recognition |
| Python recommendation engine | Clothing compatibility, preferences, occasion and weather selection |

The core application is usable without model downloads. Manual garment details and metadata-based outfit recommendations provide fallbacks. FashionCLIP weights must be downloaded separately; their successful initialization has not yet been verified. OCR is optional and disabled by default. The animated 2D character is independent of wardrobe items and is not a virtual try-on.

## Architecture

```mermaid
graph TD
    A[Mobile PWA / Desktop Browser] --> B[Django Views and Templates]
    B --> C[Account and Wardrobe Services]
    C --> D[(SQLite / PostgreSQL)]
    B --> E[Optional AI Processing]
    E --> F[BiRefNet / FashionCLIP / OCR]
    C --> G[Outfit Recommendation Engine]
```

## Technology stack

**Backend:** Python 3.12, Django 5.2, Django ORM, Django authentication  
**Frontend:** HTML, CSS, JavaScript, responsive PWA  
**Database:** SQLite for local development, PostgreSQL for hosted deployments  
**AI:** Rembg, ONNX Runtime, OpenCLIP, PyTorch, optional PaddleOCR  
**Deployment:** Gunicorn, WhiteNoise, Docker, environment-based configuration  
**Quality:** Django automated tests, database migrations, Git

## Project structure

```text
wearly/
├── apps/clothing/       # Models, views, AI, recommendations and tests
├── config/              # Settings, routes, accounts and PWA
├── static/              # Branding, CSS, JavaScript and artwork
├── templates/           # Onboarding, accounts and application pages
├── requirements.txt     # Core dependencies
├── requirements-ai.txt  # Optional local AI dependencies
├── requirements-ocr.txt # Optional OCR dependencies
├── manage.py
├── Dockerfile
├── compose.yaml
└── .env.example
```

## Getting started

Windows PowerShell, Python 3.12:

```powershell
git clone https://github.com/farshadfazeen/wearly.git
cd wearly
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py runserver
```

Open `http://127.0.0.1:8000/` and register a local account. SQLite is created automatically after migrations. Use a unique password for any real account.

### Optional local AI

```powershell
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-ai.txt
python -c "from rembg import new_session; new_session('birefnet-general-lite'); print('BiRefNet ready')"
python -c "import open_clip; open_clip.create_model_and_transforms('hf-hub:Marqo/marqo-fashionCLIP'); print('FashionCLIP ready')"
```

Model downloads require network access and sufficient disk space and RAM. For optional OCR, install `requirements-ocr.txt` according to PaddlePaddle platform requirements and set `WEARLY_ENABLE_OCR=1` only after verifying the model.

### Tests

```powershell
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test apps.clothing
```

The initial local release passed all 32 automated tests on December 3, 2026. The independent avatar update modifies and adds tests that must be rerun locally. Real-device camera, model inference, hosted behavior and complete manual testing remain to be verified.

## Deployment

A lightweight portfolio preview can use Vercel's Django runtime and an external PostgreSQL database. Deploy the core `requirements.txt` only. Local model inference is not enabled in that preview; use manual clothing entry and metadata-based recommendations. Vercel function request and response limits also apply to images.

For the full AI version, use the included Docker configuration on a host with adequate CPU, memory and model storage, and provision a persistent PostgreSQL database. Review model licensing before commercial use.

Production environment variables:

| Variable | Purpose |
| --- | --- |
| `DJANGO_DEBUG` | Set to `False` |
| `DJANGO_SECRET_KEY` | Unique private signing key |
| `DJANGO_ALLOWED_HOSTS` | Explicit deployment hostname(s) |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | HTTPS deployment origin(s) |
| `DJANGO_TRUST_PROXY_SSL` | Set only behind a trusted HTTPS proxy |
| `WEARLY_DEMO_ENABLED` | Set to `False` |
| `DATABASE_URL` | Private PostgreSQL connection URL |
| `DJANGO_EMAIL_BACKEND`, `EMAIL_*` | Configure a real email provider before enabling password recovery |

Run database migrations against the hosted database before using the hosted app. Never commit database credentials, signing keys, local database files, personal uploads or model caches. The initial hosted release still requires verification.

## Roadmap

- Complete FashionCLIP and OCR inference testing.
- Add live weather, smart packing and shopping assistance.
- Connect Google, Apple and GitHub sign-in.
- Improve character artwork and animation.
- Validate real-device PWA installation, performance and production security.

## Author

**Farshad Fazeen**  
[GitHub](https://github.com/farshadfazeen) · [LinkedIn](https://www.linkedin.com/in/mfarshad07/) · [Portfolio](https://farshad-portfolio7.vercel.app/)

<div align="center"><sub>Built with Python. Designed for everyday style.</sub></div>
