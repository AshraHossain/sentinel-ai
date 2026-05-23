# SentinelAI Setup Script (PowerShell)
# Creates local repo structure and initializes git
#
# Usage:
#   1. Copy all SentinelAI files to D:\AI_Models\projects\SentinelAI
#   2. Run this script: .\setup.ps1
#   3. Follow prompts

Write-Host "================================" -ForegroundColor Cyan
Write-Host "SentinelAI - GitHub Setup" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Configuration
$projectPath = "D:\AI_Models\projects\SentinelAI"
$githubUrl = "https://github.com/AshraHossain/sentinel-ai.git"

# Check if directory exists
if (-not (Test-Path $projectPath)) {
    Write-Host "ERROR: Project directory not found at $projectPath" -ForegroundColor Red
    Write-Host "Please create the directory and copy files first." -ForegroundColor Yellow
    exit 1
}

Write-Host "Project Path: $projectPath" -ForegroundColor Green
Write-Host "GitHub URL: $githubUrl" -ForegroundColor Green
Write-Host ""

# Step 1: Create directory structure
Write-Host "Step 1: Creating directory structure..." -ForegroundColor Cyan

$dirs = @(
    "src",
    ".github/workflows",
    "tests/unit",
    "tests/integration",
    "tests/fixtures",
    "alembic/versions",
    "docs",
    "docker"
)

foreach ($dir in $dirs) {
    $fullPath = Join-Path $projectPath $dir
    if (-not (Test-Path $fullPath)) {
        New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
        Write-Host "  ✓ Created $dir" -ForegroundColor Green
    } else {
        Write-Host "  → Already exists: $dir" -ForegroundColor Yellow
    }
}

Write-Host ""

# Step 2: Create .gitignore
Write-Host "Step 2: Creating .gitignore..." -ForegroundColor Cyan

$gitignorePath = Join-Path $projectPath ".gitignore"
$gitignoreContent = @"
# Python
__pycache__/
*.py[cod]
*`$py.class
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
"@

if (-not (Test-Path $gitignorePath)) {
    Set-Content -Path $gitignorePath -Value $gitignoreContent -Encoding UTF8
    Write-Host "  ✓ Created .gitignore" -ForegroundColor Green
} else {
    Write-Host "  → .gitignore already exists" -ForegroundColor Yellow
}

Write-Host ""

# Step 3: Initialize git
Write-Host "Step 3: Initializing git repository..." -ForegroundColor Cyan

cd $projectPath

# Check if already a git repo
if (Test-Path ".git") {
    Write-Host "  → Already a git repository" -ForegroundColor Yellow
} else {
    git init
    Write-Host "  ✓ Git repository initialized" -ForegroundColor Green
}

# Configure git (local)
Write-Host ""
Write-Host "Step 4: Configuring git..." -ForegroundColor Cyan

$username = git config user.name
$email = git config user.email

if ([string]::IsNullOrEmpty($username)) {
    Write-Host "  Enter your name:" -ForegroundColor Yellow
    $name = Read-Host "  "
    git config user.name "$name"
    Write-Host "  ✓ Name configured: $name" -ForegroundColor Green
} else {
    Write-Host "  ✓ Git user already configured: $username" -ForegroundColor Green
}

if ([string]::IsNullOrEmpty($email)) {
    Write-Host "  Enter your email:" -ForegroundColor Yellow
    $userEmail = Read-Host "  "
    git config user.email "$userEmail"
    Write-Host "  ✓ Email configured: $userEmail" -ForegroundColor Green
} else {
    Write-Host "  ✓ Git email already configured: $email" -ForegroundColor Green
}

Write-Host ""

# Step 5: Check git status
Write-Host "Step 5: Checking files..." -ForegroundColor Cyan
Write-Host ""

$status = git status --short
if ($status) {
    Write-Host "Files ready to commit:" -ForegroundColor Green
    $status | Select-Object -First 20 | ForEach-Object { Write-Host "  $_" -ForegroundColor Green }
    if (($status | Measure-Object).Count -gt 20) {
        Write-Host "  ... and more" -ForegroundColor Yellow
    }
} else {
    Write-Host "No files found. Please copy SentinelAI files to this directory." -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 6: Initial commit
Write-Host "Step 6: Creating initial commit..." -ForegroundColor Cyan

$commits = git log --oneline 2>/dev/null | Measure-Object
if ($commits.Count -eq 0) {
    Write-Host "  Adding files..." -ForegroundColor Yellow
    git add .

    $commitMsg = @"
Initial commit: SentinelAI Phase 1 Foundation

- Strategic planning documents (5)
- Working code scaffold (FastAPI, PostgreSQL, Docker)
- CI/CD pipeline (GitHub Actions)
- Development guides and documentation
- Ready for Phase 1 implementation
"@

    git commit -m $commitMsg
    Write-Host "  ✓ Initial commit created" -ForegroundColor Green
} else {
    Write-Host "  → Repository already has commits" -ForegroundColor Yellow
}

Write-Host ""

# Step 7: Summary
Write-Host "================================" -ForegroundColor Cyan
Write-Host "✓ Setup Complete!" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Create repository on GitHub:" -ForegroundColor White
Write-Host "   https://github.com/AshraHossain/new" -ForegroundColor Cyan
Write-Host ""
Write-Host "2. Set repository name: sentinel-ai" -ForegroundColor White
Write-Host "3. Do NOT initialize with README, .gitignore, or License" -ForegroundColor White
Write-Host "4. Create the repository" -ForegroundColor White
Write-Host ""
Write-Host "5. Run these commands to push:" -ForegroundColor Yellow
Write-Host "   git remote add origin $githubUrl" -ForegroundColor Cyan
Write-Host "   git branch -M main" -ForegroundColor Cyan
Write-Host "   git push -u origin main" -ForegroundColor Cyan
Write-Host ""
Write-Host "Local Repository: $projectPath" -ForegroundColor Green
Write-Host "GitHub: $githubUrl" -ForegroundColor Green
Write-Host ""
Write-Host "Questions? See SETUP-GITHUB.md for detailed instructions." -ForegroundColor Yellow
