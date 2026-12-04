
<div align="center">

<img src="static/branding/icon-192.png" width="100" alt="Wearly Logo"/>

# Wearly

### Wear smarter. Every day.

<img src="https://readme-typing-svg.demolab.com?font=Plus+Jakarta+Sans&weight=600&size=20&pause=1000&color=F24A08&center=true&vCenter=true&width=500&lines=Your+Digital+Wardrobe;Intelligent+Outfit+Planning;Your+Personal+Styling+Companion" alt="Wearly Animated Heading"/>

A mobile-first digital wardrobe and intelligent outfit planner powered by Python, Django and computer vision.

[![Live Preview](https://img.shields.io/badge/Live_Preview-Explore_Wearly-F24A08?style=for-the-badge&logo=vercel&logoColor=white)](https://wearly-v1.vercel.app/)

![Status](https://img.shields.io/badge/Status-In_Active_Development-orange?style=flat-square)
![Version](https://img.shields.io/badge/Version-1.0_Preview-F24A08?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Mobile_%26_Desktop-222222?style=flat-square)

<br/>

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge&logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![PWA](https://img.shields.io/badge/PWA-F24A08?style=for-the-badge&logo=pwa&logoColor=white)

[Overview](#overview) · [Features](#features) · [Technology](#technology-stack) · [Installation](#getting-started) · [Developer](#developer)

</div>

---

## Overview

**Wearly** is a Python-first full-stack application designed to simplify everyday fashion decisions.

It allows users to digitally organize their wardrobe, discover outfit combinations, schedule looks, track clothing usage and personalize their experience through an animated character.

Built with a mobile-first approach, Wearly combines modern web development, database management, computer vision and intelligent recommendation techniques.

## Live Preview

<div align="center">

[![Open Wearly](https://img.shields.io/badge/Launch_Application-F24A08?style=for-the-badge&logo=googlechrome&logoColor=white)](https://wearly-v1.vercel.app/)

**https://wearly-v1.vercel.app/**

Available on mobile and desktop browsers.

</div>

> **Development Notice:** Wearly is currently in active development. Some AI-powered features are limited in the hosted preview, and additional functionality is undergoing testing and refinement.

## Features

| Module | Description |
| :--- | :--- |
| **Home** | Personalized dashboard, wardrobe insights and outfit suggestions. |
| **Smart Clothing Entry** | Mobile camera capture, image uploads and editable clothing details. |
| **Digital Wardrobe** | Clothing management, categories, search, filters and favourites. |
| **Outfit Builder** | Create, customize and save outfit combinations. |
| **Outfit Calendar** | Schedule outfits and track clothing usage. |
| **AI Stylist** | Intelligent recommendations based on wardrobe items and preferences. |
| **Collections** | Organize clothing into personalized collections. |
| **Laundry Tracker** | Manage clothing availability and laundry status. |
| **Personal Character** | Animated, customizable 2D character with appearance settings. |
| **User Accounts** | Registration, authentication and profile management. |
| **Progressive Web App** | Responsive interface and installable application configuration. |

## Artificial Intelligence

Wearly integrates optional computer vision models and Python-based recommendation techniques to assist with clothing management.

| Technology | Purpose |
| :--- | :--- |
| **FashionCLIP** | Visual clothing recognition and similarity analysis. |
| **BiRefNet** | Clothing background removal. |
| **Rembg** | AI-assisted image segmentation. |
| **PyTorch** | Machine learning model execution. |
| **ONNX Runtime** | Background removal model inference. |
| **OpenCLIP** | Image and text feature extraction. |
| **Pillow** | Image processing and colour analysis. |
| **PaddleOCR** | Optional clothing label recognition. |

FashionCLIP and BiRefNet have been initialized successfully in the local development environment. Further inference accuracy testing is ongoing.

The hosted preview uses lightweight functionality and rule-based recommendations where local AI models are unavailable.

## Technology Stack

### Frontend

![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black)

### Backend

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=flat-square&logo=django&logoColor=white)
![Django ORM](https://img.shields.io/badge/Django_ORM-092E20?style=flat-square)

### Database

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Neon](https://img.shields.io/badge/Neon-00E599?style=flat-square&logo=neon&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)

### AI & Computer Vision

![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging_Face-FFD21E?style=flat-square&logo=huggingface&logoColor=black)
![ONNX](https://img.shields.io/badge/ONNX-005CED?style=flat-square&logo=onnx&logoColor=white)

### Development & Deployment

![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-000000?style=flat-square&logo=vercel&logoColor=white)

## System Architecture

```mermaid
flowchart TD
    A[Mobile & Desktop PWA] --> B[Django Application]
    B --> C[Authentication]
    B --> D[Wardrobe Management]
    B --> E[Outfit Recommendation Engine]
    B --> F[Profile & Character]
    D --> G[(PostgreSQL / SQLite)]
    C --> G
    E --> G
    F --> G
    D --> H[Optional AI Processing]
    H --> I[FashionCLIP]
    H --> J[BiRefNet]
    H --> K[Image Processing]

    style A fill:#F24A08,stroke:#F24A08,color:#ffffff
    style B fill:#F24A08,stroke:#F24A08,color:#ffffff
    style G fill:#4169E1,stroke:#4169E1,color:#ffffff
    style H fill:#F24A08,stroke:#F24A08,color:#ffffff
```

## Project Structure

```text
wearly/
│
├── apps/
│   └── clothing/          # Core application and AI services
├── config/                # Django configuration and routing
├── static/                # Styles, scripts, branding and images
├── templates/             # Application interfaces
│
├── requirements.txt       # Core dependencies
├── requirements-ai.txt    # Optional AI dependencies
├── requirements-ocr.txt   # Optional OCR dependencies
├── manage.py              # Django management
├── Dockerfile             # Container configuration
├── compose.yaml            # Docker Compose
├── .env.example           # Environment configuration template
├── .gitignore
└── README.md
```

## Getting Started

<details>
<summary><b>Local installation</b></summary>

<br/>

### 1. Clone the repository

```bash
git clone https://github.com/farshadfazeen/wearly.git
cd wearly
```

### 2. Create a virtual environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize the database

```bash
python manage.py migrate
```

### 5. Run the application

```bash
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser.

SQLite is used by default for local development. PostgreSQL can be configured through the `DATABASE_URL` environment variable.

</details>

<details>
<summary><b>Optional AI setup</b></summary>

<br/>

Install the CPU version of PyTorch:

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

Install the additional AI dependencies:

```bash
pip install -r requirements-ai.txt
```

Initialize the background removal model:

```bash
python -c "from rembg import new_session; new_session('birefnet-general-lite'); print('BiRefNet ready')"
```

Initialize FashionCLIP:

```bash
python -c "import open_clip; open_clip.create_model_and_transforms('hf-hub:Marqo/marqo-fashionCLIP'); print('FashionCLIP ready')"
```

AI models require additional downloads, processing power and memory.

</details>

<details>
<summary><b>Testing and verification</b></summary>

<br/>

```bash
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test apps.clothing
```

The initial application release passed all 32 automated tests locally.

Further testing of recent updates, AI inference, mobile camera functionality and production deployment is ongoing.

</details>

## Deployment

| Service | Platform |
| :--- | :--- |
| Source Control | GitHub |
| Web Hosting | Vercel |
| Cloud Database | Neon PostgreSQL |
| Local Database | SQLite |
| Container Support | Docker |

The public application is a lightweight portfolio preview. Full AI processing currently requires a suitable local or dedicated hosting environment.

Private environment variables must be configured separately and should never be committed to GitHub.

## Development Roadmap

- [x] Responsive mobile-first interface
- [x] Django backend and authentication
- [x] Digital wardrobe management
- [x] Outfit builder and calendar
- [x] Clothing collections and laundry tracking
- [x] Customizable animated character
- [x] PostgreSQL database integration
- [x] GitHub and Vercel deployment
- [ ] Improve AI recognition accuracy
- [ ] Full cloud AI integration
- [ ] Social authentication
- [ ] Live weather-based recommendations
- [ ] Smart packing and shopping assistance
- [ ] Final performance and production testing

## Developer

<div align="center">

### Farshad Fazeen

**Software Developer | Full-Stack Development | Data Science**

Passionate about building modern, practical and intelligent software solutions.

[![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/farshadfazeen)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/mfarshad07/)
[![Portfolio](https://img.shields.io/badge/Portfolio-F24A08?style=for-the-badge&logo=vercel&logoColor=white)](https://farshad-portfolio7.vercel.app/)

</div>

---

<div align="center">

<img src="static/branding/icon-192.png" width="45" alt="Wearly"/>

**Wearly**

Wear smarter. Every day.

<sub>Built with Python. Designed for everyday style.</sub>

<br/>

![Status](https://img.shields.io/badge/Continuously_Improving-F24A08?style=flat-square)

</div>


<div align="center">
  <sub>Built with Python. Designed for everyday style.</sub>
</div>
