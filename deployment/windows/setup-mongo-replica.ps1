# Enable single-node MongoDB replica set (required for transactions)
# Run as Administrator after MongoDB is installed.
param(
  [string]$MongoBin = "C:\Program Files\MongoDB\Server\7.0\bin\mongod.exe",
  [string]$DbPath = "C:\KARE-ULM-System\data\mongo",
  [string]$ReplSet = "rs0",
  [int]$Port = 27017
)

New-Item -ItemType Directory -Force -Path $DbPath | Out-Null
Write-Host "Ensure mongod is started with: --replSet $ReplSet --dbpath $DbPath --port $Port --bind_ip 127.0.0.1"
Write-Host "Then run: mongosh --port $Port --eval 'rs.initiate()'"
Write-Host "Set .env: MONGODB_URI=mongodb://127.0.0.1:$Port/unilab_access?replicaSet=$ReplSet"
Write-Host "Set .env: MONGO_TRANSACTIONS=true"
