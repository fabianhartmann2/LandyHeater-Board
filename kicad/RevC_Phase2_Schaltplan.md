# Rev C (Kostensenkung) – Phase 2: Schaltplan

Stand 17.10.2026, Branch `claude/revC-costdown`. Grundlage: [Phase 1 Bauteilkonzept](RevC_Phase1_Bauteilkonzept.md)
(freigegeben 17.10.2026), [Anforderungsdokument v2.2](../docs/Anforderungsdokument_Neuentwicklung.md) Teil A.

Ergebnis: Schaltplan Rev C vollständig, **ERC 0 Verstöße**, Netzliste geprüft (N-05), alle bestückten Teile mit
LCSC-Nummer, Live-Prüfung ohne Befund (außer J3/J4, siehe Abschnitt 6). PDF: [doc/Schaltplan_RevC.pdf](doc/Schaltplan_RevC.pdf).

## 1. Änderungen je Blatt

| Blatt | Block | Rev B | Rev C | Referenzen |
|---|---|---|---|---|
| 2 Versorgung | Verpolschutz | SS16 (60 V) | SS210 (100 V, 2 A) | D2 |
| | Eingang/Filter | C26 1 µF 0603 | C26 2,2 µF X7R 1206 | C26 |
| | USB-Pfad | eFuse TPS259470L + TPD2EUSB30 | Sanftanlauf: AO3401A gegeneinander (gemeinsame Source), C3 100 nF ∥ R4 1 MΩ, R3 1 MΩ über Q4 AO3400A (Gate an VBUS über R5 150 kΩ / R6 100 kΩ), C4 10 nF Gate–Drain; Dämpfung R47 1 Ω + C32 4,7 µF an VBUS; ESD SRV05-4 mit VP an 3V3_CORE; überspannungsfest bis 21 V (V-07) | Q2, Q3, Q4, R3–R6, R47, C3, C4, C5, C32, U1 |
| | ODER-Diode USB | SS16 | B5819W (SOD-123) | D4 |
| | Buck-Eingang | C6 10 µF X7R (Extended) | C6 + C28 je 4,7 µF 50 V X7R 1206 | C6, C28 |
| | Buck-Ausgang | 4 × 22 µF X7R 16 V (Extended) | C10, C11, C29–C31 je 4,7 µF 50 V X7R 1206 | |
| | VCC | 1 µF 16 V 0603 (Extended) | 1 µF 50 V X7R 0805 | C8 |
| | Buck-Spule | FAUL0420-6R8MT 6,8 µH | FNR5040S8R2MT 8,2 µH, 5 × 5 × 4 mm (TI Tab. 9-2, Welligkeit 20–40 %) | L1 |
| 3 ESP32/RTC | Reset | TPS3808 | RC 10 kΩ / 1 µF an EN, Unterspannung über ESP32-Brownout (freigegeben) | R7, C15 |
| | RTC | RV-8263-C8 | PCF8563T + Quarz Q13FC13500004 (12,5 pF, 70 kΩ), Trimm C16 18 pF an OSCI, CLKO offen | U6, Y1, C16 |
| | RTC-Versorgung | intern | Dioden-ODER 3V3 / Knopfzelle mit 2 × 1N4148WS | D5, D6 |
| | Modul-Abblockung | 22 µF X7R (Extended) | 2 × 22 µF X5R 25 V 1206 (Basic), P-06 | C12, C13 |
| | Taster RESET/BOOT | KMR221G | TS-1187A-B-A-B | SW1, SW2 |
| 4 AUTOTERM/1-Wire | Pegelwandler | TXU0202 | diskret, siehe 2.A | Q5–Q9, R16–R18, R36–R39 |
| | 5-V-Regler | TPS7B6950-Q1 | 78L05 (UTC, SOT-89) | U10 |
| | ESD AUTOTERM | PESD | SRV05-4 | U11 |
| | 1-Wire-Schalter | TPS22945 | AO3401A, Strombegrenzung MMBT5401 + 10 Ω, Ansteuerung 2N7002 | Q10–Q12, R40–R42 |
| | ESD 1-Wire | PESD3V3S2UT | SRV05-4 (DQ, 3V3_SENSOR_SW; VP an 3V3_CORE) | U12 |
| 5 Taster/LED | Ring-LED | BCR421 + PTC | High-Side-Stromquelle MMBT5401, Rs = 51 Ω + 10 Ω; PWM schaltet Quelle (Q15) und Rückleiter (Q16) | Q13–Q16, R43–R46, R24, R25 |
| | ESD Taster | PESD3V3S2UT | SRV05-4 | U13 |
| | Diagnose-Sperrdioden | BAS116 | 1N4148WS | D15–D18 |
| | LEDs | LTST-C190KRKT | KT-0603R | D11–D14, D19–D21 |
| | DIAG-Taster, Q1 | KMR221G, 2N7002K | TS-1187A, 2N7002 | SW3, Q1 |

## 2. Simulationsnachweise (ngspice, reproduzierbar)

`sim/v05_revc_bloecke.py` (KiCad-Python) und `sim/v01_transienten.py`. MOSFET-Schwellen an beiden Datenblattgrenzen.

**A AUTOTERM-UART (A-03, A-05).** TX: Leitung → R16 → Q5 (Gate = OE) → Q6 (Gate = TX-GPIO) → GND; Pull-up 4,7 kΩ an 5V_F
über Q7 (P-FET), nur bei OE HIGH. RX: Leitung → R17 1 kΩ → Q9 2N7002, Drain mit 10 kΩ an OE.

| Fall | Ergebnis |
|---|---|
| TX, OE frei, 9600 Bd | HIGH ≥ 4,77 V, LOW 0,00 V, Anstieg 4,5–5,3 µs (≤ 5 % der Bitzeit) |
| TX, OE gesperrt | Leitung 0 V an 100 kΩ, **0,0 µA** in die Heizung |
| TX, Heizung aus (5 V fehlt) | 0,8–1,2 µA (nur Leckströme) |
| RX | HIGH 3,30 V, LOW 0,00 V; Last der Heizungsleitung 49 µA statisch |
| Rückspeisung | kein DC-Pfad von 3V3/5V in die Heizung bei OE LOW |

Beide Richtungen sind invertiert → Firmware: UART-Signalinvertierung (TX und RX).

**B Ring-LED (B-03).** Strom 10,1–11,2 mA bei VIN_SYS 4,4–28,6 V; aus: 0 mA; Kurzschluss LED+ nach GND: begrenzt auf
10,2–11,2 mA. Temperatur/Streuung VBE 0,5…0,7 V → 8,2…11,5 mA (< 20 mA). Verlustleistung Q13 siehe Abschnitt 7.

**C 1-Wire-Versorgung (P-07).** 3 × DS18B20 (4,5 mA): 3,255 V. Kurzschluss am Stecker: 58–60 mA, 3V3_CORE bleibt
3,297 V. Default aus (R19 Pull-down): 0 mA, auch bei Kurzschluss.

**D USB-Sanftanlauf (P-04, P-05)**, Werte nach V-07: VIN_SYS > 4 V nach 22–68 ms, Einschaltladung 27 µC in der ersten ms
(USB 2.0: ≤ 10 µF Ersatzkapazität = 50 µC; überwiegend C2 + C32 am Stecker). 12 V an VIN_SYS bei offenem USB:
VBUS 0,002 mV (keine Rückspeisung).

**V-07 USB-Überspannung** (`sim/v07_usb_ueberspannung.py`): Ziel ist, dass ein defektes oder nicht normgerechtes
Netzteil bis 20 V (+5 %) nichts beschädigt. Eine Abschaltung bräuchte eine Referenz (Z-Diode/TL431, nur Extended);
stattdessen sind alle Bauteile im USB-Pfad so bemessen, dass sie 21 V dauerhaft vertragen. Rev-C-Erstentwurf
zum Vergleich: VGS Q2/Q3 bis 15,5 V, VGS Q4 bis 19,8 V, VDS bis 37,7 V, U1 an VBUS → Zerstörung.

| Fall (Kabel 1 µH, Sprung 1 µs) | VBUS max | VGS Q2/Q3 | VGS Q4 | VDS max | VIN_SYS |
|---|---|---|---|---|---|
| 20 V einstecken | 25,3 V | 9,7 V | 8,0 V | 24,3 V | 19,7 V |
| 21 V einstecken (auch mit 14 V Batterie) | 26,4 V | 10,2 V | 8,4 V | 25,3 V | 20,7 V |
| Betrieb 5 V → 21 V in 100 µs | 21,0 V | 9,9 V | 8,4 V | 7,4 V | 20,7 V |
| Grenze (Datenblatt) | – | 12 V | 12 V | 30 V | 36 V |

Normalbetrieb: bei 5 V und 450 mA fallen über Q2+Q3 100–177 mV ab; bei 4,4 V (USB-Minimum am Gerät) und 500 mA
bleibt VIN_SYS ≥ 3,67 V (LMR43610 regelt ab ≈ 3,4 V bei 0,5 A). ESD 8 kV auf VBUS ohne Klemmdiode: C2 + C32 begrenzen
auf ≈ 1 V Anstieg. Bei 20 V an USB läuft das Board weiter (VIN_SYS 19,7 V; Buck 36 V, D4 40 V, C5/C32 50 V).

**V-01 Eingangstransienten (P-03), Rev-C-Bestückung** (SS210, C26 2,2 µF, C6 + C28):

| Puls | V(J1) | VIN_SYS max/min | UR D2 | E D1 |
|---|---|---|---|---|
| 2a +112 V / 2 Ω / 100 µs | 37,6 V | 28,1 / 13,5 V | 13,2 V | 21,2 mJ |
| 1 −150 V / 10 Ω / 2 ms | −31,3 V | 13,5 / 4,8 V | 44,8 V | 189 mJ |
| 3a −220 V / 50 Ω | −25,3 V | 13,5 V | 38,8 V | – |
| 3b +150 V / 50 Ω | 14,2 V | 13,5 V | 12,5 V | – |

VIN_SYS ≤ 28,1 V (LMR43610 ≤ 36 V); D2 sperrt ≤ 44,8 V (SS210 100 V). V-01 rechnet mit 1 W Dauerlast; mit WLAN-Last
reicht die Pufferung bei Puls 1 ohne USB nicht (V-08). Ohne C1 stiege VIN_SYS auf 33,5–35,5 V und
fiele bei Puls 1 auf 1–2 V → **C1 (47 µF Elko, Extended) bleibt**.

**V-03 AUTOTERM-Versorgung mit 78L05** (`sim/v03_autoterm.py`, Iq 5,5 mA ungünstig, Last R36 1,06 mA):
AUTOTERM_5V_F = 5,00 V ab 9 V an J2.1; Stromaufnahme aus der Heizungsleitung 7,2–7,9 mA bei 9–16 V (Rev B ≈ 1 mA,
TPS7B69 Iq 15 µA). Pulse 2a/1/3a/3b und ESD 8 kV: U10-Eingang ≤ 22,0 V (78L05 ≤ 30 V), nie negativ (D22),
5V_F bleibt 5,00 V, D7 unter seiner Pulsgrenze. 24 V DC an J2.1 ist keine Anforderung (P-01), D7 leitet dort.

**V-04 Buck mit Rev-C-Bestückung** (`sim/v04_buck.py`, ungünstige Datenblattwerte, L −20 %): L1 8,2 µH
FNR5040S8R2MT → Stromwelligkeit **33–40 %** bei 10–14,8 V (16 V: 41 %; mit 6,8 µH waren es 41–50 %), Spulenstrom
max. 1,20 A bei 1 A (Grenze 1,4 A, Isat ≥ 2,7 A), Ausgangswelligkeit ≤ 1,3 mV, Wirkungsgrad 90–94 % (6,8 µH: 86–92 %).
Störspannung an der 12-V-Leitung bei 1 MHz **45,5 dBµV** (Rev B 51,2 dBµV), 2 MHz 24,1 dBµV.
Rechnerisch mit ±20 % Toleranz: 22–40 % bei 10–16 V. Bei USB-Betrieb (VIN_SYS ≈ 4,6 V) liegt die Welligkeit
physikalisch bedingt bei 9–14 %; TI legt die Auslegung auf VIN = 13,5 V (Tab. 9-2, Fußnote 2), kleinere Welligkeit
ist für Stabilität und Strombegrenzung unkritisch.

**V-06 Netzsprung 10 ↔ 14 V** (`sim/v06_netzsprung.py`, z. B. Ladegerät schaltet zu): gemitteltes Modell der
Spitzenstromregelung des LMR43610, Regelbandbreite eingegabelt 15 kHz (ungünstig) / 50 kHz, Sprung in 1 µs bzw. 100 µs,
Last 50 mA und 650 mA: 3V3_CORE weicht höchstens **3,8 mV** ab. Sprung zusammen mit WLAN-Sendeburst 0,1 → 0,65 A:
3,195–3,402 V (fast ganz durch den Lastsprung). Grenze 3,0–3,6 V eingehalten. Fällt die Batterie von 14 auf 10 V,
hält D2 die Ladung in C1; VIN_SYS sinkt nur mit dem Laststrom. Statisch garantiert TI 3,27–3,33 V für VIN 3,6–36 V.

**V-08 Gesamtsimulation der Versorgung** (`sim/v08_gesamt_versorgung.py`): 12-V-Eingang mit D1/D2/C26/FB1/C1,
USB-Pfad (Endstand V-07), D4, Buck (Modell V-06 mit UVLO-Hysterese 3,6/3,0 V und Sanftanlauf bzw. Recovery from
Dropout nach Datenblatt 8.3.8), Lasten gleichzeitig: ESP32 80 mA mit WLAN-Bursts 0,45 A, 1-Wire 4,5 mA, Ring-LED an.

| Szenario | 3V3_CORE | VIN_SYS | Ergebnis |
|---|---|---|---|
| 12 V allein / USB 5 V allein / USB 4,4 V allein | 3,231–3,370 V | 11,6 / 4,5 / 3,9 V | ok |
| USB an, 12 V zu- bzw. abgeschaltet (Quellenwechsel, P-06) | 3,231–3,370 V | 4,5…11,7 V | ok |
| 12 V an, USB ein- bzw. ausgesteckt | 3,231–3,368 V | 11,6 V | ok |
| USB an, Batterie 10 → 14 V in 1 µs | 3,231–3,368 V | 9,6…13,7 V | ok |
| 12 V 2 ms unterbrochen (mit/ohne USB) | 3,231–3,368 V | ≥ 10,2 V | ok |
| Puls 2a (+112 V) mit USB | 3,231–3,368 V | ≤ 28,1 V | ok |
| Puls 1 (−150 V, 12 V 10 ms getrennt) mit USB | 3,231–3,369 V | ≥ 4,5 V | ok |
| Puls 1 ohne USB / 12 V 20 ms unterbrochen ohne USB | bricht ein, danach 3,300 V ohne Überschwingen | – | Brownout-Reset (erwartet) |

Die Schwankung 3,231–3,370 V kommt von den WLAN-Lastsprüngen, nicht von den Quellenereignissen. Keine Rückspeisung
nach VBUS ohne USB (0,000 V), Ring-LED-Strom in allen Fällen 9,2–11,1 mA. **Pufferzeit** bei Ausfall der 12 V ohne
USB: **7,1 ms** bis 3V3 < 3,0 V (C1 47 µF, WLAN-Last). Längere Unterbrechungen (z. B. ISO-Puls 1 mit getrennter
Versorgung) führen ohne USB zu einem definierten Reset über den ESP32-Brownout (U-04); 3V3 überschreitet beim
Wiederanlauf nie 3,6 V.

**Regressionstest 17.10.2026:** V-01, V-03, V-04, V-05, V-06, V-07 und V-08 mit dem Endstand des Schaltplans neu
gerechnet – alle Ergebnisse wie oben, keine Grenzverletzung (die Zeilen „ALT“ in V-07 zeigen den verworfenen Erstentwurf).

**2N7002 an der Schwellgrenze** (VGS(th) 2,5 V, Gate 3,3 V): LED-Strom unverändert 10,1–10,8 mA, Spannungsabfall
an Q16 ≤ 0,34 V.

**Nicht simuliert** (kein brauchbares Modell, Nachweis über Datenblatt/Rechnung): Regelschleife LMR43610 nur als
gemitteltes Ersatzmodell (V-06; TI-Modell verschlüsselt, interne Kompensation nicht veröffentlicht), ESP32, PCF8563-Oszillator (Lastkapazität gerechnet), ESD-Klemmung SRV05-4
(Datenblatt), RC-Reset (τ = 10 ms). Die Halbleitermodelle sind Ersatzmodelle aus Datenblattwerten (MOSFET Level 1
an beiden Schwellgrenzen), keine Herstellermodelle.

## 3. Datenblattprüfung (Auszug)

| Bauteil | Prüfpunkt | Wert | Ergebnis |
|---|---|---|---|
| LMR43610 (TI SNVSBY5B 9.2.2) | CIN ≥ 4,7 µF keramisch, Nennspannung ≥ VIN max (besser 2×) + 100 nF nah | C6 + C28 2 × 4,7 µF 50 V, C7 100 nF | ✓ |
| LMR43610 Tab. 9-2 (1 MHz, 3,3 V) | COUT nominal 1 × 22 µF, minimal 2 × 10 µF, max. ≈ 10 × Auslegung | 5 × 4,7 µF + 2 × 22 µF = 67,5 µF Nennwert | ✓ |
| LMR43610 Tab. 9-2 | CBOOT 100 nF, CVCC 1 µF | C9, C8 | ✓ |
| LMR43610 Tab. 9-2, 9.2.2.3 | L 8,2 µH, Welligkeit 20–40 %, Isat ≥ IPEAKMAX (max. 2,1 A) | FNR5040S8R2MT 8,2 µH ±20 %, Isat min. 2,7 A, DCR max. 62 mΩ, −40…+125 °C; Land Pattern = KiCad `L_Changjiang_FNR5040S` | ✓ |
| PCF8563T (NXP) | Quarz CL 7–12,5 pF, Rs ≤ 100 kΩ, Ctrim 5–25 pF an OSCI | 12,5 pF, 70 kΩ, 18 pF | ✓ |
| PCF8563T | IDD 0,25–0,5 µA; I²C-Eingänge bis 6,5 V unabhängig von VDD (P-09) | | ✓ |
| 78L05 (UTC) | VIN max 30 V, Dropout 1,7 V, Iq 2–5,5 mA, CIN 0,33 µF / COUT 0,1 µF empfohlen | U10-Eingang ≤ 22,0 V (V-03), C20 1 µF, C27 10 µF; Iq aus der Heizungsleitung | ✓ |
| SRV05-4 | 5 V Arbeitsspannung, 3,5 pF, IEC 61000-4-2 8 kV Kontakt, IR ≤ 5 µA | USB, UART, 1-Wire, Taster | ✓ |
| MMBT5401 | 150 V, 600 mA, Pd 300 mW, RθJA 417 K/W | siehe Abschnitt 7 | ✓ mit Layoutauflage |
| AO3401A / AO3400A | 30 V, VGS ±12 V | Gate-Ansteuerung ≤ 12 V nur bei Q7 (5 V) und Q2/Q3 (≤ 5,5 V) | ✓ |
| 2N7002 | 60 V, VGS(th) 1,0–2,5 V; RDS(on) nur bei 4,5/10 V spezifiziert | Gate 3,3 V aus GPIO; größter Strom Q16 11 mA, an der Schwellgrenze simuliert (Abschnitt 2) | ✓ |
| 1N4148WS | IR ≤ 25 nA bei 20 V (G-05 ≤ 5 µA) | | ✓ |
| KT-0603R | IF max 20 mA | Diagnose/Status 0,5–1,5 mA | ✓ |

## 4. Abweichungen vom Phase-1-Konzept

| Konzept | Umsetzung | Grund |
|---|---|---|
| 1-Wire-Begrenzer MMBT3904 (NPN) | MMBT5401 (PNP, Basic) | High-Side-Messung an 3V3_CORE braucht einen PNP; gleicher Typ wie in der LED-Quelle (eine BOM-Zeile) |
| RTC-Backup BAT54C (Preferred) | 2 × 1N4148WS (Basic) | Teil schon in der BOM; bei 0,5 µA Vf ≈ 0,35 V, RTC_VDD ≈ 2,9 V; Zelle liefert bei vorhandener 3V3 praktisch nichts |
| Taster TS-1088-AR02016 | TS-1187A-B-A-B (Basic, C318884) | KiCad-Footprint vorhanden, 5,1 × 5,1 mm, besser bedienbar (M-08) |
| Rs Ring-LED 62 Ω | R43 51 Ω + R46 10 Ω | 62 Ω nur als Extended; Reihenschaltung zweier Basic-Werte ergibt 61 Ω |
| C10–C13 5 × 4,7 µF | 5 × 4,7 µF am Buck + C12/C13 22 µF X5R am Modul | P-06 verlangt ≥ 22 µF am WROOM-3V3-Pin; wirksam ≈ 50 µF gesamt (Rev B ≈ 70 µF) |
| C1 offen | C1 bleibt (Extended) | V-01, Abschnitt 2 |

## 5. Ruhestrom (A4, Standby < 0,5 mA bei 12 V)

| Verbraucher | typisch | ungünstig |
|---|---|---|
| ESP32-S3 Deep-Sleep (RTC-Timer, RTC-Speicher) | 8 µA | 10 µA |
| PCF8563T | 0,25 µA | 0,5 µA |
| SRV05-4 U12, U13 (VP an 3V3) | < 0,1 µA | 10 µA |
| Leckstrom Q10, Q12, Q1 (aus) | < 0,1 µA | 3 µA |
| Summe 3V3 | ≈ 8,5 µA | ≈ 24 µA |
| an 12 V (η ≈ 70 %) | ≈ 3,3 µA | ≈ 9,4 µA |
| LMR43610 Ruhestrom | 1,5 µA | 2 µA |
| D1 SMBJ18CA bei 12 V | < 0,1 µA | 1 µA |
| C1 Elko (0,01·C·U bei Nennspannung) | 1–2 µA | 16 µA |
| LED-Quelle aus (Q15 Leckstrom) | < 0,1 µA | 1 µA |
| **Summe 12 V** | **≈ 7 µA** | **≈ 30 µA** |

Alle Pull-downs (OE, SENSOR_EN, LED-PWM, DIAG_RUN, Status) liegen auf LOW-Pegel und führen keinen Strom; DIAG_K
ist ohne Tastendruck offen. Der 78L05 (2–5,5 mA) wird aus der Heizungsleitung versorgt, nicht aus J1.
Pufferzeit RTC (P-08): CR1225 ≈ 48 mAh / (0,5 µA RTC + ≤ 0,5 µA Leckstrom D5) ≈ 5 Jahre.

## 6. Prüfungen

- **ERC**: 0 Verstöße.
- **Netzliste (N-05)**: alle geänderten Netze einzeln geprüft (u. a. `AUTOTERM_OE`, `AUTOTERM_RX_3V3`, `Net-(Q10-G)`,
  `Net-(Q10-S)`, `3V3_SENSOR_SW`, `1WIRE_DQ_C`, `BUTTON_N_C`, `LED_CC_PLUS`, `LED_PWM_MINUS`, `Net-(Q13-B)`,
  `Net-(Q13-E)`, `RTC_VDD`, `VBAT`).
- **Bauteilliste**: `tools/set_bom_fields.py` setzt LCSC/MPN/Hersteller verbindlich; Live-Prüfung
  [doc/RevC_BOM_Pruefung.md](doc/RevC_BOM_Pruefung.md). J3/J4 (Molex Nano-Fit) bei JLCPCB ohne Lager – werden wie
  bisher von Hand bestückt und selbst beschafft.

| Typ (JLCPCB-bestückt) | Rev B | Rev C |
|---|---|---|
| Extended | 28 | **7**: U4 ESP32, J5 USB-C, U3 LMR43610, L1, D1/D7 SMBJ18CA, BT1-Halter, C1 Elko |
| Preferred (gebührenfrei) | 1 | 2: SRV05-4 (4 ×), PCF8563T |
| Basic | übrige | alle übrigen |
| Rüstgebühr (≈ $3 je Extended) | $74,40 | ≈ $21 |

## 7. Offene Punkte und Risiken

1. **Q13 bei Kurzschluss der Ring-LED-Leitung** (auch bei Betrieb an einem fehlerhaften 20-V-USB-Netzteil mit LED an): 154 mW bei 14,8 V, Tj ≈ 85 °C + 154 mW × 417 K/W ≈ 149 °C
   (Grenze 150 °C) bei 85 °C Umgebung; Kurzschluss bei 12 V: 122 mW, 51 K Erwärmung; Normalbetrieb 12 V: 85 mW. **Layoutauflage Phase 3**: Kollektor-
   und Emitterpad von Q13 mit ≥ 1 cm² Kupfer (RθJA ≈ 250 K/W → Tj ≈ 124 °C). Doppelfehler (Kurzschluss + 85 °C),
   M-02 ist SOLL.
2. **AUTOTERM-Leitung**: RX belastet die Heizungsleitung statisch mit 49 µA.
3. **Firmware**: UART TX und RX invertieren; ESP32-Brownout-Detektor einschalten (U-04); PCF8563-Treiber,
   CLKOUT abschalten; SENSOR_EN/LED-PWM/OE erst nach Initialisierung setzen.
4. Dokumente Rev B (`Schaltungsentwurf.md`, `Bauteilliste.md`) beschreiben Rev B; dieser Bericht ist die Änderungsbasis
   für Rev C.

## 8. Nächster Schritt

Nach Freigabe: Phase 3 – Platine Rev C neu platzieren (Abgleich aus dem Schaltplan, Footprints neu), Platzierungs-
meilenstein zur Freigabe, danach Routing.
