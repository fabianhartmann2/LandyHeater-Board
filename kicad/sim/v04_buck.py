"""V-04: 3,3-V-Buck nach Bauteiltausch (17.10.2026) mit ngspice (libngspice aus KiCad).

Rev C (17.10.2026): D2 SS210, C26 2,2 µF X7R 1206 (wirksam ≈ 1,3 µF bei 13,5 V), C6 + C28 je 4,7 µF 50 V X7R 1206
(wirksam je ≈ 2,5 µF), Ausgang C10/C11/C29–C31 je 4,7 µF 50 V X7R 1206 (wirksam je 3,8 µF) + C12/C13 22 µF X5R 25 V
(wirksam je 12 µF) = 43 µF. Abschnitt 3 (eFuse-Teiler) entfällt in Rev C (U2 entfernt).
L1 Rev C: FNR5040S8R2MT 8,2 µH ±20 %, DCR max 62 mΩ, Isat min 2,7 A (TI Tab. 9-2; Welligkeit 20–40 %).

Vergleich
  ALT  LMR43620MSC3RPERQ1, 2,2 MHz, L1 2,2 µH FAUL0420-2R2MT (bisheriger Stand)
  NEU  LMR43610MB3RPER,   1,0 MHz, L1 6,8 µH FAUL0420-6R8MT (getauscht); C26 1 µF/50 V X7R statt 100 nF
       (wirksam ≈ 0,6 µF bei 13,5 V), damit die Störspannung bei 1 MHz (Mittelwelle) nicht steigt
Modell: Leistungsstufe Zyklus für Zyklus mit idealen Schaltern und ungünstigen Datenblattwerten (RDSON-HS/LS max,
L −20 %, DCR max), Tastgrad so geregelt, dass VOUT = 3,3 V (offener Regelkreis, eingeschwungen). Die interne
Kompensation (Lastsprungverhalten) ist nicht nachgebildet – TI gibt sie nur für Bauteilwerte im Bereich der Tabellen
9-1…9-4 frei; das wird gesondert geprüft.
Eingang wie V-01: Batterie – Netznachbildung (LISN 5 µH / 50 Ω, CISPR 25) – SS16 – C26 – FB1 – C1/C6/C7 – Buck.
Ausgang: C10–C13 4 × 22 µF X7R 16 V (DC-Bias bei 3,3 V: je 11 µF angenommen, ungünstig), Last als Widerstand.
Zusätzlich: USB-Spannungsfenster des eFuse-Teilers R3/R4/R5 (alt 28,7 kΩ, neu 30 kΩ) in den Toleranzecken.

Aufruf mit dem KiCad-Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 -I kicad/sim/v04_buck.py
"""
import cmath, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs

VOUT = 3.3
VARIANTS = {
    # Name: fsw, L nominal, DCR max, RDSON HS max, RDSON LS max, IPEAK-Grenze min, Isat L, Grenzstrom Bauteil
    'ALT LMR43620 2,2 MHz 2,2 µH': dict(fsw=2.2e6, L=2.2e-6, dcr=0.058 * 1.2, rhs=0.130, rls=0.075, ipk=2.8, isat=4.5, inom=2.0, c26='100n'),
    'NEU LMR43610 1,0 MHz 6,8 µH': dict(fsw=1.0e6, L=6.8e-6, dcr=0.175 * 1.2, rhs=0.260, rls=0.140, ipk=1.4, isat=2.4, inom=1.0, c26='0.6u'),
    'NEU ohne C26-Änderung (100 nF)': dict(fsw=1.0e6, L=6.8e-6, dcr=0.175 * 1.2, rhs=0.260, rls=0.140, ipk=1.4, isat=2.4, inom=1.0, c26='100n'),
    'Rev C LMR43610 6,8 µH (Basic-C)': dict(fsw=1.0e6, L=6.8e-6, dcr=0.175 * 1.2, rhs=0.260, rls=0.140, ipk=1.4, isat=2.4, inom=1.0, c26='1.3u',
                                     d2='SS210', c6='5u', cout='43u'),
    'Rev C LMR43610 8,2 µH FNR5040S': dict(fsw=1.0e6, L=8.2e-6, dcr=0.062 * 1.2, rhs=0.260, rls=0.140, ipk=1.4, isat=2.7, inom=1.0, c26='1.3u',
                                     d2='SS210', c6='5u', cout='43u'),
}
# LMR43620 RDSON aus SNVSBE0H 7.5 (max 130/75 mΩ), LMR43610 aus SNVSBY5B 7.5 (max 260/140 mΩ).
# IPEAKMAX min: LMR43620 2,8 A, LMR43610 1,4 A.  Isat aus LCSC/Datenblatt Cjiang FAUL0420 (2R2: 4,5 A, 6R8: 2,4 A).

INPUT = """
.model SS16 D(IS=5e-6 N=1.1 RS=0.06 BV=60 IBV=0.5m CJO=150p)
.model SS210 D(IS=2e-6 N=1.2 RS=0.08 BV=100 IBV=0.5m CJO=150p)
* Netznachbildung CISPR 25: 5 µH Leitung, Messzweig 0,1 µF + 50 Ohm (Messwert V(meas)), 1 kOhm parallel
Vbat bat 0 {vbat}
Llisn bat j1 5u
Rlisn_d bat j1 1k
Cm j1 m1 0.1u
Rmeas m1 0 50
D2 j1 p12 {d2}
C26 p12 0 {c26}
RFB p12 f1 0.15
LFB f1 vin 1u
RFBhf f1 vin 600
C1 vin c1n 47u IC={vbat}
RC1 c1n 0 0.3
C6 vin c6n {c6}
RC6 c6n 0 5m
C7 vin 0 100n
"""


def stage(v, D):
    T = 1 / v['fsw']; ton = D * T
    L = v['L'] * 0.8                       # −20 % Toleranz (größere Welligkeit)
    return (f"""
.model SWH SW(Ron={v['rhs']} Roff=1e6 Vt=0.5 Vh=0)
.model SWL SW(Ron={v['rls']} Roff=1e6 Vt=0.5 Vh=0)
Vg g 0 PULSE(0 1 0 2n 2n {ton - 2e-9} {T})
Vgb gb 0 PULSE(1 0 0 2n 2n {ton - 2e-9} {T})
Vih vin vh 0
S1 vh sw g 0 SWH
S2 sw 0 gb 0 SWL
Ll sw l1 {L} IC={{iload}}
Rdcr l1 out {v['dcr']}
* Ausgang wirksam (Rev B 4 × 22 µF X7R je 11 µF; Rev C 43 µF), 5 mΩ, 0,5 nH
Co out co1 {v.get('cout', '44u')} IC={VOUT}
Rco co1 co2 1.25m
Lco co2 0 0.125n
Rload out 0 {{rload}}
""")


def run(v, vbat, iload, D):
    T = 1 / v['fsw']
    net = (INPUT.format(vbat=vbat, c26=v['c26'], d2=v.get('d2', 'SS16'), c6=v.get('c6', '6u')) + stage(v, D).format(iload=iload, rload=VOUT / iload)
           + f".options method=gear reltol=1e-4\n.tran {T / 400} {400 * T} {300 * T} {T / 400} uic\n")
    ngs.run(f"* buck\n{net}")
    return {k: ngs.vec(k) for k in ('time', 'out', 'vin', 'm1', 'll#branch', 'vih#branch')}


def settle(v, vbat, iload):
    """Tastgrad iterieren, bis VOUT im eingeschwungenen Zustand 3,30 V ± 5 mV ist."""
    vin_est = vbat - 0.45 - 0.15 * iload * VOUT / vbat
    D = (VOUT + iload * (v['dcr'] + v['rls'])) / (vin_est - iload * (v['rhs'] - v['rls']))
    for _ in range(6):
        r = run(v, vbat, iload, D)
        n = len(r['time']); k0 = n * 3 // 4
        vo = sum(r['out'][k0:]) / (n - k0)
        if abs(vo - VOUT) < 0.005: break
        D *= VOUT / vo
    return r, D


def dft(t, y, f):
    """Amplitude der Frequenzkomponente f über ganze Perioden am Ende der Messung (Trapez auf unregelmäßigem Raster)."""
    T = 1 / f; tend = t[-1]; n_per = int((tend - t[0]) / T * 0.5); t0 = tend - n_per * T
    acc = 0j
    for k in range(len(t) - 1):
        if t[k] < t0: continue
        dt = t[k + 1] - t[k]; tm = 0.5 * (t[k] + t[k + 1]); ym = 0.5 * (y[k] + y[k + 1])
        acc += ym * cmath.exp(-2j * math.pi * f * tm) * dt
    return abs(acc) * 2 / (n_per * T)


def pp(t, y, frac=0.25):
    n = len(t); k0 = int(n * (1 - frac)); s = y[k0:]
    return max(s) - min(s), max(s), min(s)


def main():
    print('1) Leistungsstufe (ungünstige Werte), eingeschwungen, VOUT 3,30 V')
    print(f"{'Variante':30} {'VBAT':>5} {'IOUT':>6} {'D':>6} {'ΔIL pp':>8} {'Welligk.':>8} {'IL max':>7} {'Grenze':>7} {'Isat':>5} "
          f"{'VOUT pp':>8} {'VIN_SYS':>8} {'η':>6}")
    emi = {}
    for name, v in VARIANTS.items():
        cases = ((13.5, 0.65),) if 'ohne' in name else ((10.0, 0.65), (13.5, 0.65), (14.8, 0.65), (16.0, 0.65), (13.5, 1.0))
        for vbat, iload in cases:
            r, D = settle(v, vbat, iload)
            t = r['time']
            dil, ilmax, _ = pp(t, r['ll#branch'])
            dvo, _, _ = pp(t, r['out'])
            n = len(t); k0 = n * 3 // 4
            vin = sum(r['vin'][k0:]) / (n - k0)
            pin = sum(a * b for a, b in zip(r['vin'][k0:], r['vih#branch'][k0:])) / (n - k0)
            eta = VOUT * iload / pin if pin > 0 else float('nan')
            ok = 'ok' if ilmax < v['ipk'] and ilmax < v['isat'] else 'GRENZE'
            print(f"{name:30} {vbat:5.1f} {iload:5.2f}A {D:6.3f} {dil * 1e3:6.0f}mA {dil / v['inom'] * 100:6.0f} % {ilmax:6.2f}A "
                  f"{v['ipk']:6.1f}A {v['isat']:4.1f}A {dvo * 1e3:6.1f}mV {vin:7.2f}V {eta * 100:5.1f}%  {ok}")
            if vbat == 13.5 and iload == 0.65:
                emi[name] = (v['fsw'], [(h, dft(t, r['m1'], h * v['fsw'])) for h in (1, 2, 3, 5)])
    print('\n   Welligkeit = ΔIL / Nennstrom des Bauteils (TI: 20–40 %, mind. 10 %)')

    print('\n2) Störspannung an der 12-V-Leitung (LISN 50 Ohm), 13,5 V, 0,65 A – Schmalband, ohne Spread Spectrum')
    print(f"{'Variante':30} {'Harmonische':>12} {'f':>9} {'U':>10} {'dBµV':>7}  Rundfunkband")
    for name, (fsw, lines) in emi.items():
        for h, a in lines:
            f = h * fsw
            band = 'MW/AM 0,53–1,71 MHz' if 0.53e6 <= f <= 1.71e6 else ('KW' if f > 2.3e6 else ('MW' if f < 1.71e6 else '–'))
            print(f"{name:30} {h:>12} {f / 1e6:7.2f}M {a * 1e6:8.1f}µV {20 * math.log10(max(a, 1e-12) / 1e-6):6.1f}  {band}")

    return
    print('\n3) USB-Spannungsfenster eFuse U2 (Teiler R3 / R4 / R5, Schwellen 1,183–1,223 V, Widerstände ±1 %)')
    for r5 in (28.7e3, 30e3):
        res = []
        for vth_r in (1.183, 1.223):
            for tol in (-0.01, 0.01):
                net = (f"* div\nVb vb 0 1\nR3 vb en {100e3 * (1 - tol)}\nR4 en ov {10e3 * (1 + tol)}\nR5 ov 0 {r5 * (1 + tol)}\n.op\n")
                ngs.run(net)
                k_en, k_ov = ngs.vec('en')[0], ngs.vec('ov')[0]
                res.append((vth_r / k_en, vth_r / k_ov))
        uv = [a for a, _ in res]; ov = [b for _, b in res]
        print(f"   R5 {r5 / 1e3:4.1f} kΩ: Einschalten über {min(uv):.2f}…{max(uv):.2f} V, Abschalten über {min(ov):.2f}…{max(ov):.2f} V "
              f"(USB 4,75–5,25 V, am Gerät ≥ 4,4 V)")


if __name__ == '__main__':
    main()
