# cleanup_step2_organize.ps1
# ============================================================
# الخطوة 2: تنظيم الملفّات في مجلّدات مناسبة
# ============================================================
# الهدف: نقل (لا حذف) الملفّات إلى مواضع منطقيّة:
#   - ملفّات التوثيق  → docs/
#   - سكريبتات إداريّة → scripts/migration/
#   - سكريبتات تشخيص   → scripts/diagnostic/
# ============================================================

$ErrorActionPreference = "Stop"
Set-Location "C:\labor-chatbot"

Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  الخطوة 2: تنظيم الملفّات (نقل، لا حذف)" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan

# ─────────────────────────────────────────────────────────
# إنشاء المجلّدات الجديدة
# ─────────────────────────────────────────────────────────
Write-Host "`n📁 إنشاء المجلّدات الجديدة..." -ForegroundColor Yellow

$newDirs = @("docs", "scripts\migration", "scripts\diagnostic")
foreach ($dir in $newDirs) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "   ✅ أُنشئ: $dir" -ForegroundColor Green
    } else {
        Write-Host "   ⏩ موجود: $dir" -ForegroundColor Gray
    }
}

# ─────────────────────────────────────────────────────────
# دالّة نقل آمنة
# ─────────────────────────────────────────────────────────
function Move-FileSafely {
    param($source, $destination, $description)

    if (Test-Path $source) {
        $destFile = Join-Path $destination (Split-Path $source -Leaf)
        if (Test-Path $destFile) {
            Write-Host "   ⚠️  $description موجود في الوجهة، تخطّي" -ForegroundColor Yellow
        } else {
            Move-Item -Path $source -Destination $destination
            Write-Host "   ✅ نُقل: $description → $destination" -ForegroundColor Green
        }
    } else {
        Write-Host "   ⏩ غير موجود: $description" -ForegroundColor Gray
    }
}

# ─────────────────────────────────────────────────────────
# نقل ملفّات التوثيق إلى docs/
# ─────────────────────────────────────────────────────────
Write-Host "`n📚 نقل ملفّات التوثيق → docs/" -ForegroundColor Yellow
Move-FileSafely "WORK_LOG_2026-04-25.md"            "docs"  "WORK_LOG"
Move-FileSafely "al_fahem_documentation.txt"         "docs"  "Al-Fahem doc"
Move-FileSafely "ocr_verification_prompt_Al-Muqarin.txt" "docs"  "OCR prompt"

# ─────────────────────────────────────────────────────────
# نقل سكريبتات Migration → scripts/migration/
# ─────────────────────────────────────────────────────────
Write-Host "`n🔧 نقل سكريبتات الإدراج → scripts/migration/" -ForegroundColor Yellow
Move-FileSafely "insert_thresholds.py"        "scripts\migration"  "insert_thresholds"
Move-FileSafely "insert_thresholds_batch.py"   "scripts\migration"  "insert_thresholds_batch"
Move-FileSafely "threshold_extractor.py"       "scripts\migration"  "threshold_extractor"

# ─────────────────────────────────────────────────────────
# نقل سكريبتات التشخيص → scripts/diagnostic/
# ─────────────────────────────────────────────────────────
Write-Host "`n🔍 نقل سكريبتات التشخيص → scripts/diagnostic/" -ForegroundColor Yellow
Move-FileSafely "diagnose_q3a.py"            "scripts\diagnostic"  "diagnose_q3a"
Move-FileSafely "test_canonical_addition.py" "scripts\diagnostic"  "test_canonical_addition"
Move-FileSafely "verify_target_articles.py"  "scripts\diagnostic"  "verify_target_articles"
Move-FileSafely "fetch_article_text.py"      "scripts\diagnostic"  "fetch_article_text"

# ─────────────────────────────────────────────────────────
# الخلاصة
# ─────────────────────────────────────────────────────────
Write-Host "`n═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  ✅ الخطوة 2 اكتملت" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan

Write-Host "`n📊 ملخّص التنظيم:" -ForegroundColor White
$docsCount = (Get-ChildItem "docs" -File -ErrorAction SilentlyContinue | Measure-Object).Count
$migCount = (Get-ChildItem "scripts\migration" -File -ErrorAction SilentlyContinue | Measure-Object).Count
$diagCount = (Get-ChildItem "scripts\diagnostic" -File -ErrorAction SilentlyContinue | Measure-Object).Count
Write-Host "   docs/                  $docsCount ملف" -ForegroundColor White
Write-Host "   scripts/migration/     $migCount ملف" -ForegroundColor White
Write-Host "   scripts/diagnostic/    $diagCount ملف" -ForegroundColor White

Write-Host "`n📌 الخطوة التالية: تشغيل cleanup_step3_delete.ps1" -ForegroundColor Yellow
