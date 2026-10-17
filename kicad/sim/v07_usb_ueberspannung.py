"""V-07: USB-Eingang bei Überspannung (defektes oder nicht normgerechtes Netzteil) – Rev C, 17.10.2026.

Ziel: Ein Netzteil, das ohne PD-Aushandlung bis 20 V (+5 %) liefert, darf nichts beschädigen. Lösung nur mit Basic-Teilen
(Z-Dioden und TL431 gibt es bei JLCPCB nicht als Basic): Spannungsteiler so bemessen, dass die Gate-Spannungen der
Schalt-FETs auch bei 21 V unter ±12 V bleiben, und der Klemmanschluss VP des ESD-Bausteins U1 nicht mehr an VBUS.
  ALT  R3 220 kΩ, C3 470 nF, R5 10 kΩ  (VGS Q2/Q3 = 0,82 · VBUS, VGS Q4 = 0,91 · VBUS)
  NEU  R3 1 MΩ,   C3 100 nF, R5 150 kΩ (VGS Q2/Q3 = 0,50 · VBUS, VGS Q4 = 0,40 · VBUS),
       Dämpfung R 1 Ω + C 4,7 µF 50 V an VBUS (gegen Überschwingen beim Stecken; 4,7 µF bei 20 V wirksam ≈ 2,5 µF)
Grenzwerte (Datenblätter): AO3401A VGS ±12 V, VDS −30 V; AO3400A VGS ±12 V, VDS 30 V; B5819W 40 V; LMR43610 36 V;
SRV05-4 VP 5 V Arbeitsspannung (daher an 3V3_CORE). Kabel 1 µH / 0,1 Ω (Einschalt-Überschwingen beim Stecken).
USB 2.0: Einschaltladung ≤ 50 µC (10 µF bei 5 V) in den ersten ms.

Aufruf mit dem KiCad-Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 -I kicad/sim/v07_usb_ueberspannung.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs
from v05_revc_bloecke import models, nfet, pfet

C3NEU = '100n'
VAR = {'ALT': dict(r3='220k', c3='470n', r5='10k', snub=False),
       'NEU': dict(r3='1Meg', c3=C3NEU, r5='150k', snub=True)}


def path(v, vth_p=-0.9, vth_n=1.05, vbat=None):
    bat = f"Vbat bat 0 {vbat}\nDbat bat vin B5819\n" if vbat else ''
    return (models(vth_n=vth_n, vth_p=vth_p)
            + "Lcab src vb1 1u\nRcab vb1 vbus 0.1\nC2 vbus 0 1u\n" + ("Rsn vbus sn 1\nCsn sn 0 2.5u\n" if v["snub"] else "")
            + pfet('2', 'vbus', 'g', 'cs') + pfet('3', 'vbp', 'g', 'cs')
            + f"C3 g cs {v['c3']}\nR4 g cs 1Meg\nR3 g d4 {v['r3']}\nC4 g vbp 10n\n"
            + f"R5 vbus g4 {v['r5']}\nR6 g4 0 100k\n" + nfet('4', 'd4', 'g4', '0')
            + "C5 vbp 0 4.7u\nD4 vbp vin B5819\n"
            + "C1 vin c1n 47u\nRc1 c1n 0 0.3\nC6 vin 0 8u\nC7 vin 0 100n\n" + bat
            + "Bbuck vin 0 I = 2.0/max(V(vin),3.5) * 0.5 * (1 + tanh((V(vin) - 3.5) / 0.05))\n")


def stress(t):
    v = {k: ngs.vec(k) for k in ('time', 'vbus', 'g', 'cs', 'vbp', 'vin', 'g4', 'd4')}
    k0 = 0
    vgs23 = max(abs(a - b) for a, b in zip(v['g'], v['cs']))
    vds2 = max(abs(a - b) for a, b in zip(v['vbus'], v['cs']))
    vds3 = max(abs(a - b) for a, b in zip(v['vbp'], v['cs']))
    return dict(vbus=max(v['vbus']), vgs23=vgs23, vgs4=max(v['g4']), vds=max(vds2, vds3), vds4=max(v['d4']),
                vbp=max(v['vbp']), vin=max(v['vin']), vin_end=v['vin'][-1], vbp_end=v['vbp'][-1])


def fmt(r):
    bad = []
    if r['vgs23'] > 12: bad.append('VGS Q2/Q3 > 12 V')
    if r['vgs4'] > 12: bad.append('VGS Q4 > 12 V')
    if r['vds'] > 30 or r['vds4'] > 30: bad.append('VDS > 30 V')
    if r['vin'] > 36: bad.append('VIN_SYS > 36 V')
    if r['vbp'] - 0 > 40: bad.append('D4 > 40 V')
    return (f"VBUS max {r['vbus']:5.1f} V | VGS Q2/Q3 {r['vgs23']:5.2f} V | VGS Q4 {r['vgs4']:5.2f} V | VDS max {max(r['vds'], r['vds4']):5.1f} V"
            f" | VIN_SYS max {r['vin']:5.1f} V  -> " + ('; '.join(bad) if bad else 'ok'))


def main():
    print('V-07  USB-Überspannung (Grenzen: VGS ±12 V, VDS 30 V, VIN_SYS 36 V)')
    for name, v in VAR.items():
        print(f'\n[{name}] R3 {v["r3"]}, C3 {v["c3"]}, R5 {v["r5"]}')
        # 1) Normalbetrieb: Einstecken 5 V und 4,4 V (USB-Minimum am Gerät), Einschaltladung, Spannungsabfall bei 0,5 A
        for vb in (4.4, 5.0, 5.25):
            for vth in (-0.5, -1.3):
                ngs.run(f"* norm\nVs src 0 PWL(0 0 100u {vb})\n{path(v, vth)}\n.options method=gear\n.tran 10u 300m uic\n")
                t, i = ngs.vec('time'), [-x for x in ngs.vec('vs#branch')]
                q1 = sum(0.5 * (i[k] + i[k + 1]) * (t[k + 1] - t[k]) for k in range(len(t) - 1) if t[k] < 1.1e-3)
                vin = ngs.vec('vin'); t4 = next((a for a, b in zip(t, vin) if b > 3.6), None)
                imax = max(i[k] for k in range(len(t)) if vin[k] < 3.4) if any(x < 3.4 for x in vin) else 0
                vgs = ngs.vec('cs')[-1] - ngs.vec('g')[-1]
                drop = ngs.vec('vbus')[-1] - ngs.vec('vbp')[-1]
                iload = 2.0 / max(vin[-1], 3.5)
                print(f"  {vb:4.2f} V VGS(th) {vth:+.1f}: Ladestrom {imax * 1e3:4.0f} mA, Ladung 1. ms {q1 * 1e6:4.1f} µC, "
                      f"VIN_SYS {vin[-1]:4.2f} V, ≥ 3,6 V nach {t4 * 1e3 if t4 else float('nan'):5.1f} ms, VGS Q2/Q3 {vgs:4.2f} V, "
                      f"Abfall Q2+Q3 {drop * 1e3:4.0f} mV bei {iload * 1e3:3.0f} mA")
        # 2) Defektes Netzteil: 20 V / 21 V beim Einstecken (Sprung 1 µs, Kabelüberschwingen), mit/ohne 12 V
        for vb in (20.0, 21.0):
            for vbat in (None, 14.0):
                if vbat and vb == 20.0: continue
                ngs.run(f"* hot\nVs src 0 PWL(0 0 1u {vb})\n{path(v, -1.3, 0.65, vbat)}\n.options method=gear\n.tran 0.2u 200m uic\n")
                r = stress(None)
                print(f"  Einstecken {vb:4.1f} V{' + 14 V Batterie' if vbat else '':17}: {fmt(r)}")
        # 3) Netzteil läuft mit 5 V und springt auf 21 V (100 µs)
        ngs.run(f"* jump\nVs src 0 PWL(0 0 100u 5 150m 5 150.1m 21)\n{path(v, -1.3, 0.65)}\n.options method=gear\n.tran 10u 300m uic\n")
        print(f"  Betrieb 5 V -> 21 V in 100 µs          : {fmt(stress(None))}")
    # 4) Rückspeisung (unverändert gefordert, P-05): 14,8 V an VIN_SYS, USB offen
    v = VAR['NEU']
    ngs.run("* back\n" + models() + "Vin vin 0 14.8\nD4 vbp vin B5819\n" + pfet('2', 'vbus', 'g', 'cs') + pfet('3', 'vbp', 'g', 'cs')
            + f"C3 g cs {v['c3']}\nR4 g cs 1Meg\nR3 g d4 {v['r3']}\nC4 g vbp 10n\nR5 vbus g4 {v['r5']}\nR6 g4 0 100k\n"
            + nfet('4', 'd4', 'g4', '0') + "C5 vbp 0 4.7u\nRvb vbus 0 100k\n.op\n")
    print(f"\n[NEU] 14,8 V an VIN_SYS, USB offen: VBUS {ngs.vec('vbus')[0] * 1e3:.3f} mV (P-05)")
    # 5) ESD 8 kV Kontakt (IEC 61000-4-2, 150 pF / 330 Ω) auf VBUS ohne Klemmdiode an VBUS: nur C2 1 µF
    ngs.run("* esd\n" + models() + "Ce chg 0 150p IC=8000\nSesd chg x sw 0 SWM\nVsw sw 0 PWL(0 0 1n 1)\n.model SWM SW(Ron=1 Roff=1e12 Vt=0.5)\n"
            "Re x vbus 330\nLs vbus vb2 5n\nC2 vb2 0 1u\nRsn vb2 sn 1\nCsn sn 0 4.7u\nRl vb2 0 1k\n.tran 0.1n 2u uic\n")
    print(f"[NEU] ESD 8 kV auf VBUS (C2 1 µF + Dämpfung, keine Klemmdiode): VBUS max {max(ngs.vec('vb2')):.2f} V")


if __name__ == '__main__':
    main()
