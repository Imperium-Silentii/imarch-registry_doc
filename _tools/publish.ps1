<#
.SYNOPSIS
    Publish a document to the IMARCH VERDICTUM registry.

.DESCRIPTION
    Automates the full pipeline: validate → dry-run → build → cleanup → git.

.PARAMETER Id
    Folder/document ID (e.g. RN-8888-2026-MKT-261011-010358). REQUIRED.

.PARAMETER InnerDocId
    Internal card document ID (e.g. RN-0044-GD-0001). Optional — TODO if omitted.

.PARAMETER RegistryCode
    Verification marker. Optional — TODO if omitted.

.PARAMETER Author
    Default: "IMARCH Studio / Purpurov"

.PARAMETER Status
    Default: "Deposition Verified"

.PARAMETER License
    Default: "IMARCH-LTD-METADATA-RESTRICTED"

.PARAMETER DryRun
    Only validate and dry-run, do not build/push.

.PARAMETER SkipConfirm
    Skip all interactive confirmations (for batch/automation).

.PARAMETER SkipPush
    Do everything except git push (for testing).

.EXAMPLE
    .\_tools\publish.ps1 -Id "RN-8888-2026-MKT-261011-010358"

.EXAMPLE
    .\_tools\publish.ps1 -Id "RN-8888-..." -InnerDocId "RN-0044-GD-0001" -RegistryCode "(8888) • HTTPS IMARCH.LTD • MKT-..."
#>

param(
    [Parameter(Mandatory=$true)]
    [string]$Id,

    [string]$InnerDocId = "TODO_DOC_ID",
    [string]$RegistryCode = "TODO_REGISTRY_CODE",
    [string]$Author = "IMARCH Studio / Purpurov",
    [string]$Status = "Deposition Verified",
    [string]$License = "IMARCH-LTD-METADATA-RESTRICTED",

    [switch]$DryRun,
    [switch]$SkipConfirm,
    [switch]$SkipPush
)

$ErrorActionPreference = "Stop"
$RepoRoot = "C:\Users\user\imarch-registry_doc"
$Script = "_tools\build_registry.py"

function Write-Step { param($num, $total, $msg) Write-Host "[$num/$total] $msg" -ForegroundColor Yellow }
function Write-Ok   { param($msg) Write-Host "  $msg" -ForegroundColor Green }
function Write-Warn { param($msg) Write-Host "  $msg" -ForegroundColor Magenta }
function Write-Err  { param($msg) Write-Host "ERROR: $msg" -ForegroundColor Red }

function Confirm-Or-Exit { param([string]$question)
    if ($SkipConfirm) { return }
    $answer = Read-Host "$question (y/n)"
    if ($answer -ne 'y') {
        Write-Host "Aborted." -ForegroundColor Yellow
        exit 0
    }
}

Set-Location $RepoRoot

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  IMARCH Registry Publisher" -ForegroundColor Cyan
Write-Host "  Document: $Id" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

$docDir = Join-Path $RepoRoot $Id
$basePdf = Join-Path $docDir "$Id.pdf"
$passPdf = Join-Path $docDir "$Id-pass.pdf"
$certPdf = Join-Path $docDir "$Id-certificate.pdf"
$readme  = Join-Path $docDir "README.md"

# ─── [1/8] Folder exists ────────────────────────────────────
Write-Step 1 8 "Checking folder..."
if (-not (Test-Path $docDir)) {
    Write-Err "folder not found: $docDir"
    exit 1
}
Write-Ok "Folder exists"

# ─── [2/8] Required files ───────────────────────────────────
Write-Step 2 8 "Checking required files..."

$missing = @()
foreach ($f in @(
    @{Name="$Id-pass.pdf";         Path=$passPdf},
    @{Name="$Id-certificate.pdf";  Path=$certPdf},
    @{Name="README.md";            Path=$readme}
)) {
    if (-not (Test-Path $f.Path)) { $missing += $f.Name }
}

if ($missing.Count -gt 0) {
    Write-Err "missing files:"
    $missing | ForEach-Object { Write-Host "    - $_" -ForegroundColor Red }
    Write-Host ""
    Write-Host "  Files currently in folder:" -ForegroundColor Yellow
    Get-ChildItem $docDir | ForEach-Object { Write-Host "    $($_.Name)" }
    exit 1
}
Write-Ok "pass, certificate, README present"

# Check for suspicious PDF names
$expected = @("$Id.pdf", "$Id-pass.pdf", "$Id-certificate.pdf")
$suspicious = Get-ChildItem $docDir -Filter "*.pdf" |
    Where-Object { $_.Name -notin $expected } |
    Select-Object -ExpandProperty Name

if ($suspicious) {
    Write-Warn "unexpected PDF names:"
    $suspicious | ForEach-Object { Write-Host "    - $_" -ForegroundColor Magenta }
    Write-Warn "expected: $Id.pdf, $Id-pass.pdf, $Id-certificate.pdf"
    Confirm-Or-Exit "Continue anyway?"
}

# ─── [3/8] Base PDF ─────────────────────────────────────────
Write-Step 3 8 "Checking base PDF..."

if (Test-Path $basePdf) {
    $sizeMB = [math]::Round((Get-Item $basePdf).Length / 1MB, 2)
    Write-Ok "Base PDF present ($sizeMB MB)"
} else {
    Write-Warn "Base PDF not in folder — downloading from R2 for hashing..."
    $readmeContent = Get-Content $readme -Raw -ErrorAction Stop
    $urlMatch = [regex]::Match($readmeContent, 'https?://[^\s\)\]<>"'']+')
    if (-not $urlMatch.Success) {
        Write-Err "no URL in README — cannot download base PDF"
        exit 1
    }
    $r2Url = $urlMatch.Value
    Write-Host "  URL: $r2Url" -ForegroundColor Cyan
    try {
        Invoke-WebRequest -Uri $r2Url -OutFile $basePdf -UseBasicParsing
        Write-Ok "Downloaded"
    } catch {
        Write-Err "download failed: $_"
        exit 1
    }
}

# ─── [4/8] Dry run ──────────────────────────────────────────
Write-Step 4 8 "Dry run..."

& python $Script $Id `
    --doc-id $InnerDocId `
    --registry-code $RegistryCode `
    --author $Author `
    --status $Status `
    --license $License `
    --description "TODO_DESCRIPTION" `
    --annotation "TODO_ANNOTATION" `
    --dry-run

if ($LASTEXITCODE -ne 0) {
    Write-Err "dry-run failed"
    exit 1
}

if ($DryRun) {
    Write-Host ""
    Write-Host "Dry-run only. Exiting." -ForegroundColor Yellow
    exit 0
}

Confirm-Or-Exit "Proceed with actual build?"

# ─── [5/8] Build ────────────────────────────────────────────
Write-Step 5 8 "Building card and README..."

& python $Script $Id `
    --doc-id $InnerDocId `
    --registry-code $RegistryCode `
    --author $Author `
    --status $Status `
    --license $License `
    --description "TODO_DESCRIPTION" `
    --annotation "TODO_ANNOTATION"

if ($LASTEXITCODE -ne 0) {
    Write-Err "build failed"
    exit 1
}
Write-Ok "Card and README built"

# ─── [6/8] Delete base PDF ──────────────────────────────────
Write-Step 6 8 "Removing base PDF from repo folder..."

if (Test-Path $basePdf) {
    try {
        Remove-Item $basePdf -Force -ErrorAction Stop
        Write-Ok "Base PDF removed"
    } catch {
        Write-Warn "could not remove base PDF (file locked?): $_"
        Write-Warn "REMOVE IT MANUALLY before commit!"
        Write-Warn "  Remove-Item '$basePdf'"
        exit 1
    }
} else {
    Write-Ok "Base PDF already removed"
}

# ─── [7/8] Git operations ───────────────────────────────────
Write-Step 7 8 "Git operations..."

# Clean up leftover rebase if any
$gitStatus = git status 2>&1 | Out-String
if ($gitStatus -match "rebase in progress|You are currently rebasing") {
    Write-Warn "leftover rebase detected — aborting..."
    git rebase --abort 2>&1 | Out-Null
}

# Check for uncommitted changes to tracked files
$porcelain = git status --porcelain 2>&1
$trackedDirty = $porcelain | Where-Object { $_ -notmatch "^\?\?" }
if ($trackedDirty) {
    Write-Warn "uncommitted changes to tracked files:"
    $trackedDirty | ForEach-Object { Write-Host "    $_" -ForegroundColor Magenta }
    Write-Warn "commit or stash them before running publish.ps1"
    exit 1
}

# Pull with rebase - auto-answer 'n' to any unlink prompts
Write-Host "  Pulling with rebase..." -ForegroundColor Yellow
$pullAttempt = 0
$pullSucceeded = $false
while ($pullAttempt -lt 3 -and -not $pullSucceeded) {
    $pullAttempt++
    $pullOutput = "n`nn`nn`n" | git pull --rebase origin main 2>&1 | Out-String

    if ($LASTEXITCODE -eq 0) {
        $pullSucceeded = $true
        break
    }

    if ($pullOutput -match "CONFLICT|Fix conflicts") {
        Write-Err "merge conflict in pull — manual resolution required"
        git rebase --abort 2>&1 | Out-Null
        exit 1
    }

    if ($pullOutput -match "Unlink of file.*failed") {
        Write-Warn "file locked during pull (attempt $pullAttempt/3)"
        git rebase --abort 2>&1 | Out-Null
        Start-Sleep -Seconds 3
    } elseif ($pullOutput -match "cannot pull with rebase") {
        Write-Warn "unstaged changes — stashing and retrying"
        git stash push -m "publish.ps1 auto-stash" 2>&1 | Out-Null
        $pullOutput = "n`nn`nn`n" | git pull --rebase origin main 2>&1 | Out-String
        git stash pop 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) { $pullSucceeded = $true; break }
    } else {
        Write-Warn "pull attempt $pullAttempt failed"
        Start-Sleep -Seconds 2
    }
}

if (-not $pullSucceeded) {
    Write-Err "pull failed after 3 attempts"
    Write-Host "  Fix manually: git pull --rebase origin main" -ForegroundColor Yellow
    exit 1
}
Write-Ok "Pull: OK"

git add $Id 2>&1 | Out-Null
Write-Ok "git add: OK"

git commit -m "Add $Id" 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Err "git commit failed"
    exit 1
}
Write-Ok "git commit: OK"

if (-not $SkipPush) {
    Write-Host "  Pushing to origin..." -ForegroundColor Yellow
    git push origin main 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Err "push failed"
        Write-Host "  Try: git pull --rebase origin main ; git push origin main" -ForegroundColor Yellow
        exit 1
    }
    Write-Ok "git push: OK"
} else {
    Write-Warn "git push: SKIPPED (-SkipPush)"
}

# ─── [8/8] Final check ──────────────────────────────────────
Write-Step 8 8 "Final check..."
git log --stat -1

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  DONE" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Card:  _local-cards\$Id.md" -ForegroundColor Cyan
Write-Host "       (copy it manually to archivum — NOT pushed)" -ForegroundColor Yellow
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. notepad _local-cards\$Id.md" -ForegroundColor White
Write-Host "  2. Fill in TODO_DESCRIPTION and TODO_ANNOTATION" -ForegroundColor White
Write-Host "  3. Add errata block if needed (before Reverse Verification)" -ForegroundColor White
Write-Host "  4. Copy card to archivum" -ForegroundColor White
Write-Host ""
