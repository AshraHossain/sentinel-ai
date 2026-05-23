# SentinelAI - Proper Folder Structure Setup

## 📂 **CREATE THIS STRUCTURE**

```
D:\AI_Models\projects\SentinelAI\
│
├── src/                          # All source code
│   ├── __init__.py
│   ├── main.py                   # FastAPI app
│   ├── routes.py                 # Phase 1 routes
│   ├── routes_phase2.py          # Phase 2 routes
│   ├── database.py               # SQLAlchemy models
│   ├── schemas.py                # Pydantic schemas
│   ├── errors.py                 # Custom exceptions
│   ├── auth.py                   # Authentication
│   ├── config.py                 # Settings
│   ├── rate_limiter.py           # Phase 2
│   ├── token_counter.py          # Phase 2
│   ├── metrics_service.py        # Phase 2
│   ├── injection_detector.py     # Phase 3
│   ├── pii_detector.py           # Phase 4
│   ├── policy_engine.py          # Phase 5
│   ├── model_orchestrator.py     # Phase 6
│   └── response_filter.py        # Phase 7
│
├── tests/                        # All tests
│   ├── __init__.py
│   ├── conftest.py               # Pytest fixtures
│   ├── test_main.py              # Phase 1 tests
│   ├── test_phase2_gateway.py    # Phase 2 tests
│   ├── test_phase3_detection.py  # Phase 3 tests
│   ├── test_phase4_pii.py        # Phase 4 tests (optional)
│   └── test_phase5_governance.py # Phase 5 tests (optional)
│
├── database/                     # Database files
│   ├── migrations/
│   │   ├── 001_initial_schema.sql      # Phase 1
│   │   └── 002_phase2_gateway.sql      # Phase 2
│   └── seeds/                    # Seed data
│
├── kubernetes/                   # K8s deployment
│   ├── deployment.yaml
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── secrets.yaml
│   └── ingress.yaml
│
├── docs/                         # Documentation
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── DEPLOYMENT.md
│   ├── RUNBOOKS.md
│   ├── DEVELOPMENT-GUIDE.md
│   ├── SETUP-GITHUB.md
│   ├── QUICK-REFERENCE.md
│   └── README.md
│
├── config/                       # Configuration files
│   ├── .env.example
│   ├── .pre-commit-config.yaml
│   ├── pyproject.toml
│   └── .cursorrules
│
├── infrastructure/               # DevOps files
│   ├── docker-compose.yml
│   ├── Dockerfile
│   ├── Dockerfile.prod
│   └── .dockerignore
│
├── scripts/                      # Utility scripts
│   ├── setup.ps1
│   ├── setup.sh
│   ├── migrate.sh
│   └── deploy.sh
│
├── .github/                      # GitHub config
│   └── workflows/
│       └── ci-cd.yml
│
├── .gitignore
├── LICENSE
└── 📋 STRATEGIC DOCUMENTS (in root or docs/)
    ├── 2026-05-22-IMPLEMENTATION-ROADMAP.md
    ├── 2026-05-22-GITHUB-ISSUES.md
    ├── 2026-05-22-MVP-SCOPE.md
    ├── 2026-05-22-TECH-DECISIONS.md
    ├── 2026-05-22-MILESTONES-DEPENDENCIES.md
    ├── 2026-05-22-PHASE1-INTEGRATION.md
    ├── 2026-05-22-PHASE2-GATEWAY.md
    ├── 2026-05-22-PHASE9-PRODUCTION-READY.md
    └── 2026-05-22-COMPLETE-PROJECT-DELIVERY.md
```

---

## 🚀 **QUICK SETUP (Copy & Paste)**

### **PowerShell Script to Create Structure**

```powershell
# Create all folders
$baseDir = "D:\AI_Models\projects\SentinelAI"

New-Item -ItemType Directory -Path "$baseDir\src" -Force
New-Item -ItemType Directory -Path "$baseDir\tests" -Force
New-Item -ItemType Directory -Path "$baseDir\database\migrations" -Force
New-Item -ItemType Directory -Path "$baseDir\database\seeds" -Force
New-Item -ItemType Directory -Path "$baseDir\kubernetes" -Force
New-Item -ItemType Directory -Path "$baseDir\docs" -Force
New-Item -ItemType Directory -Path "$baseDir\config" -Force
New-Item -ItemType Directory -Path "$baseDir\infrastructure" -Force
New-Item -ItemType Directory -Path "$baseDir\scripts" -Force
New-Item -ItemType Directory -Path "$baseDir\.github\workflows" -Force

# Create __init__.py files
New-Item -ItemType File -Path "$baseDir\src\__init__.py" -Force
New-Item -ItemType File -Path "$baseDir\tests\__init__.py" -Force

Write-Host "✅ Folder structure created!"
```

---

## 📋 **FILE MAPPING (Where Each File Goes)**

### **From outputs folder → to organized structure:**

**Phase 1 Files:**
- `main.py` → `src/`
- `routes.py` → `src/`
- `database.py` → `src/`
- `schemas.py` → `src/`
- `errors.py` → `src/`
- `auth.py` → `src/`
- `config.py` → `src/`
- `conftest.py` → `tests/`
- `test_main.py` → `tests/`
- `001_initial_schema.sql` → `database/migrations/`
- `pyproject.toml` → `config/`
- `.env.example` → `config/`
- `.pre-commit-config.yaml` → `config/`
- `.cursorrules` → `config/`
- `docker-compose.yml` → `infrastructure/`
- `Dockerfile` → `infrastructure/`
- `ci-cd.yml` → `.github/workflows/`

**Phase 2 Files:**
- `rate_limiter.py` → `src/`
- `token_counter.py` → `src/`
- `metrics_service.py` → `src/`
- `routes_phase2.py` → `src/`
- `test_phase2_gateway.py` → `tests/`
- `002_phase2_gateway.sql` → `database/migrations/`

**Phase 3+ Files:**
- `injection_detector.py` → `src/`
- `test_phase3_detection.py` → `tests/`
- `pii_detector.py` → `src/`
- `policy_engine.py` → `src/`
- `model_orchestrator.py` → `src/`
- `response_filter.py` → `src/`

**Documentation Files:**
- `README.md` → `docs/` (from MASTER-DELIVERABLES.md)
- `DEVELOPMENT-GUIDE.md` → `docs/`
- `SETUP-GITHUB.md` → `docs/`
- `QUICK-REFERENCE.md` → `docs/`
- `START-HERE.md` → `docs/`
- `PHASE-1-INTEGRATION.md` → `docs/`
- Strategic docs → `docs/`

**Infrastructure Files:**
- `kubernetes_deployment.yaml` → `kubernetes/`

**Scripts:**
- `setup.ps1` → `scripts/`
- `setup.sh` → `scripts/`

---

## ✅ **POST-SETUP COMMANDS**

```bash
# Navigate to project
cd D:\AI_Models\projects\SentinelAI

# Initialize git
git init
git config user.name "Ash"
git config user.email "ashrafuzzmanhossain@gmail.com"

# Create .gitignore
echo "__pycache__/" > .gitignore
echo ".pytest_cache/" >> .gitignore
echo ".mypy_cache/" >> .gitignore
echo ".coverage" >> .gitignore
echo "venv/" >> .gitignore
echo ".env" >> .gitignore
echo ".DS_Store" >> .gitignore

# Add all files
git add .

# Initial commit
git commit -m "Initial commit: SentinelAI Phases 1-9"

# Add remote
git remote add origin https://github.com/AshraHossain/sentinel-ai.git
git branch -M main
git push -u origin main

# Run tests
docker-compose -f infrastructure/docker-compose.yml up -d
python -m pytest tests/ -v
```

---

## 📊 **RESULT**

After organization:
- ✅ Clean, professional structure
- ✅ Easy to navigate
- ✅ Scalable for team development
- ✅ Industry-standard layout
- ✅ Ready for GitHub

---

## 🎯 **NEXT STEPS**

1. Create folder structure (use PowerShell script above)
2. Copy files to correct locations
3. Run setup commands
4. Verify with `git status`
5. Push to GitHub
6. Start development!

---

This is the proper enterprise-grade project structure. Ready? 🚀
