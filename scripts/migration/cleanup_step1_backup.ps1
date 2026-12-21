# cleanup_step1_backup.ps1
# ============================================================
# الخطوة 1: نسخة احتياطيّة كاملة للمشروع
# ============================================================
# الهدف: حماية المشروع كاملاً قبل أيّ حذف أو نقل.
# لو حصل خطأ في الخطوات التالية، يمكن استرجاع النسخة بالكامل.
# ============================================================

$ErrorActionPreference = "Stop"

$source = "C:\labor-chatbot"
$timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm"
$backup = "C:\labor-chatbot_backup_$timestamp"

Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  الخطوة 1: نسخة احتياطيّة قبل التنظيف" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan

Write-Host "`n📂 المصدر:  $source" -ForegroundColor White
Write-Host "💾 الوجهة:  $backup" -ForegroundColor White

if (Test-Path $backup) {
    Write-Host "`n⚠️  مجلّد النسخة الاحتياطيّة موجود مسبقاً!" -ForegroundColor Red
    $answer = Read-Host "هل تريدين الحذف وإعادة النسخ؟ (yes/no)"
    if ($answer -ne "yes") {
        Write-Host "❌ تمّ الإلغاء." -ForegroundColor Red
        exit
    }
    Remove-Item -Path $backup -Recurse -Force
}

Write-Host "`n⏳ جارِ النسخ (قد يستغرق دقيقة)..." -ForegroundColor Yellow

Copy-Item -Path $source -Destination $backup -Recurse -Force

# تحقّق من النجاح
if (Test-Path $backup) {
    $sourceCount = (Get-ChildItem $source -Recurse -File | Measure-Object).Count
    $backupCount = (Get-ChildItem $backup -Recurse -File | Measure-Object).Count
    $sourceSize = (Get-ChildItem $source -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB
    $backupSize = (Get-ChildItem $backup -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB

    Write-Host "`n✅ النسخة الاحتياطيّة اكتملت بنجاح" -ForegroundColor Green
    Write-Host "   ملفّات المصدر:   $sourceCount" -ForegroundColor White
    Write-Host "   ملفّات النسخة:   $backupCount" -ForegroundColor White
    Write-Host "   حجم المصدر:      $($sourceSize.ToString('F2')) MB" -ForegroundColor White
    Write-Host "   حجم النسخة:      $($backupSize.ToString('F2')) MB" -ForegroundColor White

    if ($sourceCount -ne $backupCount) {
        Write-Host "`n⚠️  تحذير: عدد الملفّات غير متطابق!" -ForegroundColor Red
        Write-Host "    افحصي يدويّاً قبل المتابعة." -ForegroundColor Red
        exit
    }

    Write-Host "`n═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
    Write-Host "  ✅ آمن للمتابعة للخطوة 2" -ForegroundColor Green
    Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
    Write-Host "`n📌 لاسترجاع المشروع لاحقاً (لو احتجت):" -ForegroundColor Yellow
    Write-Host "    Remove-Item -Path '$source' -Recurse -Force" -ForegroundColor Gray
    Write-Host "    Copy-Item -Path '$backup' -Destination '$source' -Recurse" -ForegroundColor Gray
} else {
    Write-Host "`n❌ فشل النسخ الاحتياطي!" -ForegroundColor Red
    exit
}
