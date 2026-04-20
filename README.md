# 🩸 BloodLink Cloud — Blood Bank Management System

A full-featured, Python + Streamlit cloud blood bank management system with AI-powered features.

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the App
```bash
streamlit run app.py
```

---

## 🔑 Demo Login Credentials

| Role    | Username   | Password    |
|---------|------------|-------------|
| Admin   | `admin`    | `admin123`  |
| Donor   | `donor1`   | `donor123`  |
| Patient | `patient1` | `patient123`|

---

## 📁 Project Structure

```
blood_bank/
├── app.py                    # Main Streamlit entry point
├── requirements.txt
├── data/
│   └── bloodbank.db          # SQLite database (auto-created)
├── utils/
│   ├── database.py           # All DB queries and schema
│   ├── auth.py               # Authentication helpers
│   └── ai_utils.py           # AI/ML algorithms
└── modules/
    ├── landing.py            # Login/Register page
    ├── admin.py              # Admin dashboard
    ├── donor.py              # Donor portal
    ├── patient.py            # Patient portal
    ├── inventory.py          # Blood inventory management
    ├── emergency.py          # Emergency request system
    └── analytics.py          # Analytics & ML prediction
```

---

## ✨ Features

### Core Modules
- ✅ **Admin Dashboard** — Full system control, user management, request approval
- ✅ **Donor Module** — Profile, donation recording, eligibility tracking
- ✅ **Patient Module** — Profile, blood requests, booking system
- ✅ **Blood Inventory** — CRUD operations, expiry tracking, storage management
- ✅ **Emergency Requests** — Post urgent needs, real-time donor matching
- ✅ **Analytics Dashboard** — Charts, reports, insights

### 🤖 AI/ML Features
- **AI Donor Matching** — Scores donors using 5 factors: compatibility, availability, recency, distance, experience
- **Blood Demand Prediction** — ML-lite algorithm using Weighted Moving Average + Trend + Seasonality
- **Nearest Donor Search** — Haversine formula for geospatial donor proximity
- **Stock Status Intelligence** — Automatic critical/low/adequate level detection
- **Donor Eligibility Tracking** — 90-day cooldown auto-calculation

### Blood Compatibility
Full compatibility matrix implemented for all 8 blood groups (A+, A-, B+, B-, O+, O-, AB+, AB-)

---

## 🗄️ Database

Uses SQLite (simulates cloud DB). Tables:
- `users` — Authentication and roles
- `donors` — Donor profiles with geolocation
- `patients` — Patient records
- `blood_inventory` — Blood stock with expiry tracking
- `blood_requests` — Patient blood requests
- `emergency_requests` — Urgent blood needs
- `donations` — Donation history
- `demand_history` — Historical data for ML prediction
- `notifications` — System notifications

---

## 🔧 Cloud Deployment

To deploy on **Streamlit Community Cloud**:
1. Push to GitHub
2. Connect at share.streamlit.io
3. Set main file: `app.py`

For production, replace SQLite with PostgreSQL by updating `utils/database.py` connection.

---

## 📊 Tech Stack

| Component | Technology |
|-----------|------------|
| Frontend  | Streamlit  |
| Backend   | Python     |
| Database  | SQLite     |
| ML/AI     | Pure Python (no heavy deps) |
| Charts    | Custom HTML/CSS |

---

*Built with ❤️ for saving lives*
