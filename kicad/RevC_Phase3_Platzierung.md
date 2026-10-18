# Rev C – Phase 3, Schritt 3–5: Platzierungsbericht

Stand 18.10.2026, Branch `claude/revC-costdown`.

Grundlagen:
- [Floorplan](RevC_Phase3_Floorplan.md), freigegeben 18.10.2026: E-1 Testpunkte unten, E-2 SW3, E-3 Zonen, E-4 Regel nur Rev-C-Teile
- [PCB Layout Engineering Instructions](../docs/PCB_Layout_Engineering_Instructions.md)

Werkzeuge (reproduzierbar):
- `tools/place_revc.py`: Platzierung,
- `tools/update_footprints.py`: Footprints aus der Bibliothek nachladen,
- `tools/check_placement_revc.py`: Platzierungsprüfung,
- `tools/trial_route_revc.py`: Routing-Probelauf auf einer Kopie,
- KiCad-DRC mit Schaltplan-Parität.

Geroutet wird erst nach Freigabe dieses Berichts.

## 1. Ergebnis

| Kriterium | Ergebnis |
|---|---|
| Footprints | 167 (160 Schaltplanbauteile + 4 Löcher + 3 Passermarken), 139 oben, 28 Testpunkte unten |
| Schaltplan-Parität | 0 Abweichungen |
| Platzierungsbedingte DRC-Fehler | 0 (Courtyards, Kontur, Löcher, Abstände) |
| Datenblatt-Abstände (37 Prüfpunkte) | alle eingehalten (Abschnitt 4) |
| Luftlinien | 176, Summe 944 mm, 93 Kreuzungen (Rev B: 147 / 918 mm / 100) |
| Routing-Probelauf | 0 Verletzungen, 2 kurze offene Versorgungsstücke, alle Signale geroutet (Abschnitt 6) |

![Rendering Oberseite](doc/RevC_Platzierung_2_Bestueckung.png)

![Platzierung mit Zonen](doc/RevC_Platzierung_2_Zonen.png)

![Rendering Unterseite (Testpunkte, gespiegelt)](doc/RevC_Platzierung_2_Unterseite.png)

## 2. Platzierungsentscheidungen je Block

### Z1 12-V-Eingang
- **D1 (TVS):** quer über J1, GND-Pad über J1.2, BATT über J1.1.
- **Kette nach oben:** D2 → FB1 → VIN_SYS in Flussrichtung.
- **C26:** an 12V_PROT vor FB1.
- **C1:** links mit + zum Buck-Eingang.

### Z2 Buck (TI SNVSBY5B 9.5.1/9.5.2)
- **U3** mit VIN links und SW rechts unten.
- **CIN:** C7 (100 nF) direkt an VIN/GND (1,6 mm), C6/C28 daneben, gleiche Ausrichtung (VIN unten).
- **CBOOT:** C9 zwischen BOOT und SW (1,5 mm).
- **CVCC:** C8 an Pin 7.
- **L1:** Pad 1 am SW-Pin (3,7 mm).
- **COUT:** C10/C11/C29 direkt über L1, C31 rechts unter L1, C30 links oben als Bulk über L3.
- Die Pad-Lage der Buck-Kondensatoren ist fest vorgegeben (CIN: VIN zur VIN-Fläche; COUT: 3V3 zur Spule), nicht automatisch gedreht.

### Z3 Diagnose
- **LED-Bild nach G-01:** mechanischer Anker, unverändert.
- **Darunter:** Vorwiderstände in einer Reihe, dann Entkoppeldioden D17/D18 und Q1.
- **D15/D16 (12 V/USB):** unter H1 neben SW3 (DIAG_K), weil der größere Taster TS-1187A die Rev-B-Lage belegt.

### Z4/Z6 RTC, Reset, Status
- **Modul:** C14 100 nF an Pad 2 (2,1 mm), C12/C13 22 µF daneben (P-06), EN-RC R7/C15 an Pad 3.
- **Status:** Vorwiderstände und Pulldowns R32–R35 in einer Spalte neben D20/D21.
- **RTC:**
  - U6 (SOIC-8) unter der Statusspalte, so weit rechts wie die USB-Serien-R zulassen.
  - Quarz Y1 links an OSCI/OSCO (2,5/2,8 mm), Trimmkondensator C16 an OSCI, C19 an VDD.
  - R12–R14 darunter, D5/D6 (Dioden-ODER) unter der Knopfzelle.
  - **Abweichung vom Floorplan:** U6/Y1 ragen von Z6 bis 2,5 mm in den oberen Rand von Z10 und Z4. Z10 bleibt bei etwa 57 % Auslastung.
- **Fan-out-Streifen** x 150,9–152,2 vor den Modulpads 4–12: frei.

### Z5/Z7 Modul, BOOT
- **R9/R10 (USB):** an Pad 13/14 (1,8 mm).
- **R8 (BOOT-Pull-up):** in der Ecke zwischen SW2 und J5.
- **R11 (UART-TX):** über dem Modul, weil der breitere Rev-C-Taster SW1 den Rand belegt (6,2 mm zu Pad 37).

### Z8 USB (V-07)
- **U1 SRV05-4** vor J5 (3,3/5,2 mm zu D−/D+).
- **CC-Widerstände:** R1/R2 direkt an den CC-Pins.
- **VBUS:** C2 und Dämpfung R47/C32 am VBUS-Pin.
- **Rückstromsperre:** Q2/Q3 unter J5, Sources auf gleicher Höhe (kurze Source-Verbindung); Gate-Netz C3/R4/R3, Q4, R5/R6 darunter; C4 Gate–Drain.
- **ODER-Diode:** D4 unten, mit Via auf die VIN_SYS-Fläche.
- **DNP-Abgleich:** C17/C18 am Paar.

### Z9 AUTOTERM
- **Schutz an J2:** D7 (TVS) quer über J2.1/J2.2. U11 (SRV05-4) mit IO oben: RX links (J2.4), TX rechts (J2.3), ohne Kreuzung durchgeschleift nach oben.
- **RX links:** R17 → Gate Q9 direkt darüber.
- **TX rechts:** R16 → Q5 (OE) → Q6 (TX_3V3).
- **Pull-up-Schalter:** Q7/Q8/R37 oben an 5V_F, R36 direkt an Q7.
- **5-V-Regler:** U10 (78L05) rechts mit C20 an IN und C22/C27 an OUT, dahinter R15/D22 von AUTOTERM_12V.

### Z10 Taster/Ring-LED
- **Taster:** U13 über J4.1, RC (R22/R23/C25) in einer Spalte darüber.
- **Stromquelle:** Q13 mit Kollektor über J4.3, Q14 darüber, R43/R46 links und R44/R45 rechts.
- **PWM:** Q15 oben, Q16 über J4.4.
- **Wärme Q13** (Phase 2, 7.1): Kupferfläche LED_CC_PLUS zwischen Q13 und J4.3 auf L1, ergänzt auf L4 unter Z10 (wird beim Routing angelegt, Ziel ≥ 1 cm²).

### Z11 1-Wire
- **U12** über J3: DQ unten rechts, SENSOR_SW oben rechts, ohne Kreuzung.
- **Schalter:** Q10 (Drain über J3.1) mit Begrenzer Q11 links daneben, R40/R41 darüber.
- **Ansteuerung:** Q12 links unten.
- **Übrige:** R19–R21, C23/C24 am Rand.

### Testpunkte (E-1)
Alle 28 Testpunkte liegen auf der Unterseite unter ihrem Block. Sie halten Abstand zu Löchern und Durchsteckpads von J1–J5, BT1 und den Befestigungslöchern; DRC und Prüfskript sind ohne Befund.

## 3. Positionstabelle

Koordinaten in mm (Platinenursprung (100, 100), y nach unten), Drehung im KiCad-Sinn.

<details><summary>167 Footprints</summary>

| Block | Bauteil | Wert | x | y | Drehung | Seite |
|---|---|---|---:|---:|---:|---|
| B1 12-V-Eingang | C1 | 47uF | 105.60 | 128.90 | 180° | oben |
| B1 12-V-Eingang | C26 | 2.2uF | 113.30 | 129.00 | 180° | oben |
| B1 12-V-Eingang | D1 | SMBJ18CA | 111.40 | 134.90 | 0° | oben |
| B1 12-V-Eingang | D2 | SS210 | 117.30 | 133.80 | -90° | oben |
| B1 12-V-Eingang | FB1 | 600R | 117.30 | 128.40 | 90° | oben |
| B1 12-V-Eingang | J1 | 12V IN | 113.00 | 139.07 | -90° | oben |
| B1 12-V-Eingang | TP1 | BATT_12V_IN | 114.60 | 136.00 | 0° | unten |
| B1 12-V-Eingang | TP2 | 12V_PROT | 114.60 | 132.00 | 0° | unten |
| B1 12-V-Eingang | TP7 | GND | 110.00 | 132.00 | 0° | unten |
| B2 USB-Eingang | C2 | 1uF | 169.40 | 132.50 | 0° | oben |
| B2 USB-Eingang | C3 | 100nF | 163.40 | 139.30 | 0° | oben |
| B2 USB-Eingang | C4 | 10nF | 160.40 | 140.00 | 90° | oben |
| B2 USB-Eingang | C5 | 4.7uF | 161.20 | 132.70 | 0° | oben |
| B2 USB-Eingang | C17 | 10pF | 165.20 | 126.60 | 90° | oben |
| B2 USB-Eingang | C18 | 10pF | 165.20 | 129.70 | -90° | oben |
| B2 USB-Eingang | C32 | 4.7uF | 170.00 | 137.60 | -90° | oben |
| B2 USB-Eingang | D4 | B5819W | 161.70 | 145.00 | 0° | oben |
| B2 USB-Eingang | J5 | USB4105-GF-A-060 | 175.80 | 128.00 | 90° | oben |
| B2 USB-Eingang | Q2 | AO3401A | 165.60 | 134.60 | 0° | oben |
| B2 USB-Eingang | Q3 | AO3401A | 161.50 | 136.50 | 180° | oben |
| B2 USB-Eingang | Q4 | AO3400A | 167.00 | 141.90 | 180° | oben |
| B2 USB-Eingang | R1 | 5.1k | 169.40 | 130.90 | 180° | oben |
| B2 USB-Eingang | R2 | 5.1k | 169.40 | 124.90 | 180° | oben |
| B2 USB-Eingang | R3 | 1M | 163.40 | 142.70 | 0° | oben |
| B2 USB-Eingang | R4 | 1M | 163.40 | 141.00 | 0° | oben |
| B2 USB-Eingang | R5 | 150k | 170.50 | 142.00 | -90° | oben |
| B2 USB-Eingang | R6 | 100k | 167.00 | 145.30 | 180° | oben |
| B2 USB-Eingang | R47 | 1R | 169.40 | 134.20 | 0° | oben |
| B2 USB-Eingang | TP5 | USB_VBUS | 166.50 | 131.50 | 0° | unten |
| B2 USB-Eingang | TP6 | VBUS_PROT | 159.50 | 134.00 | 0° | unten |
| B2 USB-Eingang | TP15 | GND | 166.00 | 143.60 | 0° | unten |
| B2 USB-Eingang | U1 | SRV05-4 | 168.00 | 128.00 | 90° | oben |
| B3 3,3-V-Buck | C6 | 4.7uF | 106.20 | 119.60 | 90° | oben |
| B3 3,3-V-Buck | C7 | 100nF | 108.50 | 119.60 | 90° | oben |
| B3 3,3-V-Buck | C8 | 1uF | 112.45 | 116.60 | 0° | oben |
| B3 3,3-V-Buck | C9 | 100nF | 113.40 | 120.20 | 90° | oben |
| B3 3,3-V-Buck | C10 | 4.7uF | 115.45 | 116.80 | 90° | oben |
| B3 3,3-V-Buck | C11 | 4.7uF | 117.90 | 116.80 | 90° | oben |
| B3 3,3-V-Buck | C28 | 4.7uF | 103.60 | 119.60 | 90° | oben |
| B3 3,3-V-Buck | C29 | 4.7uF | 120.35 | 116.80 | 90° | oben |
| B3 3,3-V-Buck | C30 | 4.7uF | 109.45 | 115.60 | 90° | oben |
| B3 3,3-V-Buck | C31 | 4.7uF | 119.70 | 127.20 | -90° | oben |
| B3 3,3-V-Buck | L1 | 8.2uH | 117.10 | 122.00 | 0° | oben |
| B3 3,3-V-Buck | TP3 | VIN_SYS | 106.00 | 124.00 | 0° | unten |
| B3 3,3-V-Buck | TP4 | 3V3_CORE | 118.00 | 113.00 | 0° | unten |
| B3 3,3-V-Buck | U3 | LMR43610MB3RPER | 111.00 | 119.50 | 0° | oben |
| B4 MCU | C12 | 22uF | 146.00 | 104.30 | 180° | oben |
| B4 MCU | C13 | 22uF | 146.00 | 101.60 | 180° | oben |
| B4 MCU | C14 | 100nF | 150.40 | 104.80 | 180° | oben |
| B4 MCU | R9 | 22R | 150.60 | 118.83 | 180° | oben |
| B4 MCU | R10 | 22R | 150.60 | 120.40 | 180° | oben |
| B4 MCU | R11 | 510R | 170.50 | 101.20 | 180° | oben |
| B4 MCU | TP10 | U0TXD | 168.00 | 101.60 | 0° | unten |
| B4 MCU | TP11 | U0RXD | 171.00 | 103.20 | 0° | unten |
| B4 MCU | U4 | ESP32-S3-WROOM-1U-N16R8 | 162.00 | 112.00 | 0° | oben |
| B5 Reset/BOOT | C15 | 1uF | 150.40 | 106.38 | 180° | oben |
| B5 Reset/BOOT | R7 | 10k | 150.40 | 101.60 | 180° | oben |
| B5 Reset/BOOT | R8 | 10k | 173.40 | 121.55 | 0° | oben |
| B5 Reset/BOOT | SW1 | RESET | 175.80 | 111.00 | 0° | oben |
| B5 Reset/BOOT | SW2 | BOOT | 175.80 | 117.60 | 0° | oben |
| B5 Reset/BOOT | TP8 | EN | 147.00 | 104.00 | 0° | unten |
| B5 Reset/BOOT | TP9 | BOOT_N | 174.80 | 121.20 | 0° | unten |
| B6 RTC | BT1 | BR1225 | 134.60 | 107.20 | 0° | oben |
| B6 RTC | C16 | 18pF | 137.80 | 116.40 | -90° | oben |
| B6 RTC | C19 | 100nF | 150.05 | 116.00 | -90° | oben |
| B6 RTC | D5 | 1N4148WS | 131.40 | 115.00 | 0° | oben |
| B6 RTC | D6 | 1N4148WS | 135.00 | 115.00 | 0° | oben |
| B6 RTC | R12 | 4.7k | 139.40 | 120.80 | 180° | oben |
| B6 RTC | R13 | 4.7k | 142.60 | 120.80 | 180° | oben |
| B6 RTC | R14 | 100k | 145.80 | 120.80 | 0° | oben |
| B6 RTC | TP12 | I2C_SDA | 139.00 | 123.00 | 0° | unten |
| B6 RTC | TP13 | I2C_SCL | 142.00 | 123.00 | 0° | unten |
| B6 RTC | TP14 | RTC_INT_N | 145.00 | 123.00 | 0° | unten |
| B6 RTC | U6 | PCF8563T | 145.30 | 117.10 | 0° | oben |
| B6 RTC | Y1 | 32.768kHz | 140.30 | 116.40 | -90° | oben |
| B7 AUTOTERM | C20 | 1uF | 132.90 | 126.40 | 0° | oben |
| B7 AUTOTERM | C22 | 100nF | 129.90 | 121.25 | 90° | oben |
| B7 AUTOTERM | C27 | 10uF | 129.90 | 124.60 | -90° | oben |
| B7 AUTOTERM | D7 | SMBJ18CA | 128.60 | 135.10 | 180° | oben |
| B7 AUTOTERM | D22 | 1N4148WS | 135.50 | 128.60 | 90° | oben |
| B7 AUTOTERM | J2 | AUTOTERM | 129.00 | 139.07 | -90° | oben |
| B7 AUTOTERM | Q5 | AO3400A | 126.60 | 125.60 | 180° | oben |
| B7 AUTOTERM | Q6 | AO3400A | 126.60 | 121.90 | 0° | oben |
| B7 AUTOTERM | Q7 | AO3401A | 128.60 | 117.90 | 180° | oben |
| B7 AUTOTERM | Q8 | AO3400A | 135.00 | 118.25 | 180° | oben |
| B7 AUTOTERM | Q9 | 2N7002 | 122.70 | 125.60 | 90° | oben |
| B7 AUTOTERM | R15 | 100R | 133.60 | 131.60 | -90° | oben |
| B7 AUTOTERM | R16 | 100R | 123.75 | 129.40 | -90° | oben |
| B7 AUTOTERM | R17 | 1k | 121.85 | 129.40 | -90° | oben |
| B7 AUTOTERM | R18 | 100k | 130.50 | 129.90 | -90° | oben |
| B7 AUTOTERM | R36 | 4.7k | 124.00 | 119.30 | 180° | oben |
| B7 AUTOTERM | R37 | 100k | 131.95 | 118.25 | 90° | oben |
| B7 AUTOTERM | R38 | 100k | 127.10 | 129.90 | -90° | oben |
| B7 AUTOTERM | R39 | 10k | 128.80 | 129.90 | -90° | oben |
| B7 AUTOTERM | TP16 | AUTOTERM_12V | 131.00 | 132.00 | 0° | unten |
| B7 AUTOTERM | TP17 | CTRL_TX | 125.50 | 136.40 | 0° | unten |
| B7 AUTOTERM | TP18 | CTRL_RX | 120.50 | 136.40 | 0° | unten |
| B7 AUTOTERM | TP19 | AUTOTERM_TX_3V3 | 122.00 | 119.50 | 0° | unten |
| B7 AUTOTERM | TP20 | AUTOTERM_RX_3V3 | 127.00 | 133.00 | 0° | unten |
| B7 AUTOTERM | TP21 | AUTOTERM_OE | 122.00 | 123.00 | 0° | unten |
| B7 AUTOTERM | U10 | 78L05 | 134.00 | 123.00 | 0° | oben |
| B7 AUTOTERM | U11 | SRV05-4 | 122.80 | 133.80 | 90° | oben |
| B8 1-Wire | C23 | 1uF | 149.40 | 125.30 | 180° | oben |
| B8 1-Wire | C24 | 1uF | 158.60 | 128.60 | 90° | oben |
| B8 1-Wire | J3 | 1-Wire | 157.00 | 139.07 | -90° | oben |
| B8 1-Wire | Q10 | AO3401A | 155.60 | 130.40 | 0° | oben |
| B8 1-Wire | Q11 | MMBT5401 | 151.00 | 130.40 | 0° | oben |
| B8 1-Wire | Q12 | 2N7002 | 149.25 | 134.40 | 90° | oben |
| B8 1-Wire | R19 | 100k | 149.40 | 127.35 | 0° | oben |
| B8 1-Wire | R20 | 4.7k | 158.00 | 134.90 | 90° | oben |
| B8 1-Wire | R21 | 0R | 158.70 | 125.30 | 180° | oben |
| B8 1-Wire | R40 | 10R | 152.50 | 125.30 | 0° | oben |
| B8 1-Wire | R41 | 100k | 155.60 | 125.30 | 0° | oben |
| B8 1-Wire | R42 | 10k | 153.60 | 127.35 | 0° | oben |
| B8 1-Wire | TP22 | 1WIRE_DQ_C | 153.50 | 137.00 | 0° | unten |
| B8 1-Wire | TP23 | 3V3_SENSOR_SW | 158.00 | 137.00 | 0° | unten |
| B8 1-Wire | U12 | SRV05-4 | 154.00 | 134.60 | 180° | oben |
| B9 Taster/Ring-LED | C25 | 10nF | 146.20 | 127.80 | 0° | oben |
| B9 Taster/Ring-LED | J4 | Taster/LED | 145.00 | 139.07 | -90° | oben |
| B9 Taster/Ring-LED | Q13 | MMBT5401 | 140.20 | 131.60 | -90° | oben |
| B9 Taster/Ring-LED | Q14 | MMBT5401 | 140.20 | 127.60 | 90° | oben |
| B9 Taster/Ring-LED | Q15 | 2N7002 | 143.60 | 123.60 | 0° | oben |
| B9 Taster/Ring-LED | Q16 | 2N7002 | 138.00 | 135.40 | 180° | oben |
| B9 Taster/Ring-LED | R22 | 1k | 146.20 | 131.20 | 180° | oben |
| B9 Taster/Ring-LED | R23 | 10k | 146.20 | 129.50 | 180° | oben |
| B9 Taster/Ring-LED | R24 | 100R | 146.60 | 124.60 | 90° | oben |
| B9 Taster/Ring-LED | R25 | 100k | 140.60 | 123.20 | -90° | oben |
| B9 Taster/Ring-LED | R43 | 51R | 137.60 | 124.80 | -90° | oben |
| B9 Taster/Ring-LED | R44 | 100k | 143.20 | 127.60 | 90° | oben |
| B9 Taster/Ring-LED | R45 | 4.7k | 143.20 | 130.90 | 90° | oben |
| B9 Taster/Ring-LED | R46 | 10R | 137.60 | 128.00 | -90° | oben |
| B9 Taster/Ring-LED | TP26 | BUTTON_N | 148.00 | 131.00 | 0° | unten |
| B9 Taster/Ring-LED | TP27 | BUTTON_LED_PWM | 146.00 | 126.20 | 0° | unten |
| B9 Taster/Ring-LED | U13 | SRV05-4 | 144.90 | 134.60 | 0° | oben |
| B10 Diagnose | D11 | rot | 112.60 | 101.45 | 0° | oben |
| B10 Diagnose | D12 | rot | 112.60 | 105.75 | 0° | oben |
| B10 Diagnose | D13 | rot | 116.90 | 103.60 | 0° | oben |
| B10 Diagnose | D14 | rot | 123.70 | 103.60 | 0° | oben |
| B10 Diagnose | D15 | 1N4148WS | 102.60 | 108.85 | 0° | oben |
| B10 Diagnose | D16 | 1N4148WS | 106.20 | 108.85 | 0° | oben |
| B10 Diagnose | D17 | 1N4148WS | 116.30 | 111.85 | 0° | oben |
| B10 Diagnose | D18 | 1N4148WS | 124.40 | 111.85 | 0° | oben |
| B10 Diagnose | D19 | rot | 120.30 | 103.60 | 0° | oben |
| B10 Diagnose | Q1 | 2N7002 | 120.40 | 111.85 | 0° | oben |
| B10 Diagnose | R26 | 12k | 111.40 | 108.35 | 90° | oben |
| B10 Diagnose | R27 | 3.3k | 113.20 | 108.35 | 90° | oben |
| B10 Diagnose | R28 | 1k | 117.70 | 108.35 | 90° | oben |
| B10 Diagnose | R29 | 10k | 124.50 | 108.35 | 90° | oben |
| B10 Diagnose | R30 | 1.8k | 121.10 | 108.35 | 90° | oben |
| B10 Diagnose | R31 | 100k | 113.30 | 111.60 | -90° | oben |
| B10 Diagnose | SW3 | DIAG | 104.40 | 113.00 | 0° | oben |
| B10 Diagnose | TP24 | DIAG | 110.50 | 111.60 | 0° | unten |
| B10 Diagnose | TP25 | GND | 106.20 | 111.60 | 0° | unten |
| B10 Diagnose | TP28 | DIAG_RUN | 118.00 | 110.00 | 0° | unten |
| B11 Status-LEDs | D20 | rot | 144.50 | 107.40 | 180° | oben |
| B11 Status-LEDs | D21 | rot | 144.50 | 111.00 | 180° | oben |
| B11 Status-LEDs | R32 | 1k | 148.30 | 108.30 | 180° | oben |
| B11 Status-LEDs | R33 | 1k | 148.30 | 111.70 | 180° | oben |
| B11 Status-LEDs | R34 | 100k | 148.30 | 110.00 | 180° | oben |
| B11 Status-LEDs | R35 | 100k | 148.30 | 113.40 | 180° | oben |
| Mechanik | FID1 | Fiducial | 104.50 | 140.50 | 0° | oben |
| Mechanik | FID2 | Fiducial | 175.50 | 140.50 | 0° | oben |
| Mechanik | FID3 | Fiducial | 124.00 | 116.75 | 0° | oben |
| Mechanik | H1 | M3 | 104.00 | 104.00 | 0° | oben |
| Mechanik | H2 | M3 | 176.00 | 104.00 | 0° | oben |
| Mechanik | H3 | M3 | 104.00 | 146.00 | 0° | oben |
| Mechanik | H4 | M3 | 176.00 | 146.00 | 0° | oben |

</details>

## 4. Datenblatt- und Floorplanprüfung (`tools/check_placement_revc.py`)

```
Footprints: 167 (Unterseite: 28)
  ok  C7.1 -> U3.4: 1.61 mm (Grenze 2.5) – LMR43610 9.5.1: CIN an VIN
  ok  C7.2 -> U3.1: 1.62 mm (Grenze 2.5) – LMR43610 9.5.1: CIN an GND
  ok  C8.1 -> U3.7: 2.70 mm (Grenze 3.0) – LMR43610 9.5.1: CVCC nah
  ok  C9.2 -> U3.6: 1.47 mm (Grenze 3.0) – LMR43610 9.5.1: CBOOT an BOOT
  ok  C9.1 -> U3.5: 1.61 mm (Grenze 3.0) – LMR43610 9.5.1: CBOOT an SW
  ok  L1.1 -> U3.5: 3.72 mm (Grenze 5.0) – LMR43610 9.5.1: SW-Fläche klein
  ok  C10.1 -> L1.2: 5.11 mm (Grenze 6.0) – LMR43610 9.5.1: COUT an L1
  ok  C11.1 -> L1.2: 3.87 mm (Grenze 6.0) – LMR43610 9.5.1: COUT an L1
  ok  C29.1 -> L1.2: 3.98 mm (Grenze 6.0) – LMR43610 9.5.1: COUT an L1
  ok  C31.1 -> L1.2: 3.80 mm (Grenze 6.5) – LMR43610 9.5.1: COUT an L1
  ok  C14.1 -> U4.2: 2.08 mm (Grenze 2.5) – Espressif: 100 nF am 3V3-Pin
  ok  C12.1 -> U4.2: 5.80 mm (Grenze 6.0) – Espressif/P-06: 22 µF am 3V3-Pin
  ok  C15.1 -> U4.3: 2.09 mm (Grenze 3.5) – WROOM-1U: EN-RC
  ok  C19.1 -> U6.8: 2.28 mm (Grenze 3.0) – PCF8563: VDD-Abblockung
  ok  Y1.2 -> U6.1: 2.53 mm (Grenze 4.0) – PCF8563: Quarz an OSCI
  ok  Y1.1 -> U6.2: 2.79 mm (Grenze 4.0) – PCF8563: Quarz an OSCO
  ok  C16.1 -> Y1.2: 2.54 mm (Grenze 4.0) – PCF8563: Trimm-C an OSCI
  ok  C20.1 -> U10.3: 1.90 mm (Grenze 3.0) – 78LXX: CIN dicht am Bauteil
  ok  C22.1 -> U10.1: 2.21 mm (Grenze 3.5) – 78LXX: COUT dicht am Bauteil
  ok  C27.1 -> U10.1: 3.04 mm (Grenze 4.5) – 78LXX: COUT dicht am Bauteil
  ok  R9.1 -> U4.13: 1.82 mm (Grenze 2.5) – Espressif: USB-R am Modul
  ok  R10.1 -> U4.14: 1.85 mm (Grenze 2.5) – Espressif: USB-R am Modul
  ok  R11.1 -> U4.37: 6.23 mm (Grenze 7.0) – Espressif: UART-R am Modul (über dem Modul, SW1 belegt den Rand)
  ok  U1.1 -> J5.A6: 5.15 mm (Grenze 5.5) – SRV05-4: am Stecker
  ok  U1.4 -> J5.A7: 3.29 mm (Grenze 5.5) – SRV05-4: am Stecker
  ok  C2.1 -> J5.A4: 4.08 mm (Grenze 5.0) – VBUS-Kondensator am Stecker
  ok  R47.1 -> J5.A4: 5.20 mm (Grenze 6.0) – Dämpfung am VBUS (V-07)
  ok  D1.2 -> J1.1: 4.21 mm (Grenze 5.0) – Y-06: TVS am Stecker
  ok  D7.1 -> J2.1: 4.34 mm (Grenze 5.0) – Y-06: TVS am Stecker
  ok  U11.4 -> J2.3: 6.41 mm (Grenze 7.0) – SRV05-4: am Stecker
  ok  U11.6 -> J2.4: 6.42 mm (Grenze 7.0) – SRV05-4: am Stecker
  ok  U12.1 -> J3.2: 3.58 mm (Grenze 5.0) – SRV05-4: am Stecker
  ok  U12.3 -> J3.1: 5.73 mm (Grenze 6.5) – SRV05-4: am Stecker
  ok  U13.4 -> J4.1: 3.67 mm (Grenze 5.0) – SRV05-4: am Stecker
  ok  Q13.3 -> J4.3: 6.54 mm (Grenze 7.0) – Kupferfläche Q13-Kollektor bis J4.3 (Phase 2, 7.1)
  ok  SW-Knoten -> Y1 (Quarz): 24.1 mm (min 24.0)
  ok  SW-Knoten -> U6 (RTC): 26.4 mm (min 25.0)
  ok  SW-Knoten -> U1 (USB-ESD): 51.2 mm (min 25.0)
  ok  SW-Knoten -> R9 (USB-R): 33.9 mm (min 25.0)
  ok  SW-Knoten -> U12 (1-Wire-ESD): 38.2 mm (min 25.0)
  ok  SW-Knoten -> U4 (Modul): 37.0 mm (min 25.0)
Keine Platzierungsfehler
```

## 5. DRC (Projektregeln, mit Schaltplan-Parität)

| Kategorie | Anzahl | Einordnung |
|---|---:|---|
| Fehler (Courtyard, Abstand, Kontur, Loch, Parität) | 0 | – |
| silk_overlap / silk_over_copper (Warnung) | 37 / 47 | Referenzbezeichner der Footprints; nach dem Routing auf F.Fab verschoben, Bestückungsdruck neu nach Y-08 (Entscheidung E-02 aus Rev B) |
| Offene Verbindungen | 292 | erwartet, es ist noch nichts geroutet |

Behoben während der Platzierung:
- **C4:** stand aus Rev B noch auf „nicht bestücken“. Es ist jetzt der bestückte 10-nF-Gate-Kondensator. `tools/sync_from_schematic.py` übernimmt seitdem DNP und „nicht in Stückliste“ aus dem Schaltplan.
- **lib_footprint_mismatch R22/C23/R8:** Rev-B-Textgröße auf F.Fab. Die Footprints sind aus der Bibliothek neu geladen; Pads, Netze und Felder sind unverändert.
- **Rev-B-Bestückungsdruck** (51 Elemente an alter Lage): entfernt, wird nach dem Routing neu erzeugt.

## 6. Routing-Probelauf (Freerouting 2.1.0, nur Bewertung)

Der Probelauf läuft wie in Rev B (Platzierung_2_Bericht.md, Abschnitt 10, Lauf 9) auf einer Kopie in
`build/trial_revc` (`tools/trial_route_revc.py`); die Projektplatine bleibt ohne Leiterbahnen.

**Aufbau:**
- L2 durchgehend GND.
- L3 geteilt: VIN_SYS links (Buck-Eingang, C1, FB1), als Band unter den Steckern bis D4 und als Insel für die LED-Stromquelle; 3V3_CORE auf der übrigen Fläche.
- Ebenen-Vias mit `tools/trial_plane_fanout.py --l3-split-revc`.
- Freerouting 2.1.0, zwei Läufe zu je 4 min, Optimierer aus, Viakosten 8.
- Danach KiCad-DRC mit den echten Projektregeln und Netzklassen.

| Lauf | Änderung | Verletzungen | offen (KiCad) |
|---|---|---:|---:|
| 1 | Fan-out-Werkzeug aus Rev B | 11 | 14 |
| **2** | **Fan-out berücksichtigt Pads der Unterseite (Testpunkte, E-1); DRC mit Projekt-Netzklassen** | **0** | **2** |

Lauf 1 scheiterte am Werkzeug, nicht an der Platzierung:
- Das Rev-B-Fan-out kannte nur Pads auf der Oberseite und setzte Vias auf die neuen Unterseiten-Testpunkte.
- Die Probelauf-Netzklassen (0,2 mm) überdeckten die U3-Ausnahmeregel.

**Lauf 2:**
- 111 Ebenen-Vias. Jedes SMD-Pad von GND/3V3_CORE/VIN_SYS hat Platz für ein eigenes Via ohne Via-in-Pad; zwei Pads sind über das Nachbarpad angebunden (U3.9 → C7.2, J5.B12 → C2.2).
- Insgesamt 191 Vias, 659 Segmente auf L1, 172 auf L4.

Offen bleiben zwei kurze Versorgungsstücke:
- VIN_SYS: ein 0,1-mm-Spalt zwischen zwei Segmenten,
- USB_VBUS: Anschluss an J5 A4, wie in Rev B von Hand.

**Alle Signalnetze sind geroutet.**

![Routing-Probelauf (nur Bewertung)](doc/RevC_Platzierung_3_Routing_Probelauf.png)

**Folgerungen für das Routing (Phase 3, Schritt 6):**
1. L3 geteilt wie im Probelauf: VIN_SYS links, unten und als Insel unter der LED-Stromquelle, 3V3 auf der übrigen Fläche.
2. Von Hand:
   - SW-Knoten und CIN-/COUT-Flächen nach TI 9.5.2,
   - VBUS an J5 einschließlich der Dämpfung,
   - USB-Paar (90 Ω) auf L1 über L2,
   - Kupferfläche an Q13.
3. Diagnose-Zuleitungen (mA) als dünne Bahnen auf L4.

## 7. Abweichungen, Risiken, offene Punkte

| # | Punkt | Bewertung |
|---|---|---|
| A-1 | Quarz Y1 24,1 mm vom SW-Knoten (Planwert 25 mm) | Y-04 fordert „fern“ ohne Zahl. Näher an 25 mm käme Y1 nur, wenn die USB-Serien-R vom Modulpin weg müssten. L2 ist durchgehend GND, der SW-Knoten ist klein. |
| A-2 | U6/Y1 ragen in Z10/Z4 (Abschnitt 2) | ohne Folge; Z10 bei etwa 57 % |
| A-3 | USB-Korridor 2,1 mm breit statt 3,2 mm (Reihe R40/R41/C23/R21 bei y 124,5) | genug für das 90-Ω-Paar (0,63 mm) mit Abstand; Kreuzungen langsamer Signale auf L3 (in Rev B freigegeben) |
| A-4 | R11 6,2 mm vom Modulpad 37 | UART-Testanschluss, unkritisch |
| A-5 | Wärme Q13: Kupferfläche erst beim Routing | Ziel ≥ 1 cm² (L1 + L4) |
| A-6 | Lange Diagnose-Zuleitungen (VBUS_PROT, 12V_PROT, AUTOTERM_12V, DIAG_RUN) | prinzipbedingt (Energiefluss-Bild an einer Stelle), mA-Ströme, auf L4 wie in Rev B |
