# فصيح على أوبونتو ٢٤.٠٤

حزمة بتسطّب **فصيح** — محرك النطق العربي — على أوبونتو **٢٤.٠٤** بأمر واحد، من غير
`sudo` ومن غير إنترنت. جواها فصيح ١.١.١ كامل: الملفات + مكتبات بايثون الجاهزة
(`numpy` و`onnxruntime` مبنيين لبايثون **٣.١٢**، اللي هو بايثون أوبونتو ٢٤.٠٤).

> **فيه نسخة لأوبونتو ٢٦.٠٤:** [fasih-ubuntu-26](https://github.com/khaledalsharqaawy/fasih-ubuntu-26)
> — دي اللي فيها إصلاح الصوت (+٦ ديسيبل) ودعم بايثون ٣.١٤.

## لمين

- أي حد على **أوبونتو ٢٤.٠٤** عايز نطق عربي طبيعي في أوركا أو أي برنامج بيستخدم خدمة
  النطق (`speech-dispatcher`).
- بتشتغل كمان على أي توزيعة فيها **بايثون ٣.١٢**، لأن المكتبات الجاهزة مبنية لـ cp312.

## المتطلبات

- أوبونتو ٢٤.٠٤ (بايثون ٣.١٢)، معمارية **x86_64**.
- خدمة النطق `speech-dispatcher` — موجودة أصلاً على أوبونتو المكتبي. لو مش موجودة:
  `sudo apt install speech-dispatcher`
- مساحة حوالي **٥٠٠ ميجا** في البيت.
- **ماتشغّلوش بـ sudo.** فصيح بيتسطّب في بيتك إنت.

## التسطيب — أمر واحد

```bash
mkdir -p ~/fasih24 && cd ~/fasih24 && curl -sLO https://github.com/khaledalsharqaawy/fasih-ubuntu-24/releases/latest/download/fasih-ubuntu-24.zip && unzip -q -o fasih-ubuntu-24.zip && bash install.sh
```

بعد ما يخلص، في **أوركا**: الإعدادات ← Voice ← Speech synthesizer ← **fasih**.
ولو أوركا كانت شغالة، اقفلها وافتحها تاني عشان فصيح يظهر في القايمة.

### تنزيل يدوي

```bash
cd ~/fasih24
curl -LO https://github.com/khaledalsharqaawy/fasih-ubuntu-24/releases/latest/download/fasih-ubuntu-24.zip
unzip -q -o fasih-ubuntu-24.zip
bash install.sh
```

أو نزّل الـ zip من [صفحة الإصدارات](../../releases/latest) بالماوس.

### تسطيب من المستودع نفسه

```bash
git clone https://github.com/khaledalsharqaawy/fasih-ubuntu-24.git
cd fasih-ubuntu-24
bash install.sh
```

المكتبات الجاهزة (`py/pylibs`، ١١٦ ميجا) مش في المستودع عشان الحجم، فهي في الـ zip بس.
لو سطّبت من المستودع، السكربت هيقولك إن التشكيل (الحركات) مش هيشتغل لأن المكتبات ناقصة،
وهيديك الأمر اللي ينزّلها بـ `pip` لو عندك إنترنت.

## إيه اللي بيعمله بالترتيب

1. يتأكد إن الجهاز جاهز (فيه بايثون، فيه خدمة النطق `sd_generic`).
2. ينسخ ملفات فصيح على `~/.local/share/fasih-sd`.
3. يكتب إعداد الموديول في `~/.config/speech-dispatcher/modules/fasih.conf`.
4. يحط بلوك فصيح واحد معلّم (`# fasih-sd-begin` … `# fasih-sd-end`) في
   `speechd.conf`، بعد نسخة احتياطية، وبيسجّل `AddModule "fasih"` و
   `LanguageDefaultModule "ar" "fasih"`.
5. يشوف فوكسن: لو متسطّب عندك، بيفتح سطره جوه بلوك فصيح (النسخة دي بتفتحه تلقائيًا؛
   نسخة ٢٦ بتخليه بأمر صريح بس).
6. يشوف `espeak-ng`: لو ناقص بيحاول يسطّبه بـ `apt` (هيطلب كلمة سر المدير)، ولو مقدرش
   بيكمّل عادي ويقولك الأمر.
7. يعمل اختصار **«أصوات فصيح»** في قائمة البرامج — ده تطبيق تنزيل الأصوات الإضافية
   واختيار الصوت النشط.
8. يفحص التشكيل والتوليد، ويعيد تشغيل خدمة النطق.

## الفحص والإزالة

```bash
cd ~/fasih24
bash install.sh --status      # الحالة
bash install.sh --repair      # يصلّح ملف الإعداد ويشيل أي Include مكرر
bash install.sh --uninstall   # إزالة كاملة والرجوع زي الأول
```

## ملاحظات مهمة

- **الصوت عند volume عالي:** النسخة دي هي البناء الأساسي لأوبونتو ٢٤.٠٤، ومفيهاش سقف
  الصوت (+٦ ديسيبل) اللي في نسخة ٢٦. لو سمعت الصوت مخروش وانت على أعلى مستوى في أوركا،
  نزّل المستوى شوية. (الإصلاح موجود في نسخة ٢٦.)
- الحزمة بتلمس **بلوك فصيح في `speechd.conf`** بس. سطور أي محرك تاني بتفضل زي ما هي،
  والملف الأصلي محفوظ في `~/.local/share/fasih-sd-backup/`.
- الأصوات الإضافية بتتنزّل من داخل تطبيق **«أصوات فصيح»** من صفحة إصدارات مشروع فصيح
  الأصلي على جيت هاب.
- على أوبونتو ٢٦.٠٤ (بايثون ٣.١٤) المكتبات الجاهزة مش هتشتغل — استخدم
  [نسخة ٢٦](https://github.com/khaledalsharqaawy/fasih-ubuntu-26) بدلها.

## اللي جوه المستودع

| المسار | إيه ده |
| --- | --- |
| `install.sh` | سكربت التسطيب (وفيه `--status` و`--repair` و`--uninstall`) |
| `bin/` | سكربتات فصيح (`fasih_synth.py`، `fasih_diacd.py`، `fasih-voices-gui` …) |
| `config/` | الإعدادات الافتراضية |
| `data/` | اللغات والأصوات (Riad عربي، Bdl إنجليزي) والموديلات |
| `lib/` | مكتبات RHVoice (`libRHVoice_core` و`libRHVoice_audio`) |
| `modules/fasih.conf` | إعداد موديول خدمة النطق |
| `py/` | كود فصيح بايثون + `py/pylibs` (في الإصدار بس) |
| `LICENSE` | GPL-3.0 |
| `LICENSES/` | تراخيص المكونات |
| `NOTICE` | اعتمادات كل مكوّن |
| `SOURCES.md` | مصدر كل جزء وإزاي يتبني |

## الترخيص والاعتمادات

فصيح مشروع **GPL-3.0** ([riadassoum/Fasih](https://github.com/riadassoum/Fasih))، وبيشتغل
على محرك RHVoice عن طريق `speech-dispatcher`. التراخيص الكاملة في `LICENSE` و`LICENSES/`،
والاعتمادات في `NOTICE`.

الحزمة دي تغليف، مش ملكنا.
