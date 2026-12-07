# Trekking Management Application (TMA) - V2

A comprehensive web-based Trekking Management System built for adventure organizations, supporting Role-Based Access Control (RBAC) for **Admin**, **Trek Staff**, and **Users (Trekkers)**, inspired by modern platforms like AllTrails.

---

## 🚀 Tech Stack & Frameworks Used
* **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login
* **Frontend:** Vue.js (via CDN), Bootstrap 5 (for responsive UI styling)
* **Database:** SQLite (created programmatically via SQLAlchemy models)
* **Caching & Background Jobs:** Redis, Celery (for daily reminders, monthly reports, and CSV export)

---

## 📁 Project Structure
```text
trekking_app_v2/
├── app.py                 # Main Flask application & API routes
├── config.py              # Configuration settings (DB, Redis, Mail)
├── models.py              # Database models (User, Trek, Booking)
├── tasks.py               # Celery background jobs & async export
├── celery_worker.py       # Celery worker & beat scheduler entry point
├── requirements.txt       # Python dependencies list
├── api.yaml               # OpenAPI specification file
├── README.md              # Installation & setup guide
├── templates/
│   └── index.html         # Single-page entry point with Vue & Bootstrap CDN
└── static/
    ├── js/                # Vue application scripts
    └── css/               # Custom styling (AllTrails-inspired theme)