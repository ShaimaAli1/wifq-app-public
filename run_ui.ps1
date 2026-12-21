# run_ui.ps1 — تشغيل واجهة منصّة وِفق
$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot
Write-Host "═════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  ⚖️  منصّة وِفق — Wifq" -ForegroundColor Yellow
Write-Host "  📂  $projectRoot" -ForegroundColor Gray
Write-Host "═════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""
Write-Host "🚀 تشغيل Streamlit..." -ForegroundColor Green
Write-Host "💡 لإيقاف التطبيق: Ctrl+C" -ForegroundColor Gray
Write-Host ""
streamlit run src\ui\app.py
