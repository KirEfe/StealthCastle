"""Звук Бора за порогом (02 В15) — бесшовная петля из живой записи CC0 (источники — Concepts/Audio/bor_src/SOURCES.md).
Синтез (удалён) автор забраковал: «белый шум». Здесь: кусок записи → срез низов (гул микрофона/ветра в
микрофоне, ниже 90 Гц) → хвост накладывается на начало (равная мощность) → средний уровень −26 дБ, пик не выше −3 дБ.
Стерео 44,1 кГц: для 3D-источника Unity сведёт в моно при импорте (Force To Mono), для 2D — останется простор.
Запуск: python -I bor_loop.py <вход.wav 44,1 кГц> <начало, с> <длина, с> <выход.wav> [--xf 3]
(mp3 → wav: ffmpeg -i in.mp3 -ar 44100 out.wav)
Склейка готовых петель в одну, по кругу (A → B → A…), с плавными переходами (решение автора 2026-12-04 — петли перемешиваются):
python -I bor_loop.py --mix <A.wav> <B.wav> … <выход.wav> [--xf 4]"""
import argparse
import sys

import numpy as np
import scipy.io.wavfile as wavfile
from scipy.signal import butter, sosfiltfilt

if "--mix" in sys.argv:
    args = [v for v in sys.argv[1:] if v != "--mix"]
    xf = 4.0
    if "--xf" in args:
        i = args.index("--xf"); xf = float(args[i + 1]); del args[i:i + 2]
    *srcs, out = args
    loops = []
    for p in srcs:
        sr, y = wavfile.read(p); loops.append(y.astype(np.float32) / 32768.0)
    f = int(xf * sr)
    k = np.linspace(0, np.pi / 2, f)[:, None]
    res = np.concatenate(loops)
    pos = 0
    for i, y in enumerate(loops):
        prev = loops[i - 1]  # предыдущая петля продолжается по кругу (её начало) и гаснет, эта — вступает
        res[pos:pos + f] = y[:f] * np.sin(k) + prev[:f] * np.cos(k)
        pos += len(y)
    wavfile.write(out, sr, (np.clip(res, -1, 1) * 32767).astype(np.int16))
    print(out, "%.1f с" % (len(res) / sr))
    sys.exit(0)

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("start", type=float); ap.add_argument("dur", type=float); ap.add_argument("out")
ap.add_argument("--xf", type=float, default=3.0, help="перекрытие петли, с")
ap.add_argument("--rms", type=float, default=-26.0, help="средний уровень, дБ")
ap.add_argument("--hp", type=float, default=90.0, help="срез низов, Гц")
a = ap.parse_args()

sr, x = wavfile.read(a.src)
x = x.astype(np.float32) / 32768.0
if x.ndim == 1: x = x[:, None]
s, n, f = int(a.start * sr), int(a.dur * sr), int(a.xf * sr)
seg = x[s:s + n + f]
seg = sosfiltfilt(butter(4, a.hp, "high", fs=sr, output="sos"), seg, axis=0)
head, tail = seg[:f].copy(), seg[n:n + f]
k = np.linspace(0, np.pi / 2, f)[:, None]
seg = seg[:n].copy()
seg[:f] = head * np.sin(k) + tail * np.cos(k)
seg *= 10 ** (a.rms / 20) / (np.sqrt(np.mean(seg ** 2)) + 1e-9)
peak = np.max(np.abs(seg)); lim = 10 ** (-3 / 20)
if peak > lim:  # мягкое ограничение только верхушек (редкая громкая птица)
    seg = np.tanh(seg / lim) * lim
wavfile.write(a.out, sr, (np.clip(seg, -1, 1) * 32767).astype(np.int16))
print(a.out, "%.1f с" % (n / sr), "пик до ограничения %.1f дБ" % (20 * np.log10(peak)))
