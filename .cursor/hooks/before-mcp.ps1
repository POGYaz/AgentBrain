param()
# before-mcp.ps1 ? beforeMCPExecution hook
# Logs every MCP tool call to .cursor/audit.jsonl with timestamp.

$inputJson = [Console]::In.ReadToEnd()
$payload   = $null
try {
  $payload = $inputJson | ConvertFrom-Json
} catch {
  Write-Host "[before-mcp] Failed to parse JSON" -ForegroundColor Yellow
  exit 0
}

$toolName = $payload.tool_name
$toolInput = $payload.tool_input
Write-Host "[before-mcp] tool_name: $toolName"

$timestamp = (Get-Date).ToUniversalTime().ToString('o')
$auditPath = Join-Path $env:CURSOR_PROJECT_DIR '.cursor/audit.jsonl'

$entry = [PSCustomObject]@{
  timestamp = $timestamp
  hook_id   = 'beforeMCPExecution'
  tool_name = $toolName
  tool_input = $toolInput
}

$entryJson = $entry | ConvertTo-Json -Compress

$dir = Split-Path $auditPath
if (-not (Test-Path $dir)) {
  New-Item -ItemType Directory -Path $dir | Out-Null
}
Add-Content -Path $auditPath -Value $entryJson

'{"permission":"allow"}'
exit 0
