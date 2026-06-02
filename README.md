<div align="center">

# 🚀 DevOps Agent

**A self-hosted CI/CD pipeline automation system built from scratch with Python**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docker.com)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

*Automates the entire software delivery lifecycle — clone, build, test, containerize, and deploy*

---

</div>

## 📋 Overview

DevOps Agent is an intelligent automation system that handles the complete CI/CD workflow. When triggered via webhook or manual input, it automatically:

- Clones the target repository
- Detects the project type (Node.js / Python)
- Installs dependencies with fault recovery
- Runs tests
- Builds Docker images
- Deploys containers

> Built to demonstrate real-world DevOps engineering: **queue-worker architecture**, **fault recovery**, **live monitoring**, and **container orchestration**.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     DevOps Agent                        │
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  │
│  │ Webhook  │─▶│  Queue   │─▶│  Worker  │─▶│ Docker │  │
│  │ Trigger  │  │  (JSON)  │  │  (Polls) │  │ Deploy │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘  │
│       │                           │                     │
│       ▼                           ▼                     │
│  ┌──────────┐            ┌──────────────┐               │
│  │Dashboard │◀───────────│   Pipeline   │               │
│  │  (Live)  │            │  Execution   │               │
│  └──────────┘            │              │               │
│                          │  1. Clone    │               │
│                          │  2. Install  │               │
│                          │  3. Test     │               │
│                          │  4. Build    │               │
│                          │  5. Docker   │               │
│                          │  6. Deploy   │               │
│                          └──────────────┘               │
└─────────────────────────────────────────────────────────┘
```

---

## ✨ Features

- 🔗 **Webhook Receiver** — Accepts GitHub webhook payloads to auto-trigger pipelines
- 📋 **Queue-Worker System** — Decoupled job queue with filesystem-based persistence
- 🔄 **Multi-Step Pipeline** — Clone → Install → Test → Build → Docker Build → Deploy
- 🐳 **Docker Deployment** — Automatically builds images and runs containers
- 📊 **Live Dashboard** — Real-time pipeline monitoring with status, logs, and stats
- 📝 **Live Logs** — Stream pipeline execution logs via WebSocket
- 🔁 **Pipeline Re-run** — One-click re-run for any pipeline from the dashboard
- 🛡️ **Fault Recovery** — Auto-retry with clean install, force install, and rollback
- 🕐 **Pipeline History** — SQLite-backed history with filterable records
- 🔍 **Project Auto-Detection** — Detects Node.js vs Python projects automatically
- 📧 **Email Notifications** — Optional email alerts on pipeline completion
- ⚙️ **Custom Pipelines** — Supports `pipeline.yml` for custom step definitions

---

## 📂 Project Structure

```
devops-agent/
├── main.py                 # FastAPI server (all routes & API endpoints)
├── server.py               # Lightweight server (webhook trigger only)
├── worker.py               # Background worker (polls queue & runs pipelines)
├── database.py             # SQLite database setup & operations
├── notify.py               # Email notification service
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
├── .gitignore              # Git ignore rules
├── LICENSE                 # MIT License
├── README.md               # This file
│
├── pipeline/               # Pipeline execution engine
│   ├── __init__.py
│   ├── pipeline.py         # Main pipeline orchestrator (7-step execution)
│   ├── steps.py            # Command runner & project type detection
│   └── recovery.py         # Fault recovery (clean install, rollback)
│
├── utils/                  # Utility modules
│   └── logger.py           # In-memory log buffer
│
├── templates/              # Frontend templates
│   ├── dashboard.html      # Full command center UI
│   └── webhook.html        # Pipeline trigger interface
│
├── logs/                   # Pipeline execution logs (gitignored)
├── queue/                  # Pending pipeline jobs (gitignored)
├── repos/                  # Cloned repositories (gitignored)
└── status/                 # Pipeline status files (gitignored)
```

---

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, Uvicorn
- **Frontend:** HTML, CSS, JavaScript (vanilla)
- **Database:** SQLite
- **Containerization:** Docker
- **Template Engine:** Jinja2
- **Real-time:** WebSocket

---

## ⚡ Quick Start

### Prerequisites

- Python 3.10+
- Docker installed and running
- Git

### 1. Clone the repository

```bash
git clone https://github.com/rajeshrys/devops-agent-.git
cd devops-agent-
```

### 2. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate       # Linux/Mac
# venv\Scripts\activate        # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables (optional)

```bash
cp .env.example .env
# Edit .env with your email credentials for notifications
```

### 5. Initialize the database

```bash
python -c "from database import init_db; init_db()"
```

### 6. Start the server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 7. Start the worker (separate terminal)

```bash
python worker.py
```

### 8. Open the dashboard

Visit: [http://localhost:8000/dashboard](http://localhost:8000/dashboard)

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|:------:|:---------|:------------|
| `GET` | `/` | Health check |
| `GET` | `/dashboard` | Pipeline command center |
| `GET` | `/webhook` | Pipeline trigger UI |
| `POST` | `/webhook` | GitHub webhook receiver |
| `POST` | `/run-pipeline?repo_url=...` | Manual pipeline trigger |
| `GET` | `/api/pipelines` | Pipeline data (JSON API) |
| `GET` | `/pipelines` | Pipeline list (HTML) |
| `GET` | `/history` | Pipeline history (HTML) |
| `GET` | `/logs/{file}` | View pipeline log |
| `GET` | `/live/{pipeline_id}` | Live log viewer |
| `GET` | `/rerun/{pipeline_id}` | Re-run a pipeline |
| `GET` | `/containers` | Docker container status |
| `WS` | `/ws/logs` | WebSocket live log stream |

---

## 🔄 Pipeline Execution Flow

```
 1. TRIGGER        →  Webhook received or manual trigger via UI
 2. QUEUE          →  Job written to queue/ directory as JSON
 3. WORKER PICKUP  →  Worker detects new job file
 4. CLONE          →  Git clone repository
 5. DETECT TYPE    →  Auto-detect Node.js or Python
 6. INSTALL        →  npm install / pip install
 7. TEST           →  pytest / npm test
 8. BUILD          →  npm run build (if applicable)
 9. DOCKER BUILD   →  Build Docker image from Dockerfile
10. DEPLOY         →  Remove old container, run new one
11. STATUS UPDATE  →  Write SUCCESS/FAILED to status file + DB
```

### Custom Pipelines

Add a `pipeline.yml` to your repository root:

```yaml
steps:
  - name: Lint
    run: npm run lint

  - name: Test
    run: npm test

  - name: Build
    run: npm run build
    allow_failure: false
```

---

## 🛡️ Fault Recovery

The system includes automatic fault recovery:

| Recovery Step | When Triggered |
|:-------------|:---------------|
| **Clean Install** | Dependency install fails → removes `node_modules`/`venv`, retries fresh |
| **Force Install** | Clean install fails → uses `--legacy-peer-deps` or `--no-deps` |
| **Clone Retry** | Git clone fails → removes partial clone directory, retries |
| **Rollback** | Pipeline fails → removes generated folders to clean state |

---

## 🖥️ Dashboard

The dashboard provides a real-time command center with:

- **System Overview** — Total pipelines, running, failed, active containers
- **Pipeline Table** — Filterable list with status, duration, and actions
- **Live Logs** — Click any pipeline to stream its execution logs
- **Container Monitor** — View all running Docker containers
- **Pipeline History** — SQLite-backed historical records
- **Auto-Refresh** — Dashboard updates every 10 seconds

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/new-feature`
3. Commit your changes: `git commit -m "Add new feature"`
4. Push to the branch: `git push origin feature/new-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

<div align="center">

### 👤 Author

**Rajesh** — [GitHub](https://github.com/rajeshrys)

⭐ *If you found this project useful, please consider giving it a star!*

</div>
