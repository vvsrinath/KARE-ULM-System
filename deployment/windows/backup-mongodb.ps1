# KARE ULM - MongoDB backup (run via Task Scheduler)
param(
  [string]$MongoUri = "mongodb://127.0.0.1:27017/unilab_access",
  [string]$BackupRoot = "C:\KARE-ULM-System\backups"
)
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$dest = Join-Path $BackupRoot $stamp
New-Item -ItemType Directory -Force -Path $dest | Out-Null
# Requires MongoDB Database Tools (mongodump) installed.
mongodump --uri="$MongoUri" --out="$dest"
if ($LASTEXITCODE -ne 0) { throw "mongodump failed" }
Write-Host "Backup completed: $dest"
# Optional retention: keep last 14 days
Get-ChildItem $BackupRoot -Directory | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-14) } | Remove-Item -Recurse -Force
