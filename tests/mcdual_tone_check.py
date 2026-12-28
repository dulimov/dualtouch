#!/usr/bin/env python3
"""Проверка каналов для Dual Minecraft Touch.

Читает сырой stereo s16le из parec (monitor физического HDMI-sink) и считает
амплитуду тонов 440 Гц (левая половина тестового сигнала) и 880 Гц (правая)
в каждом канале через алгоритм Гёрцеля. Без numpy и прочих зависимостей.

Ожидание при mono-sink игрока 1 (mix L+R -> только FL):
    FL: 440 есть, 880 есть   FR: оба тона практически нулевые
Игрок 2 — зеркально.

Код возврата 1 при несоответствии, чтобы тест был доказательством, а не отчётом.
"""
import argparse
import math
import struct
import sys

FREQS = (440.0, 880.0)


def goertzel(samples, rate, freq):
    n = len(samples)
    if n == 0:
        return 0.0
    k = int(0.5 + (n * freq) / rate)
    w = (2.0 * math.pi * k) / n
    coeff = 2.0 * math.cos(w)
    s0 = s1 = s2 = 0.0
    for x in samples:
        s0 = x + coeff * s1 - s2
        s2, s1 = s1, s0
    power = s1 * s1 + s2 * s2 - coeff * s1 * s2
    return math.sqrt(max(power, 0.0)) / n


def read_channels(path, channels=2):
    raw = open(path, 'rb').read()
    count = len(raw) // 2
    data = struct.unpack('<%dh' % count, raw[:count * 2])
    left = [d / 32768.0 for d in data[0::channels]]
    right = [d / 32768.0 for d in data[1::channels]]
    return left, right


def amplitude(mono, rate):
    return [goertzel(mono, rate, f) for f in FREQS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--expect', choices=('fl', 'fr'), required=True)
    ap.add_argument('--rate', type=int, default=48000)
    # Порог снят по живому измерению: полезный тон ~4.4e-3, протечка 0.0
    ap.add_argument('--min-signal', type=float, default=0.002)
    ap.add_argument('--max-leak', type=float, default=0.0003)
    args = ap.parse_args()

    left, right = read_channels(args.raw)
    fl = amplitude(left, args.rate)
    fr = amplitude(right, args.rate)
    print('  FL 440=%.5f 880=%.5f' % (fl[0], fl[1]))
    print('  FR 440=%.5f 880=%.5f' % (fr[0], fr[1]))

    hot, cold = (fl, fr) if args.expect == 'fl' else (fr, fl)
    hot_name, cold_name = ('FL', 'FR') if args.expect == 'fl' else ('FR', 'FL')
    ok = True
    for name, value in zip(FREQS, hot):
        if value < args.min_signal:
            print('  FAIL: %s %.0fГц не найден (%.5f < %.5f)' % (hot_name, name, value, args.min_signal))
            ok = False
    for name, value in zip(FREQS, cold):
        if value > args.max_leak:
            print('  FAIL: %s %.0fГц просачивается (%.5f > %.5f)' % (cold_name, name, value, args.max_leak))
            ok = False
    print('  RESULT: %s (mix L+R в %s, %s чист)' % ('PASS' if ok else 'FAIL', hot_name, cold_name))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
