param(
  [string]$ServerUrl = "https://lab-server.local:3001",
  [string]$LabId = "LAB-01",
  [string]$ComputerId = "PC-01",
  [string]$DeviceToken = ""
)
# Minimal heartbeat example. Use device cert/token issued by admin approval.
# Do not store secrets in source control.
$body = @{
  schemaVersion = 1
  eventId = [guid]::NewGuid().ToString()
  eventType = "COMPUTER_HEARTBEAT"
  sourceLabId = $LabId
  sourceDeviceId = $ComputerId
  timestamp = (Get-Date).ToUniversalTime().ToString("o")
  payload = @{ computerId = $ComputerId; status = "CONNECTED"; agentVersion = "0.1.0" }
} | ConvertTo-Json -Depth 6

try {
  Invoke-RestMethod -Method Post -Uri "$ServerUrl/api/events/ingest" -ContentType "application/json" -Body $body -Headers @{ "x-device-id" = $ComputerId; "x-device-token" = $DeviceToken }
  Write-Output "HEARTBEAT_SENT"
} catch {
  Write-Error "HEARTBEAT_FAILED: $($_.Exception.Message)"
  exit 1
}
