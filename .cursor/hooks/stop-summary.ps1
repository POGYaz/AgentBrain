param()
# stop-summary.ps1 ? stop hook
# Appends a summary entry to .cursor/audit.jsonl when the agent finishes.

$inputJson = [Console]::In.ReadToEnd()
$payload   = $null
try {
  $payload = $inputJson | ConvertFrom-Json
} catch {
  Write-Host "[stop] Failed to parse JSON" -ForegroundColor Yellow
  exit 0
}

$status    = $payload.status
$loopCount = $payload.loop_count
$convId    = $payload.conversation_id

$timestamp = (Get-Date).ToUniversalTime().ToString('o')
$auditPath = Join-Path $env:CURSOR_PROJECT_DIR '.cursor/audit.jsonl'

$entry = [PSCustomObject]@{
  timestamp       = $timestamp
  hook_id         = 'stop'
  conversation_id = $convId
  status          = $status
  loop_count      = $loopCount
}

$entryJson = $entry | ConvertTo-Json -Compress

$dir = Split-Path $auditPath
if (-not (Test-Path $dir)) {
  New-Item -ItemType Directory -Path $dir | Out-Null
}
Add-Content -Path $auditPath -Value $entryJson

Write-Host "[stop] status: $status loop_count: $loopCount"
'{}'
exit 0
