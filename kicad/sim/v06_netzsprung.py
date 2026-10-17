"""V-06: 3V3_CORE bei Spannungssprüngen am 12-V-Eingang (z. B. Batterie 10 V, Ladegerät schaltet zu -> 14 V).

Rev C, 17.10.2026. Eingang wie V-01/V-04: Batterie (Innenwiderstand + Leitung 50 mΩ) – D2 SS210 – C26 – FB1 – C1/C6/C28/C7.
Buck LMR43610 als gemitteltes Modell der Spitzenstromregelung (SNVSBY5B 8.3: Peak-Current-Mode, interne Kompensation):
  - innerer Stromregelkreis: Spulenstrom folgt dem Sollwert mit Bandbreite fsw/5, Tastgrad 0…98 % (DMAX, Dropout),
  - Spitzenstrom-Sollwert aus PI-Regler (Fehlerverstärker), begrenzt auf IPEAKMAX min 1,4 A,
  - Mittelwert = Spitzenwert − ΔIL/2 (ΔIL abhängig von VIN: der eigentliche Pfad, über den VIN-Sprünge durchgreifen).
TI nennt die interne Kompensation nicht. Die Durchtrittsfrequenz fc wird deshalb eingegabelt: 15 kHz (langsam,
ungünstig) und 50 kHz (≈ fsw/20). L1 8,2 µH −20 %, Ausgang 43 µF wirksam (V-04). Last als Stromsenke (ESP32).
Nicht abgebildet: PFM bei sehr kleiner Last (Auto-Mode) – dort bestimmt die Pulsfolge die Welligkeit, nicht die Schleife.
Grenzen: ESP32-S3 VDD 3,0–3,6 V (Betrieb), P-06 3,0–3,6 V.

Aufruf mit dem KiCad-Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 -I kicad/sim/v06_netzsprung.py
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs

FSW, L, RL, COUT, VREF, ILIM = 1.0e6, 8.2e-6 * 0.8, 0.062 * 1.2, 43e-6, 3.3, 1.4


def netlist(vsrc, iload, fc, iwifi=None):
    kp = 2 * math.pi * fc * COUT                       # A/V: Schleifenverstärkung 1 bei fc
    ki = kp * 2 * math.pi * fc / 4                     # Integrator-Nullstelle bei fc/4
    kin = L * 2 * math.pi * FSW / 5                    # innerer Stromkreis, Bandbreite fsw/5
    dil = f"(V(out)*(1-V(out)/max(V(vin),V(out)+0.05))/({L}*{FSW}))"
    load = f"Iload out 0 PWL(0 {iload} 1 {iload})\n" if iwifi is None else f"Iload out 0 {iwifi}\n"
    return f"""
.model SS210 D(IS=2e-6 N=1.2 RS=0.08 BV=100 IBV=0.5m CJO=150p)
{vsrc}
Rbat src j1 0.05
D2 j1 p12 SS210
C26 p12 0 1.3u
RFB p12 f1 0.15
LFB f1 vin 1u
RFBhf f1 vin 600
C1 vin c1n 47u
RC1 c1n 0 0.3
C6 vin 0 5u
C7 vin 0 100n
* Fehlerverstärker: PI mit Begrenzung (Anti-Windup) auf 0…IPEAKMAX
Bint 0 xi I = {ki}*(({VREF}-V(out)) > 0 ? (V(xi) < {ILIM} ? 1 : 0) : (V(xi) > 0 ? 1 : 0))*({VREF}-V(out))
Cint xi 0 1
Rint xi 0 1e12
Bpk ipk 0 V = min({ILIM}, max(0, {kp}*({VREF}-V(out)) + V(xi)))
Bavg iavg 0 V = max(0, V(ipk) - {dil}/2)
* Leistungsstufe (gemittelt): Schaltknoten = D * VIN
Bsw sw 0 V = V(vin) * min(0.98, max(0, (V(out) + i(Vil)*{RL} + {kin}*(V(iavg) - i(Vil))) / max(V(vin), 0.1)))
Vil sw sl 0
Lb sl l1 {L}
Rdcr l1 out {RL}
* Eingangsstrom = D * IL (Leistungsbilanz der Stufe)
Bin vin 0 I = i(Vil) * min(0.98, max(0, (V(out) + i(Vil)*{RL} + {kin}*(V(iavg) - i(Vil))) / max(V(vin), 0.1)))
Co out co1 {COUT}
Rco co1 0 1.25m
{load}"""


def run(vsrc, iload, fc, tend, iwifi=None):
    # Anfangszustand: eingeschwungen bei der Startspannung (erst 20 ms einschwingen lassen, Sprung danach)
    ngs.run(f"* v06\n{netlist(vsrc, iload, fc, iwifi)}\n.ic v(out)={VREF} v(xi)={iload + 0.2} v(vin)=9.6\n"
            f".options method=gear reltol=1e-4\n.tran 0.2u {tend} 0 0.5u uic\n")
    return ngs.vec('time'), ngs.vec('out'), ngs.vec('vin')


def window(t, y, t0):
    s = [v for tt, v in zip(t, y) if tt >= t0]
    return min(s), max(s)


T0 = 20e-3        # Sprungzeitpunkt (nach dem Einschwingen)
CASES = [
    ('10 -> 14 V in 1 µs (Ladegerät an)',   lambda: f"Vb src 0 PWL(0 10 {T0} 10 {T0 + 1e-6} 14)"),
    ('14 -> 10 V in 1 µs (Ladegerät aus)',  lambda: f"Vb src 0 PWL(0 14 {T0} 14 {T0 + 1e-6} 10)"),
    ('10 -> 14 V in 100 µs',                lambda: f"Vb src 0 PWL(0 10 {T0} 10 {T0 + 100e-6} 14)"),
    ('10 -> 14 -> 10 V, 1 µs, 200 µs Abstand', lambda: f"Vb src 0 PWL(0 10 {T0} 10 {T0 + 1e-6} 14 {T0 + 200e-6} 14 {T0 + 201e-6} 10)"),
]


def main():
    print('V-06  3V3_CORE bei Sprüngen am 12-V-Eingang (Grenze 3,0–3,6 V)')
    print(f"{'Fall':42} {'Last':>9} {'fc':>7} {'VIN_SYS':>15} {'3V3 min':>8} {'3V3 max':>8} {'Abw.':>8}")
    worst = (9, 0)
    for name, src in CASES:
        for iload, lname in ((0.05, '50 mA'), (0.65, '650 mA')):
            for fc in (15e3, 50e3):
                t, vo, vi = run(src(), iload, fc, T0 + 3e-3)
                lo, hi = window(t, vo, T0 - 1e-3)
                vlo, vhi = window(t, vi, T0)
                ref = [v for tt, v in zip(t, vo) if T0 - 1e-3 <= tt < T0]
                v0 = sum(ref) / len(ref)
                worst = (min(worst[0], lo), max(worst[1], hi))
                print(f"{name:42} {lname:>9} {fc / 1e3:5.0f}kHz {vlo:6.2f}…{vhi:6.2f} V {lo:7.3f}V {hi:7.3f}V "
                      f"{max(v0 - lo, hi - v0) * 1e3:+6.1f}mV")
    # gleichzeitig WLAN-Sendeburst (0,1 -> 0,65 A in 1 µs) genau beim Sprung, ungünstige Schleife
    name = '10 -> 14 V + WLAN-Burst 0,1 -> 0,65 A gleichzeitig'
    for fc in (15e3, 50e3):
        burst = f"PWL(0 0.1 {T0} 0.1 {T0 + 1e-6} 0.65 {T0 + 1e-3} 0.65 {T0 + 1.001e-3} 0.1)"
        t, vo, vi = run(f"Vb src 0 PWL(0 10 {T0} 10 {T0 + 1e-6} 14)", 0.1, fc, T0 + 3e-3, iwifi=burst)
        lo, hi = window(t, vo, T0 - 1e-3)
        vlo, vhi = window(t, vi, T0)
        worst = (min(worst[0], lo), max(worst[1], hi))
        print(f"{name:42} {'0,1-0,65A':>9} {fc / 1e3:5.0f}kHz {vlo:6.2f}…{vhi:6.2f} V {lo:7.3f}V {hi:7.3f}V")
    ok = worst[0] >= 3.0 and worst[1] <= 3.6
    print(f"\nGesamt: 3V3_CORE {worst[0]:.3f} … {worst[1]:.3f} V -> {'innerhalb 3,0–3,6 V' if ok else 'GRENZE VERLETZT'}")
    print('Statisch (Datenblatt 7.5): VOUT 3,27–3,33 V für VIN 3,6–36 V (FPWM) – gilt bei 10 V und 14 V gleichermaßen.')


if __name__ == '__main__':
    main()
