# KARE ULM Lab Server setup (run as Administrator after review)
# No Docker. Local MongoDB + Node.js + API.

param(
  [string]$RepoPath = "C:\KARE-ULM-System",
  [string]$MongoUri = "mongodb://127.0.0.1:27017/unilab_access",
  [int]$ApiPort = 3001
)

Write-Host "KARE ULM setup (review before running in production)"

if (-not (Get-Command node -ErrorAction SilentlyContinue)) { Write-Error "Node.js LTS is required. Install Node.js first."; exit 1 }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { Write-Error "npm is required."; exit 1 }

Set-Location $RepoPath
if (-not (Test-Path ".env")) {
  Copy-Item ".env.example" ".env"
  Write-Host "Created .env from .env.example. Edit JWT_SECRET and MONGODB_URI before production."
}

# Offline-friendly install: prefer npm ci when lockfile is present.
npm ci
npm run build --workspace apps/api

Write-Host "Build complete. Configure Windows Scheduled Task to run: node $RepoPath\apps\api\dist\server.js"
Write-Host "MongoDB URI: $MongoUri"
Write-Host "API port: $ApiPort"
