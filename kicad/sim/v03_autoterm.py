"""V-03: AUTOTERM-Versorgung (J2 Pin 1 = 12 V der Heizung) mit ngspice (libngspice aus KiCad).

Pfad: J2.1 -> D7 (TVS an J2.1) -> R15 100 Ohm -> [D22] -> C20 -> U10 -> C27/C22 -> AUTOTERM_5V_F;
HEAT-LED an J2.1: R29 10k -> D14 -> D18 -> DIAG_K (ungünstig: Q1 leitet, DIAG_K = GND).
Rev C (17.10.2026): U10 = 78L05 (UTC 78L05G-AB3-R) statt TPS7B6950-Q1, D18 1N4148WS statt BAS116, Last =
Pull-up R36 4,7 kΩ des diskreten Pegelwandlers (TX LOW: 1,06 mA). Variante A (verworfen) bleibt zum Vergleich.
Zwei Anordnungen werden verglichen:
  A  D7 = PESD24VS1UB (SOD-523) am Stecker, R15 100 Ohm, C20 am LDO-Eingang (erster Entwurf 16.10.2026 – verworfen)
  B  D7 = SMBJ18CA (wie D1 an J1) am Stecker, R15 100 Ohm, Sperrdiode D22 1N4148WS vor C20/U10 (umgesetzt)
Geprüft: Betriebspunkte 0-24 V, Einschalten, Pulse wie V-01 (ISO 7637-2 Pegel IV, angenommenes Profil P-03).
Aufruf mit dem KiCad-Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 -I kicad/sim/v03_autoterm.py
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs

# PESD24VS1UB (Nexperia, Tabelle 7): VBR 26,5-27,5 V @ 5 mA, VCL <= 36 V @ 1 A, <= 70 V @ 3 A (8/20 us), unidirektional.
# Durchbruch als eigener Zweig mit Rdyn (36-27,5)/1 A; Flussrichtung getrennt (sonst ginge Rdyn auch in die Flussspannung ein).
# 78L05 (UTC 78LXX, SOT-89): VIN max 30 V, VO 4,8-5,2 V, Dropout 1,7 V @ 40 mA, Iq 2-5,5 mA (hier 5,5 mA, ungünstig),
# Kurzschlussstrom ≈ 140 mA. Verhaltensmodell; Substratdiode GND->IN für negative Eingangsspannung (D22 verhindert sie).
MODELS = """
.model DFWD D(IS=1e-12 N=1.3 RS=0.3 BV=200)
.model DZ24 D(IS=1e-15 N=1 BV=27.0 IBV=5m RS=0.01)
.model BAS116 D(IS=2e-12 N=1.8 RS=1.0 BV=85 IBV=5n CJO=2p)
.model LEDR D(IS=1e-20 N=1.8 RS=8 BV=5 IBV=10u)
.model DSUB D(IS=1e-14 N=1 RS=2)
.model ZTVS D(IS=1e-12 N=1 BV=22.1 IBV=1m RS=0.3463 CJO=2n)
.model D4148 D(IS=2.5e-9 N=1.75 RS=0.6 BV=100 IBV=1u CJO=2p)
"""
# SMBJ18CA (wie V-01): VBR max 22,1 V, Vc 29,2 V bei 20,5 A, bidirektional. 1N4148WS (JSCJ): 100 V, 300 mA, 2 A/1 us.


def d7(node, var='A'):
    if var == 'B':
        return f"D7a {node} d7z ZTVS\nD7b 0 d7z ZTVS\n"
    return f"D7f 0 {node} DFWD\nD7z 0 d7z DZ24\nR7z d7z {node} 8.5\nC7 {node} 0 23p\n"


def ldo(inp):
    return (f"Bpass {inp} out I = V({inp}) > 2.5 ? max(0, min(0.14, (min(5.0, V({inp}) - 1.7) - V(out)) * 20)) : 0\n"
            f"Bq {inp} 0 I = V({inp}) > 0 ? 5.5m * min(1, V({inp}) / 7) : 0\nDsub 0 {inp} DSUB\nDbody out {inp} DSUB\n"
            "C27 out 0 6u\nC22 out 0 100n\n")


def circuit(var, iload):
    led = "R29 {n} l1 10k\nD14 l1 l2 LEDR\nD18 l2 diagk D4148\nRq diagk 0 1\n"
    if var == 'A':
        return d7('j') + "R15 j f 100\n" + led.format(n='j') + "C20 f 0 0.6u\n" + ldo('f') + f"Rload out 0 {5 / iload}\n"
    return (d7('j', 'B') + "R15 j f 100\n" + led.format(n='j') + "D22 f i D4148\nC20 i 0 0.6u\n" + ldo('i')
            + f"Rload out 0 {5 / iload}\n")


CASES = [
    ('2a  +112 V / 2 Ohm / 50 us', 112, 2.0, 1e-6, 50e-6, 13.5),
    ('1   -150 V / 10 Ohm / 2 ms', -150, 10.0, 1e-6, 2e-3, 0.0),
    ('3a  -220 V / 50 Ohm / 0,1 us', -220, 50.0, 5e-9, 0.1e-6, 13.5),
    ('3b  +150 V / 50 Ohm / 0,1 us', 150, 50.0, 5e-9, 0.1e-6, 13.5),
    ('ESD 8 kV / 330 Ohm (IEC 61000-4-2)', 8000, 330.0, 0.8e-9, 60e-9, 13.5),
]


def integrate(t, y):
    return sum(0.5 * (y[k] + y[k + 1]) * (t[k + 1] - t[k]) for k in range(len(t) - 1))


def nin(var):
    return 'f' if var == 'A' else 'i'


def dc_table(var):
    """Betriebspunkte über einen langsamen Anstieg (ein .op findet beim LDO-Verhaltensmodell ohne UVLO-Hysterese
    gelegentlich den ausgeschalteten Zustand)."""
    print(f"\n[{var}] Betriebspunkte (Last 5V_F 1,06 mA = R36 bei TX LOW, HEAT-LED eingeschaltet)")
    print(f"{'V(J2.1)':>8} {'5V_F':>7} {'LDO IN':>8} {'I LED':>8} {'P R29':>8} {'I D7':>8} {'I aus J2':>9}  (Last 1 mA + LED)")
    for vb in (0, 6, 9, 12, 14.8, 16, 24):
        ngs.run(f"* dc\nVs j 0 PWL(0 0 2m {vb})\n{MODELS}{circuit(var, 1.06e-3)}\n.tran 5u 4m\n")
        v = lambda n: ngs.vec(n)[-1]
        iled = (v('j') - v('l1')) / 10e3
        i7 = -ngs.vec('vs#branch')[-1] - (v('j') - v('f')) / 100 - iled
        print(f"{vb:8.1f} {v('out'):7.3f} {v(nin(var)):8.2f} {iled * 1e3:6.2f}mA {iled ** 2 * 10e3 * 1e3:6.1f}mW "
              f"{i7 * 1e6:6.2f}uA {-ngs.vec('vs#branch')[-1] * 1e3:7.3f}mA")


def startup(var):
    ngs.run(f"* start\nVs src 0 PWL(0 0 1m 14.8)\nRi src j 0.05\n{MODELS}{circuit(var, 10e-6)}\n.tran 2u 5m\n")
    t, o = ngs.vec('time'), ngs.vec('out')
    t90 = next((a for a, b in zip(t, o) if b > 4.5), None)
    print(f"[{var}] Einschalten 0->14,8 V in 1 ms: 5V_F max {max(o):.3f} V, 4,5 V nach {t90 * 1e3:.2f} ms")
    ngs.run(f"* aus\nVs src 0 PWL(0 14.8 1m 14.8 1.001m 0)\nRi src j 0.05\n{MODELS}{circuit(var, 10e-6)}\n"
            f".ic v(j)=14.8 v(f)=14.8 v(i)=14.2 v(out)=5\n.tran 2u 20m\n")
    t, o = ngs.vec('time'), ngs.vec('out')
    print(f"[{var}] J2.1 auf 0 V kurzgeschlossen: Entladestrom aus der Platine in J2 max {max(ngs.vec('vs#branch')) * 1e3:.1f} mA, "
          f"5V_F 1 ms danach {o[next(k for k, x in enumerate(t) if x > 2e-3)]:.2f} V")


# Grenzwerte D7 für die Bewertung (Spitzenleistung ∝ t^-1/2 aus dem Normpuls umgerechnet, wie V-01)
# ESD: beide TVS sind nach IEC 61000-4-2 spezifiziert (PESD24VS1UB > 23 kV); die Spalte „zul.“ gilt dort nicht.
LIMITS = {'A': ('PESD24VS1UB: 3 A / 160 W (8/20 us)', 3.0, 160, 20e-6),
          'B': ('SMBJ18CA: 600 W (10/1000 us), 0,86 J', 1e9, 600, 1000e-6)}


def pulses(var):
    print(f"\n[{var}] Pulse (Batteriespannung wie V-01; Last 10 uA)  Grenze D7: {LIMITS[var][0]}")
    print(f"{'Puls':36} {'V(J2)':>14} {'LDO IN':>14} {'5V_F':>12} {'I D7 pk':>8} {'P D7 pk':>8} {'zul.':>7} {'E D7':>9} "
          f"{'UR D22':>7} {'UR LED+D18':>10}")
    for name, us, ri, tr, td, ub in CASES:
        if name.startswith('ESD'):
            src = f"Vs src 0 PWL(0 {ub} 0.1n {ub} {0.1e-9 + tr} {ub + us} {0.1e-9 + tr + td} {ub} 1u {ub})"
        else:
            src = f"Vs src 0 EXP({ub} {ub + us} 0 {tr / 2.2} {tr} {td / math.log(10)})"
        step = min(tr / 5, td / 200)
        tend = max(5 * td, 20e-6)
        ic = f".ic v(j)={ub} v(f)={ub} v(out)={5 if ub > 6 else 0}" + (f" v(i)={max(ub - 0.6, 0)}" if var == 'B' else '')
        ngs.run(f"* {name}\n{src}\nRi src j {ri}\n{MODELS}{circuit(var, 10e-6)}\n{ic}\n.options reltol=1e-4\n.tran {step} {tend}\n")
        t, vs, vj, vf, vi, vo = (ngs.vec(x) for x in ('time', 'src', 'j', 'f', nin(var), 'out'))
        vd = ngs.vec('diagk')
        i7 = [(s - j) / ri - (j - f) / 100 for s, j, f in zip(vs, vj, vf)]     # R29-Zweig (< 15 mA) vernachlässigt
        p7 = [abs(j * i) for j, i in zip(vj, i7)]
        _, _, pnorm, tnorm = LIMITS[var]
        teff = td if not name.startswith('ESD') else 60e-9
        pzul = pnorm * math.sqrt(tnorm / teff)
        ur22 = max(a - b for a, b in zip(vi, vf)) if var == 'B' else float('nan')
        urled = max(d - j for d, j in zip(vd, vj))
        print(f"{name:36} {max(vj):6.1f}/{min(vj):6.1f} {max(vi):6.1f}/{min(vi):6.1f} {max(vo):5.2f}/{min(vo):5.2f} "
              f"{max(abs(x) for x in i7):7.2f}A {max(p7):7.0f}W {pzul:6.0f}W {integrate(t, p7) * 1e3:7.2f}mJ "
              f"{ur22:6.1f}V {urled:9.1f}V")
        bad = []
        if min(vi) < -0.3: bad.append(f'U10 IN {min(vi):.2f} V < -0,3 V')
        if max(vi) > 30: bad.append(f'U10 IN {max(vi):.1f} V > 30 V')
        if max(vo) > 5.5: bad.append(f'5V_F {max(vo):.2f} V > 5,5 V')
        if max(p7) > pzul and not name.startswith('ESD'): bad.append(f'D7 {max(p7):.0f} W > {pzul:.0f} W')
        print('    ' + ('; '.join(bad) if bad else 'innerhalb der Grenzen'))


for var in ('B',):
    dc_table(var)
    startup(var)
    pulses(var)
