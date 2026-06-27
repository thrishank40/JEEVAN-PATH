# 🏥 Jeevanpath — Rural Healthcare Logistics Optimization

> **"Path of Life"** — An intelligent logistics platform that optimizes healthcare delivery routes, allocates medical resources, and prioritizes rural villages using graph-based algorithms and real-time severity scoring.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green.svg)

---

## ✨ Features

- **CSV Data Ingestion** — Upload village health datasets with automatic Pandas-powered cleaning and validation
- **Priority Scoring Engine** — Multi-factor scoring: `(Severity × Population × Growth × Vulnerability) / Travel Time × Fairness`
- **Graph-Based Route Optimization** — NetworkX graph construction with Dijkstra's shortest path for multi-clinic routing
- **Resource Allocation** — Constraint-based distribution of doctors, medical kits, and vaccines across villages
- **Interactive Map** — Dual engine: Google Maps (primary) with automatic OpenStreetMap/Leaflet fallback
- **Emergency Override** — Real-time priority rerouting for critical village situations
- **Simulation Dashboard** — KM saved, coverage improvement, response time reduction, cost savings metrics
- **Analytics & Charts** — Travel reduction, fairness distribution, resource allocation visualization (Chart.js)
- **Village Explorer** — Searchable, filterable, sortable data table for all village records
- **Activity Audit Log** — Complete action history for operational compliance
- **CSV Export** — Download optimization results for offline field use

---

## 🛠 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend | Flask 3.0 | Web framework, routing, sessions |
| Database | SQLite 3 | Village data, allocations, activity logs |
| Data Processing | Pandas 2.1 | CSV parsing, cleaning, validation |
| Graph Engine | NetworkX 3.2 | Weighted graph, Dijkstra shortest path |
| Math | NumPy 1.26 | Priority scoring, numerical stability |
| Frontend | Jinja2 + Vanilla JS | Server-rendered templates with AJAX |
| Visualization | Chart.js | Bar, doughnut, stacked charts |
| Maps | Google Maps API + Leaflet | Dual-engine map with automatic fallback |
| Icons | Lucide | Modern SVG icon system |

---

## 🏗 Architecture

```
User → Flask Routes → Core Engines → SQLite → Jinja2 Templates → Browser
                        │
                        ├── Priority Engine (severity × population × growth × vulnerability)
                        ├── Routing Engine (NetworkX graph → Dijkstra optimization)
                        ├── Resource Allocator (constraint-based distribution)
                        └── Data Processor (Pandas CSV pipeline)
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- pip

### Setup

```bash
# Clone the repository
git clone https://github.com/your-username/jeevanpath.git
cd jeevanpath

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Google Maps API key (optional — Leaflet fallback works without it)

# Run the application
python app.py
```

Open **http://localhost:5000** in your browser.

### First Run
1. Register an account
2. Login
3. Upload the sample dataset: `data/sample_villages.csv`
4. Click "Run Optimization" to see routes and metrics
5. Explore villages, analytics, and activity log

---

## 📁 Project Structure

```
jeevanpath/
├── app.py                    # Flask application (routes, config, error handlers)
├── core/
│   ├── models.py             # SQLite schema, DB helpers, activity logging
│   ├── auth.py               # User registration and verification
│   ├── data_processing.py    # CSV → SQLite pipeline (Pandas)
│   ├── routing_engine.py     # Graph construction, Dijkstra optimization
│   ├── priority_engine.py    # Priority scoring, HAEI, emergency detection
│   └── resource_allocation.py# Constraint-based resource distribution
├── templates/
│   ├── base.html             # Base layout with meta, CDN links
│   ├── login.html            # Authentication page
│   ├── register.html         # Registration page
│   ├── dashboard.html        # Main dashboard (6 panels)
│   └── error.html            # Styled error pages (404, 500)
├── static/
│   ├── css/style.css         # Glassmorphism design system
│   └── js/main.js            # Client-side logic, dual map engine
├── data/
│   ├── sample_villages.csv   # Sample dataset (8 villages near Hyderabad)
│   └── users.json            # User credentials (auto-generated)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/upload_csv` | Upload and process village CSV data |
| `GET` | `/api/optimize?clinics=N` | Run route optimization for N clinics |
| `POST` | `/api/emergency_override` | Emergency priority rerouting `{village_id: int}` |
| `GET` | `/api/villages?search=&sort=&min_severity=` | Get villages with filters |
| `GET` | `/api/export` | Download results as CSV |
| `GET` | `/api/activity` | Get recent activity log |

All API endpoints require authentication (session cookie).

---

## 🧮 Key Algorithms

### Priority Scoring
```
Priority = (Severity × Population × Growth Rate × Vulnerable %) / Travel Time × Fairness Multiplier
```
- Fairness multiplier: 1.5x boost for never-visited villages
- Emergency override: villages with severity ≥ 8.0 get immediate rerouting

### Route Optimization
1. Build weighted graph (nodes = villages, edges = distances × risk factors)
2. Assign villages to clinics by priority (round-robin)
3. For each clinic: greedy nearest-neighbor with Dijkstra shortest path
4. Calculate savings vs. naive sequential routing

---

## 🔮 Future Improvements

- PostgreSQL migration for production scalability
- Real-time WebSocket updates for multi-user collaboration
- Predictive outbreak analytics using growth rate trends
- Mobile-responsive field worker app
- bcrypt password hashing for production security

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
