#!/bin/bash
# SentinelAI Setup Script (Bash)
# Creates local repo structure and initializes git
#
# Usage:
#   1. Copy all SentinelAI files to D:\AI_Models\projects\SentinelAI (or /path/to/SentinelAI)
#   2. Run this script: bash setup.sh
#   3. Follow prompts

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${CYAN}================================${NC}"
echo -e "${CYAN}SentinelAI - GitHub Setup${NC}"
echo -e "${CYAN}================================${NC}"
echo ""

# Configuration
PROJECT_PATH="${1:-.}"
GITHUB_URL="https://github.com/AshraHossain/sentinel-ai.git"

# Check if directory exists
if [ ! -d "$PROJECT_PATH" ]; then
    echo -e "${RED}ERROR: Project directory not found at $PROJECT_PATH${NC}"
    echo -e "${YELLOW}Usage: bash setup.sh /path/to/SentinelAI${NC}"
    exit 1
fi

cd "$PROJECT_PATH"

echo -e "${GREEN}Project Path: $(pwd)${NC}"
echo -e "${GREEN}GitHub URL: $GITHUB_URL${NC}"
echo ""

# Step 1: Create directory structure
echo -e "${CYAN}Step 1: Creating directory structure...${NC}"

DIRS=(
    "src"
    ".github/workflows"
    "tests/unit"
    "tests/integration"
    "tests/fixtures"
    "alembic/versions"
    "docs"
    "docker"
)

for dir in "${DIRS[@]}"; do
    if [ ! -d "$dir" ]; then
        mkdir -p "$dir"
        echo -e "${GREEN}  ✓ Created $dir${NC}"
    else
        echo -e "${YELLOW}  → Already exists: $dir${NC}"
    fi
done

echo ""

# Step 2: Create .gitignore
echo -e "${CYAN}Step 2: Creating .gitignore...${NC}"

if [ ! -f ".gitignore" ]; then
    cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
venv/
ENV/
env/
.venv

# IDE
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store

# Testing
.pytest_cache/
.coverage
htmlcov/
.tox/

# Environment variables
.env
.env.local
.env.*.local

# Database
*.db
*.sqlite
*.sqlite3

# Logs
*.log
logs/

# Docker
.dockerignore

# Poetry
poetry.lock

# OS
Thumbs.db
.DS_Store

# Build artifacts
*.pyc
dist/
build/
EOF
    echo -e "${GREEN}  ✓ Created .gitignore${NC}"
else
    echo -e "${YELLOW}  → .gitignore already exists${NC}"
fi

echo ""

# Step 3: Initialize git
echo -e "${CYAN}Step 3: Initializing git repository...${NC}"

if [ -d ".git" ]; then
    echo -e "${YELLOW}  → Already a git repository${NC}"
else
    git init
    echo -e "${GREEN}  ✓ Git repository initialized${NC}"
fi

echo ""

# Step 4: Configure git
echo -e "${CYAN}Step 4: Configuring git...${NC}"

USERNAME=$(git config user.name || true)
EMAIL=$(git config user.email || true)

if [ -z "$USERNAME" ]; then
    echo -e "${YELLOW}  Enter your name:${NC}"
    read -r USERNAME
    git config user.name "$USERNAME"
    echo -e "${GREEN}  ✓ Name configured: $USERNAME${NC}"
else
    echo -e "${GREEN}  ✓ Git user already configured: $USERNAME${NC}"
fi

if [ -z "$EMAIL" ]; then
    echo -e "${YELLOW}  Enter your email:${NC}"
    read -r EMAIL
    git config user.email "$EMAIL"
    echo -e "${GREEN}  ✓ Email configured: $EMAIL${NC}"
else
    echo -e "${GREEN}  ✓ Git email already configured: $EMAIL${NC}"
fi

echo ""

# Step 5: Check git status
echo -e "${CYAN}Step 5: Checking files...${NC}"
echo ""

STATUS=$(git status --short 2>/dev/null | head -20)
if [ -n "$STATUS" ]; then
    echo -e "${GREEN}Files ready to commit:${NC}"
    echo "$STATUS" | while read -r line; do
        echo -e "${GREEN}  $line${NC}"
    done
else
    echo -e "${RED}No files found. Please copy SentinelAI files to this directory.${NC}"
    exit 1
fi

echo ""

# Step 6: Initial commit
echo -e "${CYAN}Step 6: Creating initial commit...${NC}"

COMMIT_COUNT=$(git log --oneline 2>/dev/null | wc -l || true)
if [ "$COMMIT_COUNT" -eq 0 ]; then
    echo -e "${YELLOW}  Adding files...${NC}"
    git add .

    COMMIT_MSG="Initial commit: SentinelAI Phase 1 Foundation

- Strategic planning documents (5)
- Working code scaffold (FastAPI, PostgreSQL, Docker)
- CI/CD pipeline (GitHub Actions)
- Development guides and documentation
- Ready for Phase 1 implementation"

    git commit -m "$COMMIT_MSG"
    echo -e "${GREEN}  ✓ Initial commit created${NC}"
else
    echo -e "${YELLOW}  → Repository already has commits${NC}"
fi

echo ""

# Step 7: Summary
echo -e "${CYAN}================================${NC}"
echo -e "${GREEN}✓ Setup Complete!${NC}"
echo -e "${CYAN}================================${NC}"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo -e "${YELLOW}1. Create repository on GitHub:${NC}"
echo -e "   ${CYAN}https://github.com/AshraHossain/new${NC}"
echo ""
echo -e "${YELLOW}2. Set repository name: sentinel-ai${NC}"
echo -e "${YELLOW}3. Do NOT initialize with README, .gitignore, or License${NC}"
echo -e "${YELLOW}4. Create the repository${NC}"
echo ""
echo -e "${YELLOW}5. Run these commands to push:${NC}"
echo -e "   ${CYAN}git remote add origin $GITHUB_URL${NC}"
echo -e "   ${CYAN}git branch -M main${NC}"
echo -e "   ${CYAN}git push -u origin main${NC}"
echo ""
echo -e "${GREEN}Local Repository: $(pwd)${NC}"
echo -e "${GREEN}GitHub: $GITHUB_URL${NC}"
echo ""
echo -e "${YELLOW}Questions? See SETUP-GITHUB.md for detailed instructions.${NC}"
