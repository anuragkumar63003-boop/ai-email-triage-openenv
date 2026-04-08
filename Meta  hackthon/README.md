# 📧 Email Triage Environment

> **Developed by: Anurag Kumar**

An AI-powered, OpenEnv-compliant email triage environment where agents classify emails and generate context-aware replies. Built with FastAPI, Pydantic, and a modern HTML/CSS/JS frontend.

---

## 🎯 Overview

This environment simulates a real-world email inbox where an AI agent must:
- **Detect spam** (binary classification)
- **Categorize emails** into spam, important, or normal (multi-class)
- **Generate replies** to emails (natural language generation)

Each task provides continuous reward feedback, enabling agents to learn and improve over time.

## 🏗️ Architecture

```
├── openenv.yaml           # OpenEnv metadata
├── requirements.txt       # Python dependencies
├── Dockerfile             # Container deployment
├── data/
│   └── emails.json        # Email dataset (18 realistic emails)
├── env/
│   ├── schemas.py         # Pydantic models (Observation, Action, Reward)
│   ├── email_env.py       # EmailEnv class (reset, step, state)
│   ├── tasks.py           # Task definitions & grading functions
│   └── rewards.py         # Reward computation
├── api/
│   └── main.py            # FastAPI REST API
├── baseline/
│   └── run_baseline.py    # Baseline inference script
└── frontend/
    ├── index.html          # Main triage UI
    ├── admin.html          # Admin panel
    ├── css/styles.css      # Design system
    └── js/
        ├── app.js          # Main UI logic
        └── admin.js        # Admin panel logic
```

## 📐 OpenEnv Specification

### Observation Space

| Field     | Type   | Description              |
|-----------|--------|--------------------------|
| id        | string | Unique email identifier  |
| sender    | string | Sender email address     |
| subject   | string | Email subject line       |
| body      | string | Email body content       |
| timestamp | string | ISO-8601 timestamp       |
| metadata  | object | Priority and other info  |

### Action Space

| Task          | Action Type | Values                                  |
|---------------|-------------|-----------------------------------------|
| Easy (Spam)   | classify    | `spam`, `not_spam`                      |
| Medium (Cat.) | classify    | `spam`, `important`, `normal`           |
| Hard (Reply)  | reply       | Free-text reply string                  |

### Reward Function

| Outcome              | Reward |
|----------------------|--------|
| Correct action       | +1.0   |
| Incorrect action     | -0.5   |
| Invalid action       | -0.25  |
| Repeated action      | -0.25  |

## 🧩 Tasks

### 1. Spam Detection (Easy)
- **Goal**: Binary classification – spam or not spam
- **Grading**: Exact match → 1.0 or 0.0
- **Labels**: `spam`, `not_spam`

### 2. Email Categorization (Medium)
- **Goal**: Multi-class classification
- **Grading**: Exact match → 1.0, partial credit (correct spam/not-spam) → 0.5
- **Labels**: `spam`, `important`, `normal`

### 3. Reply Generation (Hard)
- **Goal**: Generate short, context-aware replies
- **Grading**: Heuristic rubric (length, keyword overlap, politeness, relevance)
- **Score Range**: 0.0 – 1.0

## 🚀 Setup & Usage

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn api.main:app --reload --port 8000

# Open in browser
# Main UI:    http://localhost:8000
# Admin:      http://localhost:8000/admin.html
```

### Docker

```bash
# Build
docker build -t email-triage-env .

# Run
docker run -p 8000:8000 email-triage-env
```

### Baseline Inference

```bash
# With Hugging Face API
export HF_TOKEN=your_token_here
python baseline/run_baseline.py

# Without API (uses rule-based fallback)
python baseline/run_baseline.py
```

## 📊 Baseline Performance (Rule-Based)

| Task                           | Difficulty | Reward |
|--------------------------------|------------|--------|
| Spam Detection (Binary)        | Easy       | ~18.00 |
| Email Categorization           | Medium     | ~13.00 |
| Reply Generation               | Hard       | ~5.00  |

*Scores based on 18-email dataset with rule-based agent.*

## 🌐 API Endpoints

### Environment
- `POST /env/reset` – Reset environment (body: `{"task": "easy|medium|hard"}`)
- `POST /env/step` – Submit action
- `GET /env/state` – Get current state

### Admin
- `GET /admin/emails` – List all emails
- `POST /admin/emails` – Add email
- `PUT /admin/emails/{id}` – Update email
- `DELETE /admin/emails/{id}` – Delete email
- `GET /admin/logs` – View performance logs
- `GET /admin/tasks` – View task configuration

## 🖥️ Frontend

- **Triage UI**: Select task difficulty, view emails, classify or write replies, get real-time reward feedback
- **Admin Panel**: CRUD operations on email dataset, view agent performance logs, browse task configurations

## 📦 Deployment

Tagged for [Hugging Face Spaces](https://huggingface.co/spaces) with `openenv` tag. Deploy using the included Dockerfile.

## 📄 License

MIT
