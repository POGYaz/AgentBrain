param()
# before-shell.ps1 ? beforeShellExecution hook
# Blocks destructive commands (rm -rf, DROP DATABASE/TABLE), logs to Hooks output.

$inputJson = [Console]::In.ReadToEnd()
$payload   = $null
try {
  $payload = $inputJson | ConvertFrom-Json
} catch {
  Write-Host "[before-shell] Failed to parse JSON" -ForegroundColor Yellow
  # Fail open by default if we can't parse
  exit 0
}

$command = $payload.command
Write-Host "[before-shell] Command: $command"

$lower = $command.ToLowerInvariant()

if ($lower -like '*rm -rf*' -or $lower -like '*drop database*' -or $lower -like '*drop table*') {
  Write-Host "[before-shell] BLOCKING destructive command" -ForegroundColor Red
  # Optionally emit JSON for Cursor, but exit code is what matters per your spec
  '{"permission":"deny","user_message":"Blocked destructive shell command","agent_message":"Command blocked by beforeShellExecution hook"}'
  exit 1
}

Write-Host "[before-shell] allowing command" -ForegroundColor Green
'{"permission":"allow"}'
exit 0
