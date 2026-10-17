# Rev C (Kostensenkung) – Phase 1: Bauteilkonzept

Stand 17.10.2026, Branch `claude/revC-costdown` (Ausgangspunkt Tag `revB-costopt`). Rev B wird nicht bestellt.

## 1. Ziel und Vorgaben

- So viele Bauteile wie möglich aus dem JLCPCB-**Basic**-Sortiment, **Extended** nur wo es keine Basic-Lösung gibt
  (Ziel ≤ 5, realistisch 6–7). „Preferred Extended“ (keine Rüstgebühr) wird wie Basic behandelt.
- Anforderungsdokument Teil A und Datenblätter bleiben verbindlich. Vom Auftraggeber am 17.10.2026 freigegebene
  Vereinfachungen:
  - USB-eFuse durch Diode ersetzt;
  - Reset-Supervisor durch RC plus ESP32-Brownout ersetzt;
  - diskreter Pegelwandler und diskreter LED-Treiber;
  - 1-Wire-Schalter als P-MOSFET mit Strombegrenzung.
- Layout darf vollständig neu platziert und geroutet werden. Ablauf phasenweise mit Freigabe (N-06).

Stand Rev B: 28 verschiedene Extended-Teile, Rüstgebühr $74,40, Angebot $194,79 für 5 Platinen.

## 2. Funktionen und Bauteile

Typ: **B** = Basic, **P** = Preferred (gebührenfrei), **E** = Extended (Gebühr ≈ $3).

| Funktion | Rev B | Rev C | Typ | Datenblatt-/Anforderungsprüfung |
|---|---|---|---|---|
| Modul | ESP32-S3-WROOM-1U-N16R8 | unverändert (U-01 festgelegt) | **E** | kein ESP32 im Basic-Sortiment |
| USB-C | GCT USB4105 | unverändert | **E** | keine USB-C-Buchse im Basic-Sortiment |
| 3,3-V-Buck | LMR43610MB3RPER | unverändert | **E** | einziger Kandidat mit Ruhestrom < 0,5 mA (A4) und 36 V; Basic-Typen 2–4 mA oder ≤ 28 V |
| Buck-Induktivität | FAUL0420-6R8MT | unverändert | **E** | keine Leistungsinduktivität im Basic-Sortiment |
| TVS 12 V (D1, D7) | SMBJ18CA | unverändert (eine BOM-Zeile) | **E** | Basic nur 6,5/6,8 V |
| Knopfzellenhalter | MY-1225-01-J | unverändert (P-08) | **E** | kein Halter im Basic-Sortiment |
| Eingangs-Elko C1 | 47 µF 35 V | unverändert, **oder** keramisch (Basic) falls V-01 es erlaubt | E / B | wird in Phase 2 per SPICE entschieden: C1 begrenzt VIN_SYS bei Puls 2a auf 28,6 V (LMR43610 Betrieb ≤ 36 V) |
| ESD USB, AUTOTERM, 1-Wire, Taster (U1, D3, D8, D9, D10) | 4 verschiedene Teile | **SRV05-4** (ProTek, C85364) je Stecker, 4 Kanäle + VDD-Klemme, 3,5 pF | **P** | IEC 61000-4-2 8 kV Kontakt, 5 V Arbeitsspannung; 3,5 pF erfüllt A-05/W-02 und USB Full Speed |
| USB-Pfad (U2 eFuse) | TPS259470L | **Sanftanlauf-P-FET AO3401A** (C15127) + **Schottky B5819W** (C8598) | B | P-05 (keine Rückspeisung) bleibt; USB-Einschaltstrom über RC am Gate begrenzt (USB 2.0, ≤ 10 µF Ersatz); keine Überspannungs-/Strombegrenzung mehr (freigegeben) |
| Verpolschutz D2 | SS16 (60 V) | **SS210** (100 V, 2 A, C14996, SMA) | B | V-01: 45 V Sperrspannung bei Puls 1 |
| ODER-Diode D4 | SS16 | **B5819W** (40 V, 1 A) | B | sieht höchstens VIN_SYS 28,6 V |
| Reset (U5) | TPS3808 | **RC an EN** (10 kΩ / 1 µF, Espressif) + ESP32-Brownout-Detektor (Firmware) | B | U-04 teilweise durch Firmware (freigegeben) |
| RTC (U6) | RV-8263-C8 | **PCF8563T** (NXP, C7440) + Quarz **Q13FC13500004** (C32346, 12,5 pF, 70 kΩ) + Trimmkondensator ≈ 20 pF C0G | P + B | NXP: Last 7–12,5 pF, Rs ≤ 100 kΩ, Ctrim 5–25 pF ✓; 0,25–0,5 µA; I²C-Eingänge bis 6,5 V unabhängig von VDD (P-09) ✓; INT Open-Drain (R-02) ✓; ±20 ppm Quarz (R-01) ✓ |
| RTC-Backup | im RV-8263 | **BAT54C** (C37704) als Dioden-ODER 3V3/Zelle | P | Zelle wird nie geladen (P-08); 2 µA max Sperrstrom; Pufferzeit CR1225 (≈ 48 mAh) / ≈ 1 µA → Jahre |
| AUTOTERM-Pegelwandler (U7) | TXU0202 | diskret: **AO3400A** (C20917) als bidirektionaler MOSFET-Wandler je Leitung; 5-V-Pull-up über OE-geschalteten P-FET **AO3401A** | B | A-03: TX hochohmig solange OE LOW oder 5 V fehlt; keine Rückspeisung (Body-Diode sperrt 5 V → 3,3 V); Zeitverhalten bei UART-Baudrate per SPICE in Phase 2 |
| AUTOTERM-5-V-Regler (U10) | TPS7B6950-Q1 | **78L05** (UTC, SOT-89, C71136) | B | VIN max 30 V (V-03: max 22,4 V) ✓; Dropout 1,7 V; Iq 2–5,5 mA aus der Heizungsleitung (nicht aus dem 12-V-Eingang, A4 unberührt) |
| 1-Wire-Versorgung (U8) | TPS22945 | **AO3401A** + Strombegrenzung mit **MMBT3904** (C20526) und Messwiderstand | B | P-07: Kurzschluss begrenzt (≈ 60 mA), 3V3_CORE bleibt stabil; Default aus (Pulldown) |
| Ring-LED-Treiber (U9 + F1) | BCR421 + PTC | **High-Side-Stromquelle MMBT5401** (150 V PNP, C8326) ≈ 10 mA + **2N7002** (60 V, C8545) als PWM-Schalter | B | B-03: Strom auch bei Kurzschluss im 3-m-Kabel begrenzt → F1 entfällt; aus 12 V und USB (≥ 4,4 V) betreibbar; Default aus |
| Sperrdioden Diagnose (BAS116 × 6) | BAS116 | **1N4148WS** (C2128, schon im BOM) | B | Sperrstrom 25 nA bei 20 V; G-05 ≤ 5 µA ✓ |
| LEDs (7 ×) | LTST-C190KRKT | **KT-0603R** (C2286) | B | Vf ≈ 1,9 V; 0,5–1 mA (G-05) |
| Taster SW1–3 | KMR221GLFS | **TS-1088-AR02016** (C720477, 4 × 3 mm) | B | M-08 zugänglich |
| Q1 | 2N7002K | **2N7002** (C8545) | B | |
| C6 (Buck-Eingang) | 10 µF 50 V X7R | **2 × 4,7 µF 50 V X7R 1206** (C29823) | B | TI: ≥ 4,7 µF wirksam, X7R ✓ |
| C10–C13 (Buck-Ausgang + Modul) | 4 × 22 µF 16 V X7R | **5 × 4,7 µF 50 V X7R 1206** (C29823) am Modul/Buck | B | TI 1 MHz: ≥ 2 × 10 µF; P-06 ≥ 22 µF ✓ (23,5 µF nominal, kaum DC-Bias bei 3,3 V) |
| C8 (VCC) | 1 µF 16 V X7R 0603 | **1 µF 50 V X7R 0805** (C28323) | B | |
| C26 | 1 µF 50 V X7R 0603 | **2,2 µF 50 V X7R 1206** (C50254) | B | V-04: Störspannung 1 MHz ≈ 45 dBµV (wie Rev A 2,2 MHz) |
| Widerstände, übrige C | Basic | Basic | B | |
| J1–J4 | Molex | unverändert (Handlötung, nicht bestückt) | – | |

## 3. Ergebnis

| | Rev B | Rev C (Konzept) |
|---|---|---|
| Extended | 28 | **6–7** (Modul, USB-C, Buck, Induktivität, SMBJ18CA, Knopfzellenhalter, ggf. C1) |
| Preferred (gebührenfrei) | 1 | 3 (SRV05-4, PCF8563T, BAT54C) |
| Rüstgebühr | $74,40 | ≈ $18–21 |
| Bauteile (5 Platinen) | $54 | ≈ $30 (Schätzung) |
| Angebot gesamt | $195 | **≈ $115–120** (Schätzung) |

Das Ziel „≤ 5 Extended“ wird nicht ganz erreicht. Für die verbleibenden sechs Funktionen gibt es kein Basic-Teil, das
Anforderungen und Datenblätter erfüllt.

## 4. Folgen für die Anforderungen

| Anforderung | Rev C | Bewertung |
|---|---|---|
| U-04 Reset bei Unterspannung | RC + ESP32-Brownout (Firmware: BOD aktivieren) | freigegeben; Abnahmetest 14 prüft |
| USB-Schutz | ohne Überspannungsabschaltung und Strombegrenzung | P-04/P-05 erfüllt; freigegeben |
| A-03, P-07, B-03, P-08, R-01/02, G-05, P-03 | erfüllt mit diskreten Basic-Schaltungen | Nachweis in Phase 2 per SPICE (Pegelwandler, Stromquelle, Strombegrenzung, Sanftanlauf, Eingang V-01 ohne/mit C1) |
| Firmware | UART-TX ggf. invertiert, BOD einschalten, RTC-Treiber PCF8563 | Hinweis für die Firmware |

## 5. Nächster Schritt (Phase 2)

Schaltplan Rev C:

- geänderte Blöcke neu zeichnen, ERC und Netzlistenprüfung (N-05);
- SPICE-Nachweise: V-01 neu (Eingang mit/ohne C1, SS210), V-03 neu (78L05), V-05 Pegelwandler,
  V-06 LED-Stromquelle, V-07 1-Wire-Strombegrenzung, V-08 USB-Sanftanlauf;
- Ruhestrombudget A4 neu, Bauteilliste mit Live-Prüfung.
