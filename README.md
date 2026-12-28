<div dir="rtl" align="right">

# فصيح على أوبونتو ٢٤.٠٤

**العربية** · [English](#english)

**من إنتاج خالد الشرقاوي**

حزمة تُثبِّت **فصيح** — محرِّك النطق العربي — على أوبونتو **٢٤.٠٤** بأمر واحد، بلا `sudo` وبلا إنترنت. وفيها فصيح ١.١.١ كاملًا: الملفات، ومكتبات بايثون الجاهزة (`numpy` و`onnxruntime` لبايثون ٣.١٢).

## شكر وتقدير

الشكر للأستاذ **رياض** صاحب مشروع **فصيح** والأصوات العربية التي أتاحها للناس. فهذا المشروع كله قائم على عمله، وكل صوت عربي تسمعه هنا من جهده هو ومن جهود المساهمين معه. والشكر كذلك لكل من ساهم في RHVoice وفي المكتبات المفتوحة العاملة داخل الحزمة.

## المتطلبات

- أوبونتو ٢٤.٠٤ (بايثون ٣.١٢)، بمعمارية **x86_64**.
- خدمة النطق `speech-dispatcher` — موجودة أصلًا في أوبونتو المكتبي. فإن لم تكن موجودة: `sudo apt install speech-dispatcher`
- مساحة تقارب **٥٠٠ ميجابايت** في مجلد البيت.
- **لا تُشغِّلوها بـ sudo.** فصيح يُثبَّت في بيتك أنت.

> على أوبونتو ٢٦.٠٤ هناك نسخة مخصَّصة: [fasih-ubuntu-26](https://github.com/khaledalsharqaawy/fasih-ubuntu-26)

## التثبيت — أمر واحد

```bash
mkdir -p ~/fasih24 && cd ~/fasih24 && curl -sLO https://github.com/khaledalsharqaawy/fasih-ubuntu-24/releases/latest/download/fasih-ubuntu-24.zip && unzip -q -o fasih-ubuntu-24.zip && bash install.sh
```

بعد انتهاء التثبيت، افتح **أوركا**: الإعدادات ← Voice ← Speech synthesizer ← **fasih**. وإن كانت أوركا تعمل، فأغلقها وأعد فتحها ليظهر فصيح في القائمة.

## مهم: التثبيت من زيب الإصدار هو الطريق الوحيد

مكتبات بايثون الجاهزة (`py/pylibs`، ١١٦ ميجابايت) موجودة في **زيب الإصدار وحده**، وليست في المستودع. فإن استنسخت المستودع وحده بـ `git clone` لن تجد المكتبات، ولن يعمل التشكيل (الحركات).

أي أن التثبيت يكون بالأمر المذكور أعلاه. أما المستودع فهو للاطلاع على المصدر أو للتعديل فيه، والتثبيت منه وحده لا يكفي.

## أوامر أخرى

```bash
cd ~/fasih24
bash install.sh --status # الحالة
bash install.sh --repair # يصلّح ملف الإعداد
bash install.sh --uninstall # إزالة كاملة والعودة إلى ما كان
```

## ملاحظات مهمة

- الحزمة تمسّ **كتلة فصيح في `speechd.conf`** وحدها. وسطور أي محرِّك آخر تبقى كما هي، والملف الأصلي محفوظ في `~/.local/share/fasih-sd-backup/`.
- إن كان `espeak-ng` ناقصًا حاول السكربت تثبيته بـ `apt` (وسيطلب كلمة سر المدير)، فإن لم يقدر أكمل عاديًّا وأخبرك بالأمر.
- الأصوات الإضافية تُنزَّل من تطبيق **«أصوات فصيح»** الذي يُضاف إلى قائمة البرامج.
- إن لم يظهر فصيح في أوركا: اخرج من الجلسة وادخل، أو نفِّذ `systemctl --user restart speech-dispatcher.service`.

## محتويات المستودع

| المسار | ما هو |
| --- | --- |
| `install.sh` | سكربت التثبيت (وفيه `--status` و`--repair` و`--uninstall`) |
| `bin/` | سكربتات فصيح |
| `config/` | الإعدادات الافتراضية |
| `data/` | اللغات والأصوات والموديلات |
| `lib/` | مكتبات RHVoice |
| `modules/fasih.conf` | إعداد موديول خدمة النطق |
| `py/` | كود فصيح بايثون (و`py/pylibs` في الزيب وحده) |
| `LICENSE` · `LICENSES/` · `NOTICE` · `SOURCES.md` | التراخيص والاعتمادات ومصدر كل جزء |

## الترخيص

فصيح مشروع **GPL-3.0** ([riadassoum/Fasih](https://github.com/riadassoum/Fasih))، ويعمل على محرِّك RHVoice عبر `speech-dispatcher`. والتراخيص الكاملة في `LICENSE` و`LICENSES/`، والاعتمادات في `NOTICE`.

هذه الحزمة تغليف، وليست ملكًا لنا.

</div>

---

<a id="english"></a>

# Fasih on Ubuntu 24.04

[العربية](#فصيح-على-أوبونتو-٢٤٠٤) · **English**

**By Khaled Al-Sharqawy**

This package installs **Fasih** — the Arabic speech engine — on Ubuntu **24.04** with a single command, without `sudo` and without an internet connection. It contains the complete Fasih 1.1.1: the files, plus ready-made Python libraries (`numpy` and `onnxruntime` for Python 3.12).

## Thanks and credits

Thanks go to **Riad**, the author of the **Fasih** project and of the Arabic voices he made available to people. This whole project rests on his work, and every Arabic voice you hear here comes from his effort and that of the contributors with him. Thanks also to everyone who contributed to RHVoice and to the open-source libraries running inside this package.

## Requirements

- Ubuntu 24.04 (Python 3.12) on **x86_64**.
- The `speech-dispatcher` speech service — already present on desktop Ubuntu. If it is missing: `sudo apt install speech-dispatcher`
- About **500 MB** free space in your home directory.
- **Do not run it with sudo.** Fasih installs into your own home directory.

> On Ubuntu 26.04 there is a dedicated build: [fasih-ubuntu-26](https://github.com/khaledalsharqaawy/fasih-ubuntu-26)

## Installation — one command

```bash
mkdir -p ~/fasih24 && cd ~/fasih24 && curl -sLO https://github.com/khaledalsharqaawy/fasih-ubuntu-24/releases/latest/download/fasih-ubuntu-24.zip && unzip -q -o fasih-ubuntu-24.zip && bash install.sh
```

When it finishes, open **Orca**: Preferences ← Voice ← Speech synthesizer ← **fasih**. If Orca was already running, close it and open it again so Fasih appears in the list.

## Important: installing from the release zip is the only way

The ready-made Python libraries (`py/pylibs`, 116 MB) are in **the release zip only**, not in the repository. If you clone the repository on its own with `git clone` you will not find the libraries, and diacritics (tashkeel) will not work.

In other words: install with the command above. The repository is there to read the source or to make changes, but installing from it alone is not enough.

## Other commands

```bash
cd ~/fasih24
bash install.sh --status # status
bash install.sh --repair # repairs the configuration file
bash install.sh --uninstall # full removal, back to how it was
```

## Important notes

- The package touches **only the Fasih block in `speechd.conf`**. Lines belonging to any other engine stay as they are, and the original file is kept in `~/.local/share/fasih-sd-backup/`.
- If `espeak-ng` is missing, the script tries to install it with `apt` (it will ask for the administrator password); if it cannot, it carries on and tells you the command.
- Extra voices are downloaded from the **"Fasih voices"** application added to the applications menu.
- If Fasih does not appear in Orca: log out and back in, or run `systemctl --user restart speech-dispatcher.service`.

## What is in the repository

| Path | What it is |
| --- | --- |
| `install.sh` | The installation script (with `--status`, `--repair` and `--uninstall`) |
| `bin/` | Fasih scripts |
| `config/` | Default configuration |
| `data/` | Languages, voices and models |
| `lib/` | RHVoice libraries |
| `modules/fasih.conf` | The speech-service module configuration |
| `py/` | The Fasih Python code (`py/pylibs` is in the zip only) |
| `LICENSE` · `LICENSES/` · `NOTICE` · `SOURCES.md` | Licences, credits, and the source of every part |

## Licence

Fasih is a **GPL-3.0** project ([riadassoum/Fasih](https://github.com/riadassoum/Fasih)), and it runs on the RHVoice engine through `speech-dispatcher`. The full licences are in `LICENSE` and `LICENSES/`, and the credits are in `NOTICE`.

This package is packaging work, and is not our own project.
