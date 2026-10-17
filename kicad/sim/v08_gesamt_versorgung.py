"""V-08: Gesamtsimulation der Versorgung Rev C (Endstand 17.10.2026) – alle Quellen, Schutz, Buck und Lasten gemeinsam.

Zusammengesetzt aus den Einzelnachweisen (gleiche Modelle und Werte):
  12 V   J1 – D1 SMBJ18CA – D2 SS210 – C26 2,2 µF – FB1 – VIN_SYS (C1 47 µF Elko, C6 + C28, C7)          V-01
  USB    VBUS (Kabel 1 µH) – C2, R47/C32 – Q2/Q3 (R3 1 MΩ, R4 1 MΩ, C3 100 nF, C4 10 nF, Q4, R5/R6) – C5 – D4  V-07
  Buck   LMR43610, gemitteltes Modell der Spitzenstromregelung, fc 15 kHz (ungünstig), L1 8,2 µH −20 %,
         43 µF wirksam, UVLO Start 3,6 V / Abschalten 3,0 V (Hysterese)                                                   V-06
  Lasten ESP32 an 3V3_CORE: 80 mA Grundlast, WLAN-Sendebursts 0,45 A (2 ms alle 10 ms);
         1-Wire 4,5 mA; Ring-LED-Stromquelle Q13/Q14 (61 Ω, MMBT5401) an VIN_SYS, eingeschaltet               V-05 B
Geprüft je Szenario: 3V3_CORE 3,0–3,6 V (P-06), VIN_SYS ≤ 36 V, keine Rückspeisung nach VBUS bzw. J1 (P-05),
Ring-LED-Strom (B-03).

Aufruf mit dem KiCad-Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 -I kicad/sim/v08_gesamt_versorgung.py
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs
from v05_revc_bloecke import models, nfet, pfet

FSW, L, RL, COUT, VREF, ILIM, FC = 1.0e6, 8.2e-6 * 0.8, 0.062 * 1.2, 43e-6, 3.3, 1.4, 15e3
RD = (29.2 - 22.1) / 20.5


def board(vbat_src, vusb_src):
    kp = 2 * math.pi * FC * COUT
    ki = kp * 2 * math.pi * FC / 4
    kin = L * 2 * math.pi * FSW / 5
    dil = f"(V(out)*(1-V(out)/max(V(vin),V(out)+0.05))/({L}*{FSW}))"
    duty = f"min(0.98, max(0, (V(out) + i(Vil)*{RL} + {kin}*(V(iavg) - i(Vil))) / max(V(vin), 0.1)))"
    return models() + f"""
.model ZTVS D(IS=1e-12 N=1 BV=22.1 IBV=1m RS={RD:.4f} CJO=2n)
.model SS210 D(IS=2e-6 N=1.2 RS=0.08 BV=100 IBV=0.5m CJO=150p)
* ---- 12 V: Quelle (Batterie/Leitung), D1, D2, C26, FB1, Eingangskondensatoren
{vbat_src}
D1a in t1 ZTVS
D1b 0 t1 ZTVS
VD2 in d2a 0
D2 d2a p12 SS210
C26 p12 0 1.3u
RFB p12 f1 0.15
LFB f1 vin 1u
RFBhf f1 vin 600
C1 vin c1n 47u
RC1 c1n 0 0.3
C6 vin 0 5u
C7 vin 0 100n
* ---- USB: Kabel, C2, Dämpfung, Q2/Q3/Q4, C5, D4
{vusb_src}
Lcab usrc vb1 1u
Rcab vb1 vbus 0.1
Rvbleak vbus 0 1Meg
C2 vbus 0 1u
Rsn vbus sn 1
Csn sn 0 3u
""" + pfet('2', 'vbus', 'g', 'cs') + pfet('3', 'vbp', 'g', 'cs') + """C3 g cs 100n
R4 g cs 1Meg
R3 g d4 1Meg
C4 g vbp 10n
R5 vbus g4 150k
R6 g4 0 100k
""" + nfet('4', 'd4', 'g4', '0') + f"""C5 vbp 0 4.7u
D4 vbp vin B5819
* ---- Buck LMR43610 (gemittelt), Freigabe über UVLO (3,6 V Start, 3,0 V Betrieb)
* UVLO mit Hysterese wie im Datenblatt: Start bei VIN 3,6 V, Abschalten unter 3,0 V (Schalter mit Vt 3,3 V / Vh 0,3 V)
.model SWUV SW(Ron=1 Roff=1e9 Vt=3.3 Vh=0.3)
Vone one 0 1
Suv one enr vin 0 SWUV
Rpd enr 0 1Meg
Ren enr en 1k
Cen en 0 10n
* Sanftanlauf/Recovery from Dropout (SNVSBY5B 8.3.8): Referenz rampt mit 3,3 V / 3,5 ms; liegt sie mehr als 50 mV über
* VOUT (Dropout, Einbruch), wird sie auf VOUT + 50 mV nachgeführt und rampt von dort wieder hoch
Bss 0 ss I = V(en) > 0.5 ? (V(ss) < V(out) + 0.05 ? (V(ss) < 3.3 ? 943 : 0) : -(V(ss) - V(out) - 0.05) * 1e3) : -V(ss) * 1e4
Css ss 0 1
Bint 0 xi I = V(en) > 0.5 ? {ki}*((V(ss)-V(out)) > 0 ? (V(xi) < {ILIM} ? 1 : 0) : (V(xi) > 0 ? 1 : 0))*(V(ss)-V(out)) : -V(xi)*1e3
Cint xi 0 1
Rint xi 0 1e12
Bpk ipk 0 V = V(en) > 0.5 ? min({ILIM}, max(0, {kp}*(V(ss)-V(out)) + V(xi))) : 0
Bavg iavg 0 V = max(0, V(ipk) - {dil}/2)
Bsw sw 0 V = V(en) > 0.5 ? V(vin) * {duty} : V(out)
Vil sw sl 0
Lb sl l1 {L}
Rdcr l1 out {RL}
Bin vin 0 I = V(en) > 0.5 ? i(Vil) * {duty} : 0
Co out co1 {COUT}
Rco co1 0 1.25m
* ---- Lasten an 3V3_CORE: ESP32 80 mA + WLAN-Bursts 0,45 A (2 ms / 10 ms), 1-Wire 4,5 mA (ohmsch)
Besp out 0 I = (V(out) > 1.0 ? 1 : V(out)) * (0.08 + 0.37 * (sin(2*3.14159*100*time) > 0.81 ? 1 : 0))
Row out 0 733
* ---- Ring-LED-Stromquelle an VIN_SYS (eingeschaltet), LED über 3-m-Kabel
Rs vin e13 61
Q13 ledp b13 e13 MMBT5401
Q14 b13 e13 vin MMBT5401
R44 b13 vin 100k
R45 b13 dq15 4.7k
""" + nfet('15', 'dq15', 'pwm', '0', 'N7002') + """Vpwm pwm 0 3.3
Rcab1 ledp cabp 0.5
Dled cabp cabm LEDW
Rcab2 cabm 0 0.5
"""


def scen(name, vbat, vusb, tend, t0, tstep=1e-6):
    ngs.run(f"* {name}\n{board(vbat, vusb)}\n.ic v(ss)=0\n.options method=gear reltol=1e-3 itl4=50\n.tran {tstep} {tend} 0 {tstep * 5} uic\n")
    t = ngs.vec('time')
    v = {k: ngs.vec(k) for k in ('out', 'vin', 'vbus', 'in', 'ledp', 'cabp')}
    sel = [k for k, x in enumerate(t) if x >= t0]
    out = [v['out'][k] for k in sel]
    iled = [(v['ledp'][k] - v['cabp'][k]) / 0.5 for k in sel]
    return dict(omin=min(out), omax=max(out), vin_max=max(v['vin'][k] for k in sel), vin_min=min(v['vin'][k] for k in sel),
                vbus_max=max(v['vbus'][k] for k in sel), led_min=min(iled), led_max=max(iled), t=t, out=v['out'])


def bat(spec):
    return f"Vb bsrc 0 {spec}\nRbat bsrc in 0.05"


def bat_pulse(us, ri, tr, td, ub, t0):
    return f"Vb bsrc 0 EXP({ub} {ub + us} {t0} {tr / 2.2} {t0 + tr} {td / math.log(10)})\nRbat bsrc in {ri}"


def bat_pulse1(t0):
    """ISO 7637-2 Puls 1: Versorgung beim Abschalten getrennt (Batterie 0 V während 10 ms), Puls −150 V / 10 Ω / 2 ms."""
    return (f"Vb bsrc bx PWL(0 13.5 {t0} 13.5 {t0 + 1e-6} 0 {t0 + 10e-3} 0 {t0 + 10.001e-3} 13.5)\n"
            f"Vp bx 0 EXP(0 -150 {t0} {1e-6 / 2.2} {t0 + 1e-6} {2e-3 / math.log(10)})\nRbat bsrc in 10")


def usb(spec):
    return f"Vu usrc 0 {spec}"


T0 = 0.25          # Einschwingen (USB-Sanftanlauf bis 70 ms, Buck-Anlauf)
SCEN = [
    ('12 V (12,0) allein, WLAN-Bursts',                 bat('DC 12'), usb('DC 0'), T0 + 0.03, T0),
    ('USB 5 V allein, WLAN-Bursts',                     bat('DC 0'), usb('PWL(0 0 100u 5)'), T0 + 0.03, T0),
    ('USB 4,4 V allein (USB-Minimum)',                  bat('DC 0'), usb('PWL(0 0 100u 4.4)'), T0 + 0.03, T0),
    ('USB an, 12 V wird zugeschaltet (Quellenwechsel)', bat(f'PWL(0 0 {T0 + 5e-3} 0 {T0 + 5.001e-3} 12)'), usb('PWL(0 0 100u 5)'), T0 + 0.04, T0),
    ('USB an, 12 V fällt weg (Quellenwechsel)',         bat(f'PWL(0 12 {T0 + 5e-3} 12 {T0 + 5.001e-3} 0)'), usb('PWL(0 0 100u 5)'), T0 + 0.06, T0),
    ('12 V an, USB wird eingesteckt',                   bat('DC 12'), usb(f'PWL(0 0 {T0 + 5e-3} 0 {T0 + 5.1e-3} 5)'), T0 + 0.15, T0),
    ('12 V an, USB wird abgezogen',                     bat('DC 12'), usb(f'PWL(0 5 {T0 + 5e-3} 5 {T0 + 5.01e-3} 0)'), T0 + 0.03, T0),
    ('USB an, Batterie 10 -> 14 V in 1 µs',             bat(f'PWL(0 10 {T0 + 5e-3} 10 {T0 + 5.001e-3} 14)'), usb('PWL(0 0 100u 5)'), T0 + 0.03, T0),
    ('12 V: Unterbrechung 2 ms (ohne USB)',             bat(f'PWL(0 12 {T0 + 5e-3} 12 {T0 + 5.001e-3} 0 {T0 + 7e-3} 0 {T0 + 7.001e-3} 12)'), usb('DC 0'), T0 + 0.03, T0),
    ('12 V: Unterbrechung 2 ms (mit USB)',              bat(f'PWL(0 12 {T0 + 5e-3} 12 {T0 + 5.001e-3} 0 {T0 + 7e-3} 0 {T0 + 7.001e-3} 12)'), usb('PWL(0 0 100u 5)'), T0 + 0.03, T0),
    ('Puls 2a +112 V / 2 Ω / 100 µs (mit USB)',          bat_pulse(112, 2.0, 1e-6, 100e-6, 13.5, T0 + 5e-3), usb('PWL(0 0 100u 5)'), T0 + 0.03, T0),
    ('Puls 1 −150 V/10 Ω/2 ms, 12 V 10 ms weg (ohne USB) *', bat_pulse1(T0 + 5e-3), usb('DC 0'), T0 + 0.06, T0),
    ('Puls 1 −150 V/10 Ω/2 ms, 12 V 10 ms weg (mit USB)',  bat_pulse1(T0 + 5e-3), usb('PWL(0 0 100u 5)'), T0 + 0.04, T0),
    ('12 V: Unterbrechung 20 ms (ohne USB) *',           bat(f'PWL(0 12 {T0 + 5e-3} 12 {T0 + 5.001e-3} 0 {T0 + 25e-3} 0 {T0 + 25.001e-3} 12)'), usb('DC 0'), T0 + 0.1, T0),
]


def main():
    print('V-08  Gesamtsimulation Versorgung Rev C – 3V3_CORE-Grenze 3,0–3,6 V')
    print(f"{'Szenario':50} {'3V3 min':>8} {'3V3 max':>8} {'VIN_SYS':>15} {'VBUS max':>9} {'I LED':>14}  Bewertung")
    allok = True
    for name, vb, vu, tend, t0 in SCEN:
        r = scen(name, vb, vu, tend, t0)
        bad = []
        if r['omin'] < 3.0: bad.append('3V3 < 3,0 V' + (' -> ESP32-Brownout-Reset (erwartet)' if name.endswith('*') else ''))
        if name.endswith('*'):
            rec = r['out'][-1]
            bad = [b for b in bad if 'erwartet' not in b] + ([] if rec > 3.25 else ['keine Erholung'])
            note = f"Einbruch, danach {rec:.3f} V (Reset per Brownout erwartet)" if r['omin'] < 3.0 else ''
        if r['omax'] > 3.6: bad.append('3V3 > 3,6 V')
        if r['vin_max'] > 36: bad.append('VIN_SYS > 36 V')
        if 'ohne USB' in name or name.startswith('12 V (12'):
            if r['vbus_max'] > 0.1: bad.append('Rückspeisung VBUS')
        if r['led_max'] > 0.02: bad.append('LED > 20 mA')
        allok &= not bad
        if name.endswith('*') and not bad: bad = [note] if note else []
        print(f"{name:50} {r['omin']:7.3f}V {r['omax']:7.3f}V {r['vin_min']:6.2f}…{r['vin_max']:5.1f}V {r['vbus_max']:8.3f}V "
              f"{r['led_min'] * 1e3:5.1f}…{r['led_max'] * 1e3:4.1f}mA  {'; '.join(bad) if bad else 'ok'}")
    print('\nGesamt:', 'alle Szenarien innerhalb der Grenzen' if allok else 'GRENZEN VERLETZT (siehe oben)')
    print('* Unterbrechung länger als die Pufferzeit von C1: 3V3 bricht ein, der ESP32 wird per Brownout zurückgesetzt (U-04);'
          ' geprüft wird nur, dass 3V3 nie über 3,6 V geht und nach Rückkehr der 12 V wieder anläuft.')


if __name__ == '__main__':
    main()
