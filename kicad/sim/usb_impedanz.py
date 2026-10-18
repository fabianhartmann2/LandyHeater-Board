"""USB-Paar (Y-03, 90 Ω differentiell): Leiterbreite/Abstand auf L1 über L2-GND für den Projekt-Lagenaufbau
(JLC04161H-7628: Prepreg 7628 0,2104 mm, εr 4,4; Außenkupfer 35 µm; Lötstopplack ≈ 15 µm, εr 3,8).

Rechnet mit dem 2D-Feldlöser sim/usb_impedanz.c (wird nach build/ übersetzt). Kontrolle des Lösers: Einzelleitung
0,35 mm gegen Hammerstad-Jensen (mit Dickenkorrektur).
Aufruf: python3 sim/usb_impedanz.py [w s ...]   (ohne Argumente: Variantenliste unten)
"""
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(HERE, '..', 'build', 'usb_impedanz')
H, ER, T, TM, ERM = 0.2104, 4.4, 0.035, 0.015, 3.8


def build():
    os.makedirs(os.path.dirname(EXE), exist_ok=True)
    subprocess.run(['cc', '-O3', '-o', EXE, os.path.join(HERE, 'usb_impedanz.c'), '-lm'], check=True)


def fd(w, s, tm=TM, erm=ERM):
    out = subprocess.run([EXE, str(w), str(s), str(H), str(ER), str(T), str(tm), str(erm)], capture_output=True,
                         text=True, check=True).stdout.split()
    return float(out[0])


def hammerstad(w, h=H, t=T, er=ER):
    u, t_ = w / h, t / h
    du1 = t_ / math.pi * math.log(1 + 4 * math.e / (t_ * (1 / math.tanh(math.sqrt(6.517 * u))) ** 2))
    dur = 0.5 * (1 + 1 / math.cosh(math.sqrt(er - 1))) * du1

    def z01(u):
        f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
        return 60 * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))

    def ee(u):
        a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
        b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
        return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    u1, ur = u + du1, u + dur
    return z01(ur) / math.sqrt(ee(ur) * (z01(u1) / z01(ur)) ** 2)


if __name__ == '__main__':
    build()
    args = [float(a) for a in sys.argv[1:]]
    cases = list(zip(args[::2], args[1::2])) or [(0.24, 0.15), (0.26, 0.15), (0.27, 0.15), (0.28, 0.15),
                                                 (0.30, 0.15), (0.30, 0.20), (0.32, 0.20)]
    with ThreadPoolExecutor(8) as ex:
        se = ex.submit(lambda: fd(0.35, 2.0, 0, 1) / 2)
        res = list(ex.map(lambda c: (c, fd(*c), fd(*c, 0, 1)), cases))
    print(f'Kontrolle Einzelleitung 0,35 mm ohne Lack: Feldlöser {se.result():.1f} Ω, Hammerstad-Jensen {hammerstad(0.35):.1f} Ω')
    print('Breite  Abstand  Zdiff mit Lack  ohne Lack')
    for (w, s), z, z0 in res:
        print(f'{w:5.3f}  {s:5.3f}    {z:6.1f} Ω      {z0:6.1f} Ω')
