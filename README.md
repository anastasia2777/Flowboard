# Flowboard

A web-based Kanban board application developed with Django, featuring a
service-oriented architecture, custom authentication, and duplicate form
submission protection.


## Features

- **Multiple Boards** – create, switch, and delete boards.
- **Standard Kanban columns** ("To Do", "In Progress", "Done") and the ability to add custom columns.
- **Asynchronous Task Queue** – offloads heavy operations (sending account activation links and multi-stage password resets) to a background Celery worker pool via RabbitMQ.
- **Brute-Force Protection** – built-in rate-limiting decorator tracking login attempts per minute by user IP address.
- **WIP Resource Limits** – strict entity quotas validated directly at the database level (max 30 boards, 30 columns, and 30 tasks) to prevent data flooding.
- **Automated Test Suite** – covered with isolated `pytest` unit tests for core services and view integration tests using Django's HTTP client.
- **Multi-Container Deployment** – the entire platform is fully containerized and orchestrated via **Docker & Docker Compose** for isolated and instant deployment.
- **Custom User Model** – registration & login with username **or** email.
- **One‑time Form Tokens** – decorator‑based protection against accidental double‑submits.
- **Glassmorphism UI** – translucent cards, smooth animations, and a floating board selector popover.
- **Responsive Feedback** – auto‑dismissing success/error messages with slide‑in animation.


## Tech Stack

- **Backend:** Python 3.12, Django 6.0 (Service Layer pattern)
- **Database:** PostgreSQL 15
- **Task Queue:** Celery 5.3 & RabbitMQ
- **Testing:** Pytest, Pytest-Django
- **Frontend:** Semantic HTML5, Custom CSS3
- **Security:** Django-Ratelimit, TimestampSigner
- **Deployment:** Docker, Docker Compose

## Key Features & Architecture
### 1. Service-Oriented Architecture (SOA)
To keep controllers thin, 100% of the business logic is isolated into a dedicated service layer.
Views only handle HTTP requests, form validation, and redirects.

### 2. Asynchronous Background Tasks
CPU-intensive and I/O operations are offloaded from the main HTTP thread to a distributed Celery worker pool via RabbitMQ:
- **User Activation:** Sending registration confirmation links in the background.
- **Password Reset:** Asynchronous multi-stage password recovery workflow.

### 3. WIP Limits & Resource Protection
Implemented strict Work-In-Progress (WIP) entity limits:
- Maximum 30 boards per user.
- Maximum 30 columns per board.
- Maximum 30 tasks per column.

### 4. Security & Request Control
- **Anti-Brute-Force:** Built-in rate limiting on the login endpoint (max 5 requests per minute per IP) to prevent dictionary attacks.
- **Double-Submit Protection:** Custom decorator-based token tracking to prevent accidental duplicate form submissions.
- **Data Integrity:** Secure token generation using `TimestampSigner` for email verification links.

### 5. Identity Management
- **Custom User Model:** Supports authentication via either username or email.
- **Session Lifecycle Control:** Automatically updates and preserves active user sessions after password or credential changes, preventing sudden force-logouts.

### 6. Modern CSS UI/UX
- **Glassmorphism Theme:** Semi-transparent containers with soft gradients and smooth hover transitions.
- **Toast Notifications:** Built-in lightweight CSS/JS alert messages with auto-dismiss functionality.

### 7. Automated Testing
The application includes a comprehensive test suite to ensure code reliability and prevent regressions:
- **Framework:** Built with `pytest` and `pytest-django` for isolated and fast database testing.
- **Coverage:** Includes unit tests for core services (business logic layer) and view integration tests for authentication and resource access control.

## Screenshots 📸
![Main board with tasks and columns](screenshots/board_view.png)
![Dropdown menu](screenshots/dropdown-menu.png)
![Board selection](screenshots/board_selection.png)
![User Profile](screenshots/profile_view.png)
![Edit Profile](screenshots/profile_edit.png)
![Change Password](screenshots/profile_password.png)
![Sign in page](screenshots/sign in.png)
![Sign up page](screenshots/sign up.png)

## Quick Start

1. **Clone the project** and `cd` into it.
2. **Create a `.env` file** in the project root with your database credentials:
```
   SECRET_KEY=replace-me
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   DB_NAME=flowboard
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_HOST=127.0.0.1
   DB_PORT=5432
```
You can generate a random secret key locally by running:
   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
3. **Build and start the containers**:
   ```bash
   docker compose up --build
   ```
4. Open http://127.0.0.1:8000 in your browser.

