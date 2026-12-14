# KARE ULM - Device certificate provisioning (IT CA workflow template)
# Run on IT admin machine / deployment station. Review before use.
param(
  [Parameter(Mandatory=$true)][string]$ComputerId,
  [Parameter(Mandatory=$true)][string]$LabId,
  [string]$ApiBase = "http://127.0.0.1:3001",
  [string]$AdminToken = "",
  [string]$OutDir = ".\out-certs"
)

# 1) Create a device keypair + CSR (example uses certreq/New-SelfSignedCertificate for lab CA signing flow)
# In production, CSR should be signed by KARE IT CA.
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$cert = New-SelfSignedCertificate -Subject "CN=$ComputerId,O=KARE-ULM,OU=$LabId" -CertStoreLocation "Cert:\CurrentUser\My" -KeyExportPolicy Exportable -KeySpec Signature -KeyLength 2048 -NotAfter (Get-Date).AddYears(2)
$thumb = $cert.Thumbprint.ToLower()
$fingerprint = ($thumb -replace '..', '$&:').Trim(':').ToLower()

Write-Host "Created local cert. Thumbprint (SHA1): $thumb"
Write-Host "NOTE: For mTLS use SHA-256 fingerprint as configured by your proxy/CA pipeline."
Write-Host "Register fingerprint with API (admin auth required):"
Write-Host "POST $ApiBase/api/device-enrollment/devices/$ComputerId/cert"
Write-Host "Body: {\"certFingerprintSha256\":\"<sha256>\",\"certSubject\":\"CN=$ComputerId,O=KARE-ULM,OU=$LabId\",\"authMode\":\"MTLS_CERT\"}"

# Export public cert (no private key) for record
$cerPath = Join-Path $OutDir "$ComputerId.cer"
Export-Certificate -Cert $cert -FilePath $cerPath | Out-Null
Write-Host "Exported public cert: $cerPath"
