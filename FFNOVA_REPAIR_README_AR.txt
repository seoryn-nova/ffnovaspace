FFNOVA 1.62.2 — حزمة إصلاح مراجع السكربتات
==========================================

المحتويات
---------
RESTORE_KNOWN_SCRIPT_SHELLS.ps1
  سكربت PowerShell يعيد إنشاء ثلاثة ملفات C# فارغة مع ملفات .meta الأصلية
  ومعرّفات GUID الصحيحة، حتى تعود مراجع MonoBehaviour الثلاثة إلى ملفاتها.

ما الذي يصلحه؟
--------------
- DrawCircle:     GUID 545ce5f9d7148e8d1b7dbaf6ce8e3e6b (35 مرجعاً)
- COW.SceneHelper: GUID 4e1c2e531ee3bd710cb2a15b4ae8bc8d (4 مراجع)
- DrawRectangle:  GUID 72b9f00c674b23367b6f7b59a204afa0 (مرجع واحد)

تنبيه مهم
---------
هذه الملفات هي هياكل فارغة (type shells) لتثبيت هوية السكربت ومراجع Unity فقط.
لا تحتوي على أجسام الدوال، ولا تستعيد منطق اللعب أو الشبكة أو الاتصالات.
ولا يصلح هذا السكربت مشاكل Build Settings أو أخطاء serialized-layout الأخرى.

طريقة الاستخدام
---------------
1) استخرج مشروع Unity الكامل إلى مجلد مستقل.
2) افتح PowerShell داخل المجلد الذي يحتوي على RESTORE_KNOWN_SCRIPT_SHELLS.ps1.
3) شغّل فحصاً تجريبياً أولاً (لن يغيّر أي ملف):

   powershell -ExecutionPolicy Bypass -File .\RESTORE_KNOWN_SCRIPT_SHELLS.ps1 -ProjectPath "D:\FFNOVA_Unity_Project"

4) إذا ظهر "Preflight passed" وظهرت الحالات "would create"، طبّق الإصلاح:

   powershell -ExecutionPolicy Bypass -File .\RESTORE_KNOWN_SCRIPT_SHELLS.ps1 -ProjectPath "D:\FFNOVA_Unity_Project" -Apply

5) افتح Unity بعد أخذ نسخة احتياطية من المشروع، وانتظر إعادة فهرسة Assets.

شروط الحماية
------------
- يتطلب وجود Assets وPackages وProjectSettings في جذر المشروع.
- يتحقق أن أعداد المراجع هي 35 و4 و1؛ إذا لم تتطابق، يتوقف دون كتابة.
- يرفض تعارض GUID أو وجود ملفات جزئية أو GUID مكرر.
- لا يكتب شيئاً دون الخيار -Apply.
- لا يغيّر المشاهد أو ملفات Prefab أو YAML أو أي منطق لعب.

ملاحظة عن التحقق
----------------
تم التحقق من GUIDs ونصوص ملفات .meta مقابل ملفات فرع main في المستودع.
لم يُشغّل سكربت PowerShell على مشروع Unity كامل في بيئة الإنشاء الحالية؛ نفّذ
وضع الفحص أولاً على المجلد الذي نزّلته. إذا رفض فحص عدد المراجع، لا تستخدم -Apply
وأرسل نص الخطأ لفحص سبب اختلاف نسخة التصدير.
