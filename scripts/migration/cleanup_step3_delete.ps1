# cleanup_step3_delete.ps1
# ============================================================
# الخطوة 3: حذف الملفّات المهجورة (مع تأكيد قبل كل دفعة)
# ============================================================
# الهدف: حذف فقط الملفّات المُؤكَّدة كآمنة:
#   - 10 نسخ احتياطيّة قديمة
#   - 3 ملفّات مكسورة/مهجورة
#   - 4 ملفّات وسيطة
# المجموع: 17 ملف
#
# يطلب تأكيداً قبل كل دفعة، ويستثني الملفّات المحميّة:
#   - *_BEFORE_BATCH.json (نظام احتياطي مقصود)
#   - extracted_thresholds*.json (مرجع أكاديمي)
# ============================================================

$ErrorActionPreference = "Stop"
Set-Location "C:\labor-chatbot"

Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  الخطوة 3: حذف الملفّات المهجورة" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan

# ─────────────────────────────────────────────────────────
# دالّة حذف آمنة مع تأكيد
# ─────────────────────────────────────────────────────────
function Remove-FileWithConfirmation {
    param($files, $groupName)

    Write-Host "`n─────────────────────────────────────────────────────────" -ForegroundColor Cyan
    Write-Host "  $groupName" -ForegroundColor Yellow
    Write-Host "─────────────────────────────────────────────────────────" -ForegroundColor Cyan

    # عرض الملفّات الموجودة فعلاً
    $existing = @()
    foreach ($f in $files) {
        if (Test-Path $f) {
            $size = (Get-Item $f).Length / 1KB
            Write-Host "   📄 $f  ($([math]::Round($size, 1)) KB)" -ForegroundColor White
            $existing += $f
        } else {
            Write-Host "   ⏩ $f (غير موجود)" -ForegroundColor Gray
        }
    }

    if ($existing.Count -eq 0) {
        Write-Host "`n   لا ملفّات للحذف في هذه المجموعة." -ForegroundColor Gray
        return 0
    }

    Write-Host "`n   إجمالي للحذف: $($existing.Count) ملف" -ForegroundColor Yellow
    $answer = Read-Host "   هل تريدين حذفها؟ (yes/no)"

    if ($answer -eq "yes") {
        $deleted = 0
        foreach ($f in $existing) {
            try {
                Remove-Item -Path $f -Force
                Write-Host "   ✅ حُذف: $f" -ForegroundColor Green
                $deleted++
            } catch {
                Write-Host "   ❌ فشل حذف $f : $_" -ForegroundColor Red
            }
        }
        return $deleted
    } else {
        Write-Host "   ⏭️  تخطّي هذه المجموعة" -ForegroundColor Yellow
        return 0
    }
}

# ─────────────────────────────────────────────────────────
# المجموعة 1: نسخ احتياطيّة قديمة (10 ملفّات)
# ─────────────────────────────────────────────────────────
$backups = @(
    "clause_segmentation_pdf.py.backup2",
    "clause_segmentation_pdf.py.before_paths_fix",
    "clause_segmentation_pdf.py.before_v2",
    "golden_set_runner_BACKUP_v1.py",
    "src\prompts\prompt_shared_BACKUP_v1.py",
    "src\rag\pipeline_BACKUP_2026-04-27.py",
    "src\rag\pipeline_BACKUP_v1.py",
    "test_verifier_on_contract.py.before_dateparser",
    "test_verifier_on_contract.py.before_v2",
    "contracts\segmented\contract1_clauses_BEFORE_FIX.json"
)
$count1 = Remove-FileWithConfirmation $backups "المجموعة 1: نسخ احتياطيّة قديمة (BACKUP / before)"

# ─────────────────────────────────────────────────────────
# المجموعة 2: ملفّات مكسورة/مهجورة (3 ملفّات)
# ─────────────────────────────────────────────────────────
$broken = @(
    "src\rag\pipeline_gpt.pypython",
    "clause_segmentation.py",
    "contracts\segmented\compliance_verifier.py"
)
$count2 = Remove-FileWithConfirmation $broken "المجموعة 2: ملفّات مكسورة/مهجورة"

# ─────────────────────────────────────────────────────────
# المجموعة 3: ملفّات وسيطة وتجريبيّة (4 ملفّات)
# ─────────────────────────────────────────────────────────
$intermediate = @(
    "output.txt",
    "inspect_brackets.py",
    "src\rag\test_gemini.py",
    "test_search.py"
)
$count3 = Remove-FileWithConfirmation $intermediate "المجموعة 3: ملفّات وسيطة وتجريبيّة"

# ─────────────────────────────────────────────────────────
# المجموعة 4: ملفّات Golden Set القديمة (2 ملف)
# ─────────────────────────────────────────────────────────
$oldBaselines = @(
    "golden_baseline_2026-04-27.json",
    "golden_baseline_2026-04-27_v1.1_Q3-A.json"
)
$count4 = Remove-FileWithConfirmation $oldBaselines "المجموعة 4: Golden Set baselines قديمة"

# ─────────────────────────────────────────────────────────
# الخلاصة
# ─────────────────────────────────────────────────────────
$totalDeleted = $count1 + $count2 + $count3 + $count4

Write-Host "`n═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  ✅ الخطوة 3 اكتملت" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════════════════════════" -ForegroundColor Cyan

Write-Host "`n📊 الإحصاءات:" -ForegroundColor White
Write-Host "   نسخ احتياطيّة:       $count1 محذوف" -ForegroundColor White
Write-Host "   ملفّات مكسورة:        $count2 محذوف" -ForegroundColor White
Write-Host "   ملفّات وسيطة:         $count3 محذوف" -ForegroundColor White
Write-Host "   Golden baselines:    $count4 محذوف" -ForegroundColor White
Write-Host "   ─────────────────────────────────" -ForegroundColor White
Write-Host "   المجموع:              $totalDeleted ملف" -ForegroundColor Yellow

Write-Host "`n📌 ملاحظة: الملفّات التالية مُحفوظة عمداً:" -ForegroundColor Cyan
Write-Host "   • *_BEFORE_BATCH.json (نظام احتياطي مقصود)" -ForegroundColor Gray
Write-Host "   • extracted_thresholds*.json (مرجع أكاديمي)" -ForegroundColor Gray
Write-Host "   • src/prompts/system_prompt.py (يستخدمه GPT و Gemini)" -ForegroundColor Gray
Write-Host "   • مجلّد tests/ (يحتاج مراجعة منفصلة)" -ForegroundColor Gray
Write-Host "   • golden_baseline_2026-04-27_v1.1.json (الإصدار النهائي)" -ForegroundColor Gray

Write-Host "`n📌 المجلّدات الفارغة (data/, src/contracts/, src/evaluation/):" -ForegroundColor Yellow
Write-Host "   لم تُحذف. أكّدي حذفها يدويّاً عند الحاجة." -ForegroundColor Yellow
