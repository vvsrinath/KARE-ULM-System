param(
  [string]$ServerUrl = "https://lab-server.local:3001/api/health"
)
# Read-only connectivity test. Do not execute remote content.
try {
  $response = Invoke-WebRequest -Uri $ServerUrl -UseBasicParsing -TimeoutSec 10
  Write-Output "STATUS=$($response.StatusCode)"
} catch {
  Write-Error "LAB_SERVER_UNREACHABLE: $($_.Exception.Message)"
  exit 1
}
