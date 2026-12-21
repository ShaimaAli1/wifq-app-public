# استكمال مواد إعادة الإنتاج الثلاث الناقصة

هذا المجلد (`db/`) يحتوي أداتين أعددتهما لسدّ الفجوات الثلاث المذكورة في تقرير
تدقيق المرحلة الأولى (القسم 6.1). **الأداتان تحتاجان تشغيلًا من جهازك الحقيقي**
(مو من نسخة `wifq/` النظيفة هذي) — لأنهما يحتاجان الاتصال بـ Supabase الفعلي
وبمجلد `contracts/` الحقيقي، وكلاهما مستبعَد من نسخة التسليم عمدًا لحماية
الخصوصية.

## 1. SQL Schema — `schema_reconstructed.sql`

هذا ملف **مُعاد بناؤه من الكود** (استنتاج، مو تصدير فعلي)، لأنه ما فيه وصول
لقاعدة بياناتك من هذه البيئة. فيه علامة تحذير بأعلاه توضّح هذا.

**قبل الإرفاق النهائي، افعلي واحدة من:**
- افتحي Supabase Dashboard → Database → قارني الأعمدة الفعلية بهذا الملف
  وصححي أي فرق يدويًا.
- أو صدّري المخطط الحقيقي مباشرة:
  ```
  pg_dump --schema-only --no-owner --no-privileges "<connection_string>" > schema_real.sql
  ```
  (رابط الاتصال تلقينه من Supabase → Project Settings → Database.)

## 2. العتبات الـ27 كبيانات خام — `export_thresholds.py`

هذا سكربت **جاهز للتشغيل**، لكن لازم يشتغل من جذر مشروعك الحقيقي (فيه `.env`
فعّال بمفاتيح Supabase):

```powershell
cd C:\labor-chatbot
python db\export_thresholds.py
```

سينتج ملف `thresholds_export.json` بجذر المشروع — فيه كل العتبات الـ27 كما هي
مخزّنة فعليًا في Supabase (لا بيانات مُخترَعة). انسخيه بعدين لمجلد `db/` داخل
نسخة التسليم النظيفة.

## 3. سجلّ الـ SHA-256 — `reproducibility_metrics.json`

السكربت اللي يولّد هذا الملف موجود أصلاً بجذر الحزمة (`reproducibility_check.py`)
ولا يحتاج تعديلاً. المشكلة كانت فقط أنّ *ناتجه* كان محفوظًا داخل
`contracts/verified/` المستبعد. شغّليه من جذر مشروعك الحقيقي (فيه
`contracts/segmented/` و`.env` فعّالين):

```powershell
cd C:\labor-chatbot
python reproducibility_check.py
```

سينتج `contracts/verified/reproducibility_metrics.json`. انسخيه لمجلد `db/`
داخل نسخة التسليم (الملف نفسه لا يحتوي بيانات شخصية — فقط digests وإحصاءات
تجميعية لكل عقد، لا نص العقود).

---

**بعد الحصول على الثلاثة:** ضعيهم مع بعض في `db/` (schema + thresholds_export.json
+ reproducibility_metrics.json)، واحذفي هذا الملف (`README_missing_materials.md`)
و`schema_reconstructed.sql` إذا استبدلتيه بالمخطط الحقيقي.
