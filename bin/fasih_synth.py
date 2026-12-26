#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""موديول فصيح لخدمة النطق: بيحوّل النص لصوت عربي وإنجليزي في نفس الجملة.

بيتنادى من موديول sd_generic في خدمة النطق، وبياخد النص كآخر وسيط،
وبيشغّل الصوت بنفسه (أو بيكتب WAV على المخرج لو FASIH_SD_STDOUT=1).

القواعد:
- أي مقطع عربي بيتشكّل الأول (حركات) عن طريق خادم التشكيل، وبيتولّد بصوت رياض.
- أي مقطع لاتيني بيتولّد بصوت Bdl.
- الترتيب محفوظ زي ما هو في النص.
- الصوت بيعدّي على مرحلة إخراج واحدة: فلتر عالي التمرير، تكبير 6 ديسيبل،
  وليميتر ناعم — نفس مرحلة الإضافة القديمة بالحرف.
- لو حصل فشل في مقطع، بيتكتب في اللوج وبيتخطى، ولو مفيش صوت خالص بيخرج بكود 1.
"""

import array
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ENGINE = os.path.join(ROOT, "bin", "RHVoice-test.real")
LIBDIR = os.path.join(ROOT, "lib")
DATA = os.path.join(ROOT, "data")
CONFDIR = os.path.join(ROOT, "config")
ACTIVE = os.path.join(CONFDIR, "voice-ar")
PUNCT = os.path.join(CONFDIR, "punctuation")   # "on" = نطق الترقيم مفتوح
VOICE_EN_FILE = os.path.join(CONFDIR, "voice-en")   # الصوت الإنجليزي، الافتراضي Bdl     # الصوت العربي النشط، بتكتبه أداة الأصوات
PYDIR = os.path.join(ROOT, "py")

sys.path.insert(0, HERE)
try:
    import fasih_loudness
except Exception:
    fasih_loudness = None

# خط المعالجة العربي من الإضافة نفسها: تواريخ وأوقات وأسعار واختصارات وإيموجي ووقف
try:
    sys.path.insert(0, PYDIR)
    import pipeline as ar_pipeline
except Exception as exc:
    ar_pipeline = None
    _PIPE_IMPORT_ERROR = exc
else:
    _PIPE_IMPORT_ERROR = None

SETTINGS = os.path.join(CONFDIR, "settings.json")
DEFAULT_SETTINGS = {
    "textnorm": {"counted": True, "dates": True, "hijri": False, "times": True,
                 "currency": True, "abbrev": True, "honorifics": True, "phone": True},
    "pausal_ending": True,
    "full_case": False,
    "proofing": False,
    "read_emojis": True,
    "mixed_priority": "auto",
}


def settings():
    data = json.loads(json.dumps(DEFAULT_SETTINGS))
    try:
        with open(SETTINGS, "r", encoding="utf-8") as handle:
            saved = json.load(handle)
        if isinstance(saved, dict):
            for key, value in saved.items():
                if key == "textnorm" and isinstance(value, dict):
                    data["textnorm"].update({k: bool(v) for k, v in value.items()})
                elif key in data:
                    data[key] = value
    except OSError:
        pass
    except ValueError as exc:
        log("SETTINGS bad json: %s" % (exc,))
    return data


_PIPELINE_READY = [False]


def prepare(text):
    """خط معالجة الإضافة: أرقام وتواريخ وأسعار واختصارات ووقف. لو فشل بنكمل بالنص زي ما هو."""
    if ar_pipeline is None:
        return text
    try:
        if not _PIPELINE_READY[0]:
            ar_pipeline.init_dictionaries(CONFDIR)
            ar_pipeline.preload()
            _PIPELINE_READY[0] = True
        for key, value in settings().items():
            ar_pipeline.options[key] = value
        out = ar_pipeline.process(text, diacritize=False)
        return out or text
    except Exception as exc:
        log("PIPELINE failed: %r" % (exc,))
        return text

CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME") or
                     os.path.expanduser("~/.cache"), "fasih-sd")
LOG = os.path.join(CACHE, "synth.log")

ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
LATIN = re.compile(r"[A-Za-z]")
# علامات الترقيم: بتتشال قبل التوليد عشان ما تتقالش، إلا لو المستخدم فتحها من النافذة
MARKS = re.compile("[\u060c,.;:!?\u061f\u061b\u2026\u2013\u2014\u00ab\u00bb\"'()\[\]{}\u201c\u201d\u2018\u2019\u060d]")


# أسماء علامات الترقيم اللي قارئ الشاشة ممكن يحطها مكان العلامة نفسها. بتتشال كمان لما الترقيم مقفول،
# عشان ما تتقالش ككلام. مش بنشيل كلمات مفردة زي «نقطة» لأنها كلمة عادية.
PUNCT_WORDS = [
    "نقطتان رأسيتان", "نقطتين رأسيتين", "نقطتان رأسياً", "قوس هلالي", "قوسان هلاليان",
    "قوسين هلاليين", "قوس مربع", "قوسان مربعان", "قوسين مربعين", "علامة استفهام",
    "علامة تعجب", "علامة تنصيص", "فاصلة منقوطة", "نقطة نهاية", "شرطة مائلة", "خط مائل",
    "شرطة سفلية", "علامة يساوي", "علامة زائد", "علامة ناقص", "علامة مئوية", "علامة دولار",
]


def drop_punct_words(text):
    removed = 0
    for word in PUNCT_WORDS:
        # بيسمح بحرف جر أو واو متصلة قبل الاسم (وعلامة تعجب، بعلامة تعجب)
        pattern = re.compile(r"(?<![\u0600-\u06FF])[\u0648\u0641\u0628\u0644\u0643]{0,2}" + re.escape(word) + r"(?![\u0600-\u06FF])")
        text, count = pattern.subn(" ", text)
        removed += count
    if removed:
        log("PUNCT names removed: %d" % removed)
        text = re.sub(r"\s+", " ", text).strip()
    return text


def punctuation_on():
    try:
        with open(PUNCT, "r", encoding="utf-8") as handle:
            return handle.read().strip().lower() in ("on", "1", "yes", "true")
    except OSError:
        return False

VOICE_AR = "Riad"          # الافتراضي، وبيتغيّر بالخيار --voice
VOICE_EN = "Bdl"

CHUNK = 160              # نفس تقسيم الإضافة القديمة
ENGINE_VOLUME = "200"    # أعلى مستوى في المحرك، والتكبير بيتم في مرحلة الإخراج
DEFAULT_VOLUME = 0       # مقياس SSIP: من -100 لـ100، والصفر معناه الافتراضي


def log(message):
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as handle:
            handle.write("%s %s\n" % (time.strftime("%H:%M:%S"), message))
    except OSError:
        pass


def split_runs(text):
    """بيقسم النص لمقاطع عربي وإنجليزي بالترتيب."""
    runs = []
    current = ""
    current_kind = None
    for char in text:
        if ARABIC.match(char):
            kind = "ar"
        elif LATIN.match(char):
            kind = "en"
        else:
            kind = current_kind or "ar"
        if current_kind is None:
            current_kind = kind
        if kind != current_kind:
            runs.append((current_kind, current))
            current = char
            current_kind = kind
        else:
            current += char
    if current:
        runs.append((current_kind or "ar", current))
    return [(kind, part.strip()) for kind, part in runs if part.strip()]


def chunks(text, size=CHUNK):
    """بيقسّم المقطع لقطع قصيرة عند علامات الوقف، زي الإضافة القديمة."""
    out = []
    for piece in re.split(r"(?<=[\.\!\?،؛:])\s+", text):
        piece = piece.strip()
        while len(piece) > size:
            cut = piece.rfind(" ", 0, size)
            if cut <= 0:
                cut = size
            out.append(piece[:cut].strip())
            piece = piece[cut:].strip()
        if piece:
            out.append(piece)
    return out


def active_voice():
    """الصوت العربي النشط: الملف اللي بتكتبه أداة الأصوات، وإلا رياض."""
    try:
        with open(ACTIVE, encoding="utf-8") as handle:
            name = handle.read().strip()
        if name and os.path.isdir(os.path.join(DATA, "voices", name)):
            return name
    except OSError:
        pass
    return VOICE_AR


def volume_factor(volume):
    """بيحوّل مقياس الصوت بتاع SSIP لمعامل تكبير. كل 100 خطوة = ±20 ديسيبل."""
    try:
        value = float(volume)
    except (TypeError, ValueError):
        value = 0.0
    value = max(-100.0, min(100.0, value))
    return 10 ** (value / 100.0)


def rate_percent(rate):
    """مقياس SSIP (-100..100) لمقياس المحرك، بنفس معادلة الإضافة القديمة."""
    try:
        value = float(rate)
    except (TypeError, ValueError):
        value = 0.0
    value = max(-100.0, min(100.0, value))
    factor = 2.0 ** (value / 80.0)
    return max(40, min(300, int(round(100 * factor))))


def pitch_percent(pitch):
    """مقياس SSIP (-100..100) لمقياس نغمة المحرك، حيث 100 = طبيعي."""
    try:
        value = float(pitch)
    except (TypeError, ValueError):
        value = 0.0
    value = max(-100.0, min(100.0, value))
    return max(50, min(200, int(round(100 + value * 0.5))))


def english_voice():
    try:
        with open(VOICE_EN_FILE, "r", encoding="utf-8") as handle:
            name = handle.read().strip()
    except OSError:
        return VOICE_EN
    return name if os.path.isdir(os.path.join(DATA, "voices", name)) else VOICE_EN


def diac_socket():
    """مسار مقبس خادم التشكيل."""
    base = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
    folder = os.path.join(base, "fasih-sd")
    try:
        os.makedirs(folder, mode=0o700, exist_ok=True)
    except OSError:
        folder = "/tmp"
    return os.path.join(folder, "diac-%d.sock" % os.getuid())


def ask_diac(path, text, timeout):
    """طلب تشكيل واحد. بيرجع None لو الخادم مش موجود."""
    try:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect(path)
    except OSError:
        return None
    try:
        sock.sendall((" ".join(text.split()) + "\n").encode("utf-8"))
        buf = b""
        while b"\n" not in buf:
            chunk = sock.recv(65536)
            if not chunk:
                return None
            buf += chunk
        return buf.split(b"\n", 1)[0].decode("utf-8", "replace")
    except OSError:
        return None
    finally:
        try:
            sock.close()
        except OSError:
            pass


DIAC_OFF = os.path.join(CACHE, "diac-off")


def diac_off_recent():
    """لو التشكيل فشل قريب، منحاولش تاني في كل جملة."""
    try:
        return time.time() - os.path.getmtime(DIAC_OFF) < 600
    except OSError:
        return False


def mark_diac_off(reason):
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(DIAC_OFF, "w", encoding="utf-8") as handle:
            handle.write("%s %s\n" % (time.strftime("%H:%M:%S"), reason))
    except OSError:
        pass


def spawn_diac(path):
    daemon = os.path.join(HERE, "fasih_diacd.py")
    if not os.path.exists(daemon):
        log("DIAC daemon missing: %s" % daemon)
        return None
    try:
        proc = subprocess.Popen([sys.executable or "python3", daemon],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True)
        log("DIAC daemon started")
        return proc
    except Exception as exc:
        log("DIAC spawn failed: %r" % (exc,))
        return None


def diacritize(text):
    """بيرجع النص بالحركات. لو التشكيل مش متاح بيرجع النص زي ما هو."""
    if os.environ.get("FASIH_NO_DIAC") == "1" or not os.path.isdir(PYDIR):
        return text
    path = diac_socket()
    answer = ask_diac(path, text, 2.0)
    if answer is not None:
        return answer or text
    if diac_off_recent():
        return text
    proc = spawn_diac(path)
    deadline = time.time() + 4.0
    while time.time() < deadline:
        answer = ask_diac(path, text, 1.0)
        if answer is not None:
            return answer or text
        if proc is not None and proc.poll() is not None:
            log("DIAC daemon exited early, plain text")
            mark_diac_off("daemon exited early")
            return text
        time.sleep(0.15)
    log("DIAC unavailable, plain text")
    mark_diac_off("timeout")
    return text


def synth(voice, text, path, rate="0", pitch="0"):
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = LIBDIR + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    env["RHVOICE_DATA_PATH"] = DATA
    env["RHVOICE_CONFIG_PATH"] = CONFDIR
    command = [ENGINE, "-p", voice, "-r", str(rate_percent(rate)), "-t", str(pitch_percent(pitch)),
               "-v", ENGINE_VOLUME, "-o", path]
    try:
        result = subprocess.run(command, input=text + "\n", text=True, env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90)
    except Exception as exc:
        return False, "engine error: %s" % (exc,)
    if os.path.exists(path) and os.path.getsize(path) > 44:
        return True, ""
    return False, (result.stderr or "")[-200:]


def scale(pcm, factor):
    """تكبير/تخفيض بسيط مع تحديد، قبل مرحلة الإخراج."""
    if abs(factor - 1.0) < 0.001:
        return pcm
    samples = array.array("h")
    samples.frombytes(pcm)
    for index, sample in enumerate(samples):
        value = int(sample * factor)
        if value > 32767:
            value = 32767
        elif value < -32768:
            value = -32768
        samples[index] = value
    return samples.tobytes()


def play(path):
    """بيشغّل الملف بأول أداة صوت متاحة، وبيرجع True لو نجح."""
    for command in (["paplay", path], ["aplay", "-q", path],
                    ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path]):
        tool = command[0]
        if not any(os.access(os.path.join(folder, tool), os.X_OK)
                   for folder in os.environ.get("PATH", "").split(":") if folder):
            continue
        try:
            result = subprocess.run(command, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, timeout=300)
        except Exception:
            continue
        if result.returncode == 0:
            return True
    log("NO PLAYER")
    return False


def main(argv):
    volume = DEFAULT_VOLUME
    rate = "0"
    pitch = "0"
    voice_ar = ""
    args = list(argv[1:])
    for flag in ("--volume", "--rate", "--pitch", "--voice"):
        if flag in args:
            position = args.index(flag)
            if position + 1 < len(args):
                if flag == "--volume":
                    volume = args[position + 1]
                elif flag == "--rate":
                    rate = args[position + 1]
                elif flag == "--pitch":
                    pitch = args[position + 1]
                elif args[position + 1].strip():
                    voice_ar = args[position + 1].strip()
            del args[position:position + 2]
    text = args[0] if args else sys.stdin.read()
    text = re.sub(r"<[^>]*>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    if not punctuation_on():
        # قبل خط المعالجة، لأن الخط بيحط حركات فمش هتتطابق بعد كده
        text = drop_punct_words(text)
    prepared = prepare(text)
    if prepared != text:
        log("PIPELINE %d -> %d chars" % (len(text), len(prepared)))
        text = re.sub(r"\s+", " ", prepared).strip()
    if not punctuation_on():
        stripped = MARKS.sub(" ", text)
        stripped = re.sub(r"\s+", " ", stripped).strip()
        if stripped != text:
            log("PUNCT stripped %d chars" % (len(text) - len(stripped)))
        text = stripped
        text = drop_punct_words(text)
    if not text:
        log("EMPTY")
        return 1
    if not os.path.exists(ENGINE):
        log("ENGINE MISSING %s" % ENGINE)
        return 1

    # الصوت العربي بيتاخد من اختيار المستخدم في نافذتنا (config/voice-ar) قبل أي حاجة،
    # لأن خدمة النطق بتحتفظ بقايمة الأصوات في الذاكرة ومش بتقرا الملف من جديد غير بعد إعادة تشغيل.
    chosen = active_voice()
    if chosen and os.path.isdir(os.path.join(DATA, "voices", chosen)):
        voice_ar = chosen
    if not voice_ar or not os.path.isdir(os.path.join(DATA, "voices", voice_ar)):
        voice_ar = active_voice()
    log("TEXT %r volume=%s rate=%s pitch=%s voice=%s" % (text, volume, rate, pitch, voice_ar))
    factor = volume_factor(volume)
    pieces = []
    params = None
    tempdir = tempfile.mkdtemp(prefix="fasih-")
    stage = fasih_loudness.Output(6.0) if fasih_loudness else None
    first = True
    count = 0
    try:
        for kind, part in split_runs(text):
            voice = voice_ar if kind == "ar" else english_voice()
            spoken = diacritize(part) if kind == "ar" else part
            for piece in chunks(spoken):
                count += 1
                path = os.path.join(tempdir, "seg%02d.wav" % count)
                ok, error = synth(voice, piece, path, rate, pitch)
                if not ok:
                    log("SEG %d voice=%s FAILED %s" % (count, voice, error))
                    continue
                with wave.open(path, "rb") as handle:
                    params = (handle.getnchannels(), handle.getsampwidth(), handle.getframerate())
                    pcm = handle.readframes(handle.getnframes())
                pcm = scale(pcm, factor)
                if stage is not None:
                    stage.trim_next = first
                    pcm = stage.process(pcm)
                first = False
                pieces.append(pcm)
                log("SEG %d voice=%s chars=%d" % (count, voice, len(piece)))
                try:
                    os.unlink(path)
                except OSError:
                    pass
    finally:
        for name in os.listdir(tempdir):
            try:
                os.unlink(os.path.join(tempdir, name))
            except OSError:
                pass
        try:
            os.rmdir(tempdir)
        except OSError:
            pass

    if stage is not None and pieces:
        pieces.append(stage.flush())
    if not pieces or params is None:
        log("NO AUDIO")
        return 1

    final = os.path.join(CACHE, "last.wav")
    try:
        os.makedirs(CACHE, exist_ok=True)
        with wave.open(final, "wb") as out:
            out.setnchannels(params[0])
            out.setsampwidth(params[1])
            out.setframerate(params[2])
            for piece in pieces:
                out.writeframes(piece)
    except OSError as exc:
        log("WRITE FAILED %s" % (exc,))
        return 1

    if os.environ.get("FASIH_SD_STDOUT") == "1":
        with open(final, "rb") as handle:
            sys.stdout.buffer.write(handle.read())
        log("OK segments=%d (stdout)" % count)
        return 0

    played = play(final)
    log("OK segments=%d played=%s volume=%s" % (count, played, volume))
    return 0 if played else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
