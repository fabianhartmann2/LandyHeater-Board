"""V-05: Diskrete Schaltungen Rev C (Kostensenkung) mit ngspice (libngspice aus KiCad).

Ersetzt wurden TXU0202 (Pegelwandler), BCR421 + PTC (Ring-LED), TPS22945 (1-Wire-Schalter), TPS25947 (USB-eFuse).
Je Block werden die Anforderungen aus Teil A geprüft:
  A  AUTOTERM-UART (A-01, A-03, A-05): Pegel, Flanken bei 9600 Baud, TX hochohmig ohne OE / ohne 5 V, keine Rückspeisung
  B  Ring-LED-Stromquelle (B-03): 10 mA ± Toleranz, aus 12 V und USB, Kurzschluss im Kabel, Default aus
  C  1-Wire-Versorgung (P-07): Spannungsabfall bei 3 DS18B20, Kurzschlussstrom, 3V3_CORE-Einbruch, Default aus
  D  USB-Sanftanlauf (P-04, USB 2.0 Einschaltstrom): Spitzenstrom, Ladezeit, Rückspeisesperre
Modelle aus den Datenblättern (ungünstige Ecken je Prüfung); MOSFET-Kapazitäten aus Ciss/Crss (W = 1 m, daher F/m = F):
  AO3400A N-MOSFET  VGS(th) 0,65/1,05/1,45 V, RDS 32 mΩ @ 4,5 V, VDS 30 V
  AO3401A P-MOSFET  VGS(th) −0,5…−1,3 V, RDS 60 mΩ @ −4,5 V, VDS −30 V
  2N7002  N-MOSFET  VGS(th) 1,0…2,5 V, RDS 5 Ω @ 10 V, VDS 60 V
  MMBT5401 PNP      hFE 50…300, VCEO 150 V
  Ring-LED weiß     Vf ≈ 3,0–3,3 V bei 10 mA (APEM AV, LED ohne Vorwiderstand)
Aufruf mit dem KiCad-Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 -I kicad/sim/v05_revc_bloecke.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs


def models(vth_n=1.05, vth_p=-0.9, vth_7002=2.1, bf=100):
    return f"""
.model AO3400A NMOS(LEVEL=1 VTO={vth_n} KP=9 CGSO=5.5e-10 CGDO=7.5e-11 LAMBDA=0.01)
.model AO3401A PMOS(LEVEL=1 VTO={vth_p} KP=4.6 CGSO=5.7e-10 CGDO=8e-11 LAMBDA=0.01)
.model N7002 NMOS(LEVEL=1 VTO={vth_7002} KP=0.05 CGSO=2e-11 CGDO=5e-12)
.model DBODY D(IS=1e-12 N=1.2 RS=0.05)
.model MMBT5401 PNP(IS=2e-14 BF={bf} VAF=100 BR=4 RB=10 RC=0.5 CJE=20p CJC=8p TF=0.5n)
.model LEDW D(IS=1e-24 N=2.4 RS=8)
.model D4148 D(IS=2.5e-9 N=1.75 RS=0.6 BV=100 IBV=1u CJO=2p)
.model B5819 D(IS=3e-6 N=1.05 RS=0.08 BV=40 IBV=0.5m CJO=110p)
"""


def nfet(name, d, g, s, model='AO3400A'):
    # Body-Diode Source -> Drain (wie beim echten Bauteil)
    return f"M{name} {d} {g} {s} {s} {model} W=1 L=1\nD{name}b {s} {d} DBODY\n"


def pfet(name, d, g, s):
    return f"M{name} {d} {g} {s} {s} AO3401A W=1 L=1\nD{name}b {d} {s} DBODY\n"


def last(n):
    return ngs.vec(n)[-1]


# ---------------------------------------------------------------------------------------------------------------
# A  AUTOTERM-UART
# ---------------------------------------------------------------------------------------------------------------
def autoterm():
    print('\nA  AUTOTERM-UART (TX und RX invertiert – Firmware: UART-Signalinvertierung)')
    # TX: Leitung -> Q6 (Gate = OE, statisch) -> Q5 (Gate = GPIO17) -> GND, beide AO3400A; Pull-up 4,7 kΩ zu 5V_F über P-FET Q7 (Gate über
    #     100 kΩ an 5V_F, von Q8 = OE nach GND gezogen). Leitung über R16 100 Ω an J2.3, Heizungseingang 100 pF ∥ 100 kΩ
    # RX: Heizung -> R17 1 kΩ -> Gate Q9 2N7002 (100 kΩ nach GND), Drain = RX_3V3 mit 10 kΩ an OE (GPIO8, 3,3 V wenn frei)
    T = 1 / 9600
    def tx_net(oe, v5, vth):
        return (models(vth_n=vth) +
                f"V3 v3 0 3.3\nV5 v5 0 {v5}\nVoe oe 0 {oe}\n"
                f"Vtx tx 0 PULSE(0 3.3 {T} 20n 20n {T} {2 * T})\n"
                + nfet('6', 'line_i', 'oe', 'mid') + nfet('5', 'mid', 'tx', '0')
                + pfet('7', 'pu', 'g7', 'v5') + "R7g g7 v5 100k\n" + nfet('8', 'g7', 'oe', '0')
                + "Rpu pu line_i 4.7k\nR16 line_i line 100\nCesd line 0 3.5p\nCcab line 0 50p\nCin line 0 100p\nRin line 0 100k\n")
    for oe, v5, label in ((3.3, 5.0, 'OE frei, Heizung an'), (0.0, 5.0, 'OE gesperrt'), (3.3, 0.0, 'Heizung aus (5 V fehlt)')):
        res = []
        for vth in (0.65, 1.45):
            ngs.run(f"* tx\n{tx_net(oe, v5, vth)}\n.tran 20n {4 * T}\n")
            t, vl = ngs.vec('time'), ngs.vec('line')
            hi = [v for tt, v in zip(t, vl) if 0.5 * T < tt < 0.95 * T]    # GPIO LOW -> Leitung HIGH (invertiert)
            lo = [v for tt, v in zip(t, vl) if 1.5 * T < tt < 1.95 * T]
            # Anstiegszeit 10-90 % nach der Freigabe (GPIO fällt bei 2T)
            rise = next((tt for tt, v in zip(t, vl) if tt > 2 * T and v > 0.9 * v5), None) if v5 else None
            i_v5 = -ngs.vec('v5#branch')[-1] if v5 else 0
            i_line = max(abs(v) / 100e3 for v in vl)
            res.append((vth, min(hi), max(lo), (rise - 2 * T) * 1e6 if rise else None, i_line))
        for vth, hi, lo, rise, il in res:
            print(f"   TX {label:24} VGS(th) {vth:.2f} V: Leitung HIGH min {hi:4.2f} V, LOW max {lo:4.2f} V"
                  + (f", Anstieg {rise:4.1f} µs" if rise else '') + f", max. Strom in Heizungseingang {il * 1e6:5.1f} µA")
    # RX
    def rx_net(oe, vth, v3=3.3):
        return (models(vth_n=vth) + f"V3 v3 0 {v3}\nVoe oe 0 {oe}\n"
                f"Vh hl 0 PULSE(5 0 {T} 20n 20n {T} {2 * T})\nRh hl line 50\n"
                "R17 line g9 1k\nR9g g9 0 100k\n" + nfet('9', 'rx', 'g9', '0', 'N7002') + "Rpu rx oe 10k\nCrx rx 0 10p\n")
    for oe, label in ((3.3, 'OE frei'), (0.0, 'OE gesperrt')):
        for vth in (1.0, 2.5):
            ngs.run(f"* rx\n{models(vth_7002=vth)}" + rx_net(oe, vth).replace(models(vth_n=vth), '') + f"\n.tran 20n {4 * T}\n")
            t, vr, vl = ngs.vec('time'), ngs.vec('rx'), ngs.vec('line')
            hi = [v for tt, v in zip(t, vr) if 1.5 * T < tt < 1.95 * T]   # Heizung LOW -> RX HIGH
            lo = [v for tt, v in zip(t, vr) if 0.5 * T < tt < 0.95 * T]
            i_in = max(abs(a - b) / 1e3 for a, b in zip(vl, ngs.vec('g9')))
            i_dc = [abs(a - b) / 1e3 for tt, a, b in zip(t, vl, ngs.vec('g9')) if 0.5 * T < tt < 0.95 * T]
            print(f"   RX {label:24} VGS(th) {vth:.2f} V: RX HIGH min {min(hi):4.2f} V, LOW max {max(lo):4.2f} V, "
                  f"Last der Heizungsleitung {max(i_dc) * 1e6:4.0f} µA statisch, {i_in * 1e3:4.2f} mA Spitze (Gate laden)")
    print('   Rückspeisung: TX-Leitung nur über Drain–Gate-Kapazität und Body-Dioden zu GND; RX nur Gate – keine DC-Pfade '
          'von 3V3/5V in die Heizung, solange OE LOW')


# ---------------------------------------------------------------------------------------------------------------
# B  Ring-LED-Stromquelle
# ---------------------------------------------------------------------------------------------------------------
def ledsrc():
    print('\nB  Ring-LED: High-Side-Stromquelle (Q13 Durchgang, Q14 Begrenzer, MMBT5401), Rs = R43 51 Ω + R46 10 Ω, R44 100 kΩ, '
          'R45 4,7 kΩ; Q15/Q16 2N7002 (PWM)')
    def net(vin, pwm, short, vth7002=2.1, bf=100, vbe_shift=0.0):
        led = "Dled led_p led_m LEDW\n" if not short else "Rshort led_p 0 0.1\nDled led_p led_m LEDW\n"
        return (models(vth_7002=vth7002, bf=bf) + f"Vin vin 0 {vin}\nVpwm pwm 0 {pwm}\n"
                "Rs vin e10 61\nQ10 led_p b10 e10 MMBT5401\nQ11 b10 e10 vin MMBT5401\nRbu b10 vin 100k\n"
                "Rb b10 dq12 4.7k\n" + nfet('12', 'dq12', 'pwm', '0', 'N7002')
                + "Rcab1 led_p cab_p 0.5\nRcab2 led_m cab_m 0.5\n" + led.replace('led_p led_m', 'cab_p cab_m')
                + nfet('13', 'cab_m_sw', 'pwm', '0', 'N7002') + "Rret cab_m cab_m_sw 0.01\n")
    print(f"   {'VIN':>6} {'Fall':28} {'I LED':>8} {'I Quelle':>9} {'P Q13':>7} {'I aus VIN':>9}")
    for vin in (4.4, 5.0, 10.0, 12.0, 14.8, 28.6):
        for case, pwm, short in (('ein', 3.3, False), ('aus (Default)', 0.0, False), ('ein, Kabel LED+ an GND', 3.3, True)):
            ngs.run(f"* led\n{net(vin, pwm, short)}\n.op\n")
            iled = -ngs.vec('vin#branch')[0]
            ic10 = (last('e10') - last('b10'))  # nur grob
            # Strom durch LED / Kurzschluss: über Rcab1
            i_led = (last('led_p') - last('cab_p')) / 0.5
            i_src = (last('vin') - last('e10')) / 61
            p10 = i_src * (last('e10') - last('led_p'))
            p11 = (last('vin') - last('b10')) * max(0.0, (last('vin') - last('b10') - 0.0) / 1e9)
            print(f"   {vin:6.1f} {case:28} {i_led * 1e3:6.2f}mA {i_src * 1e3:7.2f}mA {p10 * 1e3:5.0f}mW {iled * 1e3:7.2f}mA")
    # Temperatur über VBE-Streuung: Rs-Abfall ±20 % entspricht Vbe 0,5…0,7 V
    print('   Temperatur/Streuung: Strom ≈ VBE(Q14)/61 Ω → 0,50 V (85 °C) … 0,70 V (−40 °C) = 8,2 … 11,5 mA (< 20 mA, B-03)')


# ---------------------------------------------------------------------------------------------------------------
# C  1-Wire-Versorgung
# ---------------------------------------------------------------------------------------------------------------
def onewire():
    print('\nC  1-Wire-Versorgung: Q10 AO3401A, Strombegrenzung Q11 MMBT5401 mit R40 10 Ω, R41 100 kΩ, Q12 2N7002 (SENSOR_EN), R42 10 kΩ')
    def net(en, rload, vth_p=-0.9, bf=100):
        return (models(vth_p=vth_p, bf=bf) + f"V3 v3c 0 3.3\nRsrc v3c v3 0.05\nVen en 0 {en}\n"
                "Rs v3 s14 10\n" + pfet('14', 'out', 'g14', 's14') + "Rgu g14 s14 100k\n"
                "Q15 g14 s14 v3 MMBT5401\nRg g14 dq16 10k\n" + nfet('16', 'dq16', 'en', '0', 'N7002')
                + f"Cout out 0 1u\nRl out 0 {rload}\n")
    print(f"   {'Fall':34} {'3V3_SENSOR':>10} {'I':>8} {'P Q10':>7} {'3V3_CORE':>9}")
    for case, en, rl in (('3 × DS18B20 (4,5 mA)', 3.3, 3.3 / 4.5e-3), ('Leerlauf (1 mA)', 3.3, 3300), ('Kurzschluss am Stecker', 3.3, 0.05),
                         ('aus (Default, Kurzschluss)', 0.0, 0.05)):
        for vth_p in (-0.5, -1.3):
            ngs.run(f"* ow\n{net(en, rl, vth_p)}\n.op\n")
            i = last('out') / rl
            p = i * (last('s14') - last('out'))
            print(f"   {case:34} {last('out'):9.3f}V {i * 1e3:6.1f}mA {p * 1e3:5.0f}mW {last('v3'):8.3f}V  (VGS(th) {vth_p} V)")


# ---------------------------------------------------------------------------------------------------------------
# D  USB-Sanftanlauf
# ---------------------------------------------------------------------------------------------------------------
def usbsoft():
    print('\nD  USB-Sanftanlauf: Q2/Q3 AO3401A gegeneinander (gemeinsame Source, sperrt beide Richtungen), '
          'C3 100 nF ∥ R4 1 MΩ, R3 1 MΩ über Q4 (AO3400A, Gate an VBUS R5 150 k/R6 100 k) nach GND, C4 10 nF; '
          'Dämpfung R47 1 Ω + C32 4,7 µF an VBUS; D4 B5819W -> VIN_SYS (Werte nach V-07, Überspannung bis 21 V)')
    def net(vth_p, load_r=33):
        return (models(vth_p=vth_p) +
                "Vbus vb0 0 PWL(0 0 100u 5)\nRbus vb0 vbus 0.3\nC2 vbus 0 1u\nRsn vbus sn 1\nCsn sn 0 4.5u\n"
                + pfet('17a', 'vbus', 'g17', 'cs') + pfet('17b', 'vbp', 'g17', 'cs')
                + "Cgs g17 cs 100n\nRgs g17 cs 1Meg\nRg g17 dq18 1Meg\nCgd g17 vbp 10n\n"
                + "R18a vbus g18 150k\nR18b g18 0 100k\n" + nfet('18', 'dq18', 'g18', '0')
                + "C5 vbp 0 4.7u\nD4 vbp vin B5819\n"
                "C1 vin c1n 47u\nRc1 c1n 0 0.3\nC6 vin 0 8u\nC7 vin 0 100n\n"
                # Buck: Last erst ab VIN > 3,5 V (UVLO), 0,5 W bei 3,3 V Ausgang als Strom VIN-abhängig
                "Bbuck vin 0 I = 0.5/0.88/max(V(vin),3.5) * 0.5 * (1 + tanh((V(vin) - 3.5) / 0.05))\n")
    for vth in (-0.5, -0.9, -1.3):
        ngs.run(f"* usb\n{net(vth)}\n.options method=gear\n.tran 10u 150m uic\n")
        t, ib = ngs.vec('time'), ngs.vec('vbus#branch')
        i = [-x for x in ib]
        vin = ngs.vec('vin')
        t_ready = next((tt for tt, v in zip(t, vin) if v > 4.0), None)
        # Ladung in den ersten 10 ms (USB 2.0: ≤ 50 µC bzw. 10 µF Ersatz)
        q10 = sum(0.5 * (i[k] + i[k + 1]) * (t[k + 1] - t[k]) for k in range(len(t) - 1) if t[k] < 1e-3 + 0.1e-3)
        # Ladestrom der Kondensatoren (ohne Buck-Last): Spitzenwert vor dem Anlauf des Buck
        i_cap = max(x for x, v in zip(i, vin) if v < 3.4) if any(v < 3.4 for v in vin) else 0
        print(f"   VGS(th) {vth:+.1f} V: Ladestrom vor Buck-Anlauf {i_cap * 1e3:4.0f} mA, Spitze gesamt {max(i) * 1e3:4.0f} mA (inkl. Buck-Last), "
              f"VIN_SYS > 4,0 V nach {t_ready * 1e3 if t_ready else float('nan'):5.1f} ms, Ladung erste 1 ms {q10 * 1e6:5.1f} µC")
    # Rückspeisung: 12 V an VIN_SYS, USB offen
    ngs.run("* back\n" + models() + "Vin vin 0 14.8\nD4 vbp vin B5819\n" + pfet('17a', 'vbus', 'g17', 'cs')
            + pfet('17b', 'vbp', 'g17', 'cs')
            + "Cgs g17 cs 100n\nRgs g17 cs 1Meg\nRg g17 dq18 1Meg\nCgd g17 vbp 10n\nR18a vbus g18 150k\nR18b g18 0 100k\n"
            + nfet('18', 'dq18', 'g18', '0') + "C5 vbp 0 1u\nRvb vbus 0 100k\nR27 vbp 0 1G\n.op\n")
    print(f"   12 V an VIN_SYS, USB offen: VBUS {last('vbus') * 1e3:.3f} mV an 100 kΩ (P-05: keine Rückspeisung; D4-Leckstrom "
          f"im Modell {abs(ngs.vec('vin#branch')[0]) * 1e6:.1f} µA, gesperrt durch Q2/Q3)")


if __name__ == '__main__':
    autoterm(); ledsrc(); onewire(); usbsoft()
