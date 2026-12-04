<div align="center">
  <img src="static/branding/icon-192.png" width="100" alt="Wearly logo" />
  <h1>Wearly</h1>
  <h3>Wear smarter. Every day.</h3>
  <p>A smart digital wardrobe, outfit planner and personal styling companion.</p>
  <p>
    <img src="https://img.shields.io/badge/Status-In_Development-F24A08?style=for-the-badge" alt="In development" />
    <a href="https://wearly-bice-mu.vercel.app/"><img src="https://img.shields.io/badge/Visit-Online_Preview-000000?style=for-the-badge&logo=vercel&logoColor=white" alt="Online preview" /></a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/Django-5.2-092E20?style=flat-square&logo=django&logoColor=white" alt="Django" />
    <img src="https://img.shields.io/badge/PostgreSQL-Neon-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL" />
    <img src="https://img.shields.io/badge/PWA-Mobile_First-F24A08?style=flat-square&logo=pwa&logoColor=white" alt="PWA" />
    <img src="https://img.shields.io/badge/AI-Computer_Vision-FF6F00?style=flat-square" alt="AI computer vision" />
  </p>
  <p><a href="#features">Features</a> · <a href="#technology-stack">Tech Stack</a> · <a href="#getting-started">Setup</a></p>
</div>

> **In active development:** This is a portfolio preview. Some features and hosted functionality are still being tested. Advanced AI processing is designed for local execution and is not enabled on the lightweight Vercel deployment.

## Overview

Wearly makes it easier to organize clothing, discover outfit combinations and plan what to wear. Built with Python and Django, it combines a mobile-first Progressive Web App with optional computer vision and personalized styling recommendations.

## Features

| Module | What it does |
| --- | --- |
| Home | Daily outfit, wardrobe insights and suggested looks |
| Wardrobe | Organize clothing, search, filter, manage favourites, collections and laundry |
| Add Clothing | Camera capture or image upload, editable garment details and optional AI suggestions |
| Outfits | Build and save looks, plan outfits on a calendar and get styling recommendations |
| Profile | Customizable animated 2D character, avatar and personal preferences |
| Accounts | Registration, login, logout and password reset with email configuration |
| PWA | Mobile-first interface with installable-app configuration and desktop support |

## AI & computer vision

| Technology | Purpose |
| --- | --- |
| Rembg + BiRefNet | Garment background removal |
| Marqo FashionCLIP + OpenCLIP | Visual clothing classification and outfit ranking |
| Pillow | Image processing and colour detection |
| PaddleOCR | Optional brand-label recognition |
| Python recommendation engine | Metadata-based outfit matching and styling preferences |

BiRefNet and FashionCLIP have been initialized locally. Real-image inference and accuracy still require testing. OCR is optional and disabled by default. Manual garment entry and rule-based recommendations are available without heavy AI models. The animated character is independent of clothing images; virtual try-on is not included.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Backend | Python, Django, Django ORM, Django authentication |
| Frontend | HTML, CSS, JavaScript, responsive PWA |
| Database | SQLite (local), PostgreSQL (Neon) |
| AI | PyTorch, OpenCLIP, ONNX Runtime, Rembg, Pillow, optional PaddleOCR |
| Deployment | Vercel, WhiteNoise, Gunicorn, Docker |
| Development | Git, GitHub, Django automated tests |

```mermaid
flowchart LR
    A[Mobile / Desktop] --> B[Django application]
    B --> C[(SQLite / PostgreSQL)]
    B --> D[Recommendation engine]
    B -. Optional local AI .-> E[Computer vision]
```

## Getting started

**Requirements:** Python 3.12 and Git. Run in Windows PowerShell:

```powershell
git clone https://github.com/farshadfazeen/wearly.git
cd wearly
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) and register an account. SQLite is used by default.

<details>
<summary><b>Enable optional local AI</b></summary>

```powershell
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-ai.txt
python -c "from rembg import new_session; new_session('birefnet-general-lite'); print('BiRefNet ready')"
python -c "import open_clip; open_clip.create_model_and_transforms('hf-hub:Marqo/marqo-fashionCLIP'); print('FashionCLIP ready')"
```

Model downloads require network access, sufficient RAM and disk space. For optional OCR, follow the PaddlePaddle installation requirements, install `requirements-ocr.txt`, and set `WEARLY_ENABLE_OCR=1` only after verifying it works.

</details>

<details>
<summary><b>Project structure</b></summary>

```text
wearly/
├── apps/clothing/        # Wardrobe, outfits, AI, profile and tests
├── config/               # Django settings, routes and accounts
├── static/               # Styles, scripts and branding
├── templates/            # Application screens
├── requirements.txt      # Core dependencies
├── requirements-ai.txt   # Optional computer vision
├── requirements-ocr.txt  # Optional OCR
├── manage.py
├── Dockerfile
├── compose.yaml
└── .env.example
```

</details>

## Deployment & quality

- **Online preview:** Vercel, using core Python dependencies only.
- **Database:** Neon PostgreSQL connection and migrations verified locally. Hosted database connectivity still requires verification.
- **Tests:** Initial release passed 32 automated tests; subsequent profile changes require retesting.
- **Full AI:** Docker configuration is included for a suitable host with sufficient compute resources.

Configure production settings using private environment variables (see `.env.example`). Disable debug and demo access, configure a secure signing key, set the allowed hostname and HTTPS origin, connect PostgreSQL and apply migrations. Configure SMTP for password recovery. Never commit credentials or personal uploads.

## In development

- End-to-end testing, AI accuracy and real-device performance.
- Full AI hosting and production security verification.
- Live weather, smart packing, shopping assistance and social sign-in.

## Author

**Farshad Fazeen**

[GitHub](https://github.com/farshadfazeen) · [LinkedIn](https://www.linkedin.com/in/mfarshad07/) · [Portfolio](https://farshad-portfolio7.vercel.app/)

<div align="center">
  <sub>Built with Python. Designed for everyday style.</sub>
</div>
