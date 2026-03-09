param()
# after-file-edit.ps1 ? afterFileEdit hook
# Runs ruff format on .py files and prettier on .ts/.tsx files, logs what it does.

$inputJson = [Console]::In.ReadToEnd()
$payload   = $null
try {
  $payload = $inputJson | ConvertFrom-Json
} catch {
  Write-Host "[after-file-edit] Failed to parse JSON" -ForegroundColor Yellow
  exit 0
}

$filePath = $payload.file_path
Write-Host "[after-file-edit] file_path: $filePath"

if ($filePath -like '*.py') {
  Write-Host "[after-file-edit] running: ruff format $filePath"
  if (Get-Command ruff -ErrorAction SilentlyContinue) {
    try {
      ruff format "$filePath"
    } catch {
      Write-Host "[after-file-edit] ruff failed: $($_.Exception.Message)" -ForegroundColor Yellow
    }
  } else {
    Write-Host "[after-file-edit] ruff not installed, skipping" -ForegroundColor Yellow
  }
}
elseif ($filePath -like '*.ts' -or $filePath -like '*.tsx') {
  Write-Host "[after-file-edit] running: npx prettier --write $filePath"
  if (Get-Command npx -ErrorAction SilentlyContinue) {
    try {
      npx prettier --write "$filePath"
    } catch {
      Write-Host "[after-file-edit] prettier failed: $($_.Exception.Message)" -ForegroundColor Yellow
    }
  } else {
    Write-Host "[after-file-edit] npx not available, skipping prettier" -ForegroundColor Yellow
  }
}
else {
  Write-Host "[after-file-edit] no formatter configured for this extension"
}

'{}'
exit 0
