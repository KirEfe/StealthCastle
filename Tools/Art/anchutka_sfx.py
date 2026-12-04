"""Звуки Анчуток (02 В7, §9) — сведение из записей CC0 (Concepts/Audio/anchutka_src/, лицензия проверена на страницах
freesound.org; взяты публичные HQ-превью). Уютная игра: звуки мультяшные, нечеловеческие, сухие (без эха — эхо делает
звук призрачным и жутким, «за кадром» передаёт громкость и сторона 3D-звука).

1) «Стая заметила» → anchutka_voice_v*.wav (FX_AnchutkaVoice): пищалка Squeaky Toy (Qvantor, #882291) — три писка.
   Стая = несколько пищалок разной высоты вразнобой + лёгкий шорох листвы: «ага, нашли!», озорство, а не угроза.
2) «Замах» → anchutka_windup_v*.wav (FX_AnchutkaWindup): мультяшное «у-у-у» Classic Ghost Sound (mosaichorse, #541635)
   + свисток-слайд вверх Slide Whistle Up (Qvantor, #882280). Ускоряющееся воспроизведение — тон ползёт вверх, как
   заводится; резкий обрыв ровно к броску (MorokiProfile3D.anchutka.windup = 0,5 с). Почему: восходящий тон читается
   как «сейчас будет» без обучения, обрыв = бросок — игрок учится ловить окно для искры (§9).
Запуск: python -I anchutka_sfx.py <src_dir> <out_dir>   (нужен ffmpeg с rubberband в PATH)"""
import os
import subprocess
import sys
import tempfile

import numpy as np
import scipy.io.wavfile as wavfile
from scipy.signal import butter, sosfilt

SR = 44100
SQUEAKY = "squeaky_882291_qvantor_cc0.mp3"
GHOST = "ghost_541635_mosaichorse_cc0.mp3"
WHISTLE = "whistleup_882280_qvantor_cc0.mp3"

# «Стая заметила»: голоса (сдвиг полутонов, темп, где в миксе с, громкость); шорох — громкость
NOTICE = [
    dict(voices=[(0, 1.0, 0.0, 1.0), (4, 1.1, 0.18, 0.8), (-3, 0.95, 0.42, 0.7)], rustle=0.12, seed=1),
    dict(voices=[(2, 1.15, 0.0, 1.0), (6, 1.25, 0.10, 0.75), (-1, 1.05, 0.30, 0.8), (8, 1.3, 0.55, 0.6)], rustle=0.12, seed=2),
    dict(voices=[(-2, 0.9, 0.0, 1.0), (3, 1.0, 0.25, 0.85)], rustle=0.15, seed=3),
]
NOTICE_LEN = 1.9

# «Замах»: кусок призрака (с, с), его сдвиг тона, ускорение воспроизведения (с → до), громкость; свисток — громкость
WINDUP = [
    dict(ghost=(0.55, 1.45), ghost_st=3, speed=(1.4, 2.6), ghost_g=1.0, whistle_g=0.55),
    dict(ghost=(0.55, 1.45), ghost_st=5, speed=(1.6, 3.0), ghost_g=1.0, whistle_g=0.3),
    dict(ghost=(2.2, 3.0), ghost_st=2, speed=(1.4, 2.4), ghost_g=0.8, whistle_g=0.8),
]
WINDUP_LEN = 0.45     # чуть короче замаха 0,5 с: обрыв звука — сигнал «бросок»


def load(path, semitones=0.0, tempo=1.0, a=None, b=None):
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "seg.wav")
        af = []
        if a is not None:
            af.append(f"atrim={a}:{b},asetpts=N/SR/TB")
        if semitones or tempo != 1.0:
            af.append(f"rubberband=pitch={2 ** (semitones / 12):.4f}:tempo={tempo}:formant=preserved")
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", path]
        if af:
            cmd += ["-af", ",".join(af)]
        subprocess.run(cmd + ["-ac", "1", "-ar", str(SR), out], check=True)
        _, x = wavfile.read(out)
    x = x.astype(np.float64) / 32768.0
    return x / max(np.max(np.abs(x)), 1e-6)


def varispeed(x, s0, s1, n_out):
    """Воспроизведение с ускорением s0 → s1: тон и темп растут вместе (как заводится пружина)"""
    rate = np.linspace(s0, s1, n_out)
    pos = np.cumsum(rate)
    pos = pos[pos < len(x) - 1]
    return np.interp(pos, np.arange(len(x)), x)


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)


def rustle(rng, n):
    t = np.arange(n) / SR
    hiss = band(rng.standard_normal(n), 2500, 8000)
    swell = sum(a * np.exp(-((t - c) / w) ** 2) for c, w, a in ((0.15, 0.12, 1.0), (0.55, 0.2, 0.6)))
    r = hiss * swell
    return r / max(np.max(np.abs(r)), 1e-6)


def fit(x, n, fade_in=0.005, fade_out=0.15):
    out = np.zeros(n); L = min(len(x), n); out[:L] = x[:L]
    fi, fo = int(fade_in * SR), int(fade_out * SR)
    out[:fi] *= np.linspace(0, 1, fi); out[-fo:] *= np.linspace(1, 0, fo)
    return out / max(np.max(np.abs(out)), 1e-6) * 0.7          # пик −3 дБ


def notice(src, v):
    rng = np.random.default_rng(v["seed"])
    n = int(NOTICE_LEN * SR); mix = np.zeros(n)
    for st, tempo, at, g in v["voices"]:
        x = load(os.path.join(src, SQUEAKY), st, tempo)
        k = int(at * SR); L = min(len(x), n - k); mix[k:k + L] += g * x[:L]
    mix /= max(np.max(np.abs(mix)), 1e-6)
    mix += v["rustle"] * rustle(rng, n)
    return fit(mix, n, fade_out=0.25)


def windup(src, v):
    n = int(WINDUP_LEN * SR)
    a, b = v["ghost"]
    g = varispeed(load(os.path.join(src, GHOST), v["ghost_st"], 1.0, a, b), *v["speed"], n)
    w = load(os.path.join(src, WHISTLE), 0, 1.0, 0.0, 0.6)
    mix = np.zeros(n)
    mix[:len(g)] += v["ghost_g"] * g[:n]
    L = min(len(w), n); mix[:L] += v["whistle_g"] * w[:L]
    mix *= np.linspace(0.6, 1.0, n)                               # нарастает к броску
    return fit(mix, n, fade_in=0.02, fade_out=0.006)              # обрыв, а не затухание


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    for name, items, fn in (("anchutka_voice", NOTICE, notice), ("anchutka_windup", WINDUP, windup)):
        for i, v in enumerate(items, 1):
            p = os.path.join(out, f"{name}_v{i}.wav")
            wavfile.write(p, SR, (np.clip(fn(src, v), -1, 1) * 32767).astype(np.int16))
            print("ok", p)
