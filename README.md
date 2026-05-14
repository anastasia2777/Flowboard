# Flowboard

A web-based Kanban board application developed with Django, featuring a
service-oriented architecture, custom authentication, and duplicate form
submission protection.


## Features

- **Multiple Boards** – create, switch, and delete boards
- **Standard Kanban columns** ("To Do", "In Progress", "Done") and the ability to
  add custom columns.
- **Custom User Model** – registration & login with username **or** email (case‑insensitive)
- **One‑time Form Tokens** – decorator‑based protection against accidental double‑submits
- **Glassmorphism UI** – translucent cards, smooth animations, and a floating board selector popover
- **Responsive Feedback** – auto‑dismissing success/error messages with slide‑in animation


## Screenshots 📸
![Main board with tasks and columns](screenshots/board_1.png)
![Alternate board color theme](screenshots/board_2.png)
![Board selection popover](screenshots/board_menu.png)
![Sign in page](screenshots/sign in.png)
![Sign up page](screenshots/sign up.png)


## Tech Stack

- Python 3.12+
- Django 6.0
- SQLite
- python-dotenv
- django-widget-tweaks
- Docker & Docker Compose

## Quick Start

1. **Clone the project** and `cd` into it.
2. **Create and activate a virtual environment** (Python 3.11+).
3. **Install dependencies**:  
   `pip install -r requirements.txt`
4. **Create a `.env` file** in the project root with these values:
```
   SECRET_KEY=replace-me
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
```
   Generate a secret key by running:
```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
5. Apply migrations: python manage.py migrate
6. Start the server: python manage.py runserver
7. Open http://127.0.0.1:8000.

