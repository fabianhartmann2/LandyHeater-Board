# Rev C – Phase 3, Schritt 1 und 2: Schaltungsanalyse und funktionaler Floorplan

Stand 18.10.2026, Branch `claude/revC-costdown`.

Grundlagen:
- [PCB Layout Engineering Instructions](../docs/PCB_Layout_Engineering_Instructions.md)
- [Phase 2 Schaltplan](RevC_Phase2_Schaltplan.md), freigegeben 18.10.2026
- Rev-B-Floorplan [Platzierung_1_Analyse_Floorplan.md](Platzierung_1_Analyse_Floorplan.md), freigegeben 14.10.2026

Vergleichsbasis: Tag `revC-phase2-schaltplan`.

Dieses Dokument ist der Meilenstein vor der Bauteilplatzierung. Erst nach seiner Freigabe folgen:
- hierarchische Platzierung,
- elektrische Optimierung,
- Validierung mit Platzierungsbericht.

Geroutet wird erst nach freigegebener Platzierung.

## 0. Vorbereitung der Platine (erledigt, reproduzierbar)

1. `tools/revc_prepare_board.py` hat folgendes entfernt:
   - das gesamte Rev-B-Routing,
   - die lokalen Routing-Flächen „R: …“,
   - die 11 entfallenen Footprints: U2, U5, U7, U8, U9, F1, D3, D8, D9, D10, C21.

   Unverändert bleiben:
   - Kontur 80 × 50 mm,
   - Lagenaufbau, Regeln und Netzklassen,
   - die Lagenflächen GND L1/L2/L4 und L3,
   - die Sperrflächen der Passermarken.
2. `tools/sync_from_schematic.py` hat folgende Footprints neu geladen oder ersetzt:
   - neu: 36 Bauteile,
   - ersetzt: U1, U6, U10, L1, SW1–SW3 und weitere.

   Werte, Felder und Netze kommen aus dem Rev-C-Schaltplan. Die neuen Bauteile liegen zunächst auf der Parkposition unterhalb der Platine.

Ergebnis: 167 Footprints = 160 Schaltplanbauteile + 4 Befestigungslöcher + 3 Passermarken.

## 1. Schaltungsanalyse

### 1.1 Funktionsblöcke

Die Zuordnung folgt der Schaltungsfunktion laut Schaltplan.

| Block | Bauteile | Fläche¹ |
|---|---|---|
| **B1 12-V-Eingang** | J1, D1 (TVS), D2 SS210, C26 2,2 µF, FB1, C1 47 µF, TP1, TP2, TP7 | 165 |
| **B2 USB-Eingang** | J5, R1/R2 (CC), U1 SRV05-4, C17/C18 (DNP), C2, R47 + C32 (Dämpfung), Q2/Q3 (Rückstromsperre), Q4, R3–R6, C3, C4, C5, D4, TP5, TP6, TP15 | 167 |
| **B3 3,3-V-Buck** | U3 LMR43610, C6 + C28 (CIN), C7, C8 (VCC), C9 (BOOT), L1 8,2 µH 5 × 5, C10/C11/C29–C31 (COUT), TP3, TP4 | 150 |
| **B4 MCU** | U4, C12/C13 22 µF, C14, R9/R10 (USB), R11 (UART), TP10, TP11 | 55 |
| **B5 Reset/BOOT** | R7/C15 (EN-RC), SW1, SW2, R8, TP8, TP9 | 28 |
| **B6 RTC** | U6 PCF8563T (SOIC-8), Y1 32,768 kHz, C16 18 pF (Trimm), C19, D5/D6 (Dioden-ODER), BT1, R12–R14, TP12–TP14 | 108 |
| **B7 AUTOTERM** | J2, D7, R15, D22, C20, U10 78L05 (SOT-89), C27, C22, U11 SRV05-4, Q5–Q9, R16–R18, R36–R39, TP16–TP21 | 245 |
| **B8 1-Wire** | J3, Q10 (P-FET), Q11 (Begrenzer), Q12, R40–R42, C23, C24, R19–R21, U12 SRV05-4, TP22, TP23 | 107 |
| **B9 Taster/Ring-LED** | J4, U13 SRV05-4, R22, R23, C25, Q13/Q14 (Stromquelle), Q15/Q16 (PWM), R43–R46, R24, R25, TP26, TP27 | 126 |
| **B10 Diagnose** | D11–D14, D19, D15–D18, Q1, R26–R31, SW3, TP24, TP25, TP28 | 89 |
| **B11 Status-LEDs** | D20, D21, R32–R35 | 19 |
| **Mechanik** | H1–H4, FID1–FID3 | – |

¹ Frei platzierbare Courtyard-Fläche in mm² (Summe der Courtyard-Rechtecke, ohne mechanische Anker).

Gesamt belegen die Bauteile 2887 mm², Rev B 2541 mm² (+14 %). Die Platine hat 4000 mm².

### 1.2 Strompfade

| Pfad | Strom | Folgerung |
|---|---|---|
| J1 → D2 → FB1 → VIN_SYS | ≤ 0,2 A Betrieb, extern 1 A abgesichert | kurz, in Flussrichtung |
| J5 VBUS → Q2/Q3 → C5 → D4 → VIN_SYS | ≤ 0,5 A (P-04) | Q2/Q3 und D4 in einer Linie, breite Bahn |
| Buck-Eingangsschleife C7/C6/C28 – VIN – GND | Pulsstrom bis ≈ 1,2 A, ns-Flanken, 1 MHz | **kritische Hot-Loop**, kleinste Fläche (TI SNVSBY5B 9.5.1) |
| SW-Knoten U3 → L1 | 1,2 A Spitze | Fläche minimal, Störquelle |
| 3V3_CORE → U4 | ≤ 0,5 A, WLAN-Spitze 0,45 A | 22 µF am Modulpin (P-06) |
| VIN_SYS → Q13 → J4 (Ring-LED) | 10 mA; Kurzschluss 154 mW in Q13 | **Wärme: ≥ 1 cm² Kupfer an Q13** (Phase 2, 7.1) |
| 3V3_CORE → Q10 → J3 | ≤ 60 mA begrenzt; Kurzschluss 161 mW in Q10 | Kupfer am Drain (AO3401A RθJA ≈ 125 K/W → +20 K) |
| AUTOTERM_12V → D22 → U10 → 5V_F | 7–8 mA, ≈ 40 mW in U10 | Kühlfahne SOT-89 auf GND-Kupfer |

### 1.3 Kritische Signale und Störquellen

| Netz/Bereich | Art | Anforderung |
|---|---|---|
| `SW_BUCK`, L1 | Störquelle, 1 MHz | klein halten, Abstand zu Quarz/RTC, U.FL, USB, 1-Wire |
| Quarz Y1, OSCI/OSCO | 32,768 kHz, sehr hochohmig, empfindlich | Y1 und C16 direkt an U6, kurze Leitungen, keine Signale darunter, GND-Umrandung |
| USB D+/D− | 12 Mbit/s, 90 Ω differentiell | kurz, stubfrei über durchgehender GND (Y-03); U1 am Stecker, R9/R10 am Modul |
| U.FL am Modul | 2,4 GHz | Freiraum (Espressif) |
| `EN`, `BOOT_N` | Reset/Strapping | RC (R7/C15) am Modulpad 3, fern vom SW-Knoten |
| `I2C_*`, `RTC_INT_N` | langsam, Pull-ups | fern vom SW-Knoten (Y-04) |
| `CTRL_TX/RX`, `1WIRE_DQ_C`, `BUTTON_N_C`, `LED_*` | Außenleitungen bis 3 m | SRV05-4 direkt am Stecker; ungeschützte Leitung kurz |
| Gates Q2/Q3 (USB) | hochohmig (1 MΩ) | kurz, fern von Schaltsignalen |

### 1.4 Datenblatt-Anforderungen an die Platzierung

| Bauteil | Anforderung | Quelle |
|---|---|---|
| U3 LMR43610 | CIN (C7 100 nF + 4,7 µF) direkt an VIN/GND; CVCC (C8) und CBOOT (C9) nah; SW-Fläche minimal; VOUT-Rückführung nicht neben SW; Massefläche in einer Innenlage | TI SNVSBY5B, 9.5.1 Layout Guidelines, 9.5.2 Layout Example (Fig. 9-22/9-23) |
| L1 FNR5040S | Land Pattern a 2,3 / b 1,4 / c 4,2 mm (= KiCad-Footprint) | Cjiang FNR-Serie, Shape and Dimensions |
| U6 PCF8563T + Y1 | Quarz an OSCI/OSCO, C16 an OSCI; C19 100 nF an VDD (Pin 8) | NXP PCF8563, Application information |
| U1, U11–U13 SRV05-4 | so nah wie möglich am Stecker, GND-Anschluss kurz | ProTek SRV05-4, Application Note |
| U10 78L05 | CIN (C20) und COUT (C27/C22) dicht am Bauteil | UTC 78LXX, typische Applikation |
| U4 WROOM-1U | 22 µF + 100 nF am 3V3-Pin; EN-RC; UART-R am Modul; U.FL frei; GND-Vias um das Modul | Espressif WROOM-1U v1.8, Kap. 9/11 |
| Q13 (MMBT5401) | ≥ 1 cm² Kupfer am Kollektor (RθJA 417 → ≈ 250 K/W) | Phase 2, 7.1 |
| D1, D7 | direkt am Stecker mit kurzem GND-Pfad | Y-06, G-07 |

### 1.5 Mechanische Randbedingungen

Unverändert aus Rev B (K-01 … K-09, freigegeben):
- Kontur 80 × 50 mm, H1–H4 fest,
- Nano-Fit J1, J2, J4, J3 an der Unterkante, J5 rechts,
- U.FL, Knopfzelle, Taster und LEDs von oben zugänglich,
- einseitige Bestückung,
- LED-Bild nach G-01,
- Passermarken,
- Lagenzuordnung.

Einzige Änderung an den Ankern: **SW3 0,4 mm nach rechts** (x 104,4). Der Rev-C-Taster TS-1187A ist breiter; ohne die Verschiebung läge der Pad-Rand genau auf dem Mindestabstand 0,5 mm zur Kante.

## 2. Funktionaler Floorplan

![Rev-C-Floorplan mit mechanischen Ankern und Zonen](doc/RevC_Platzierung_1_Floorplan.png)

Erzeugt mit `tools/floorplan_revc.py` auf einer Kopie der Platine, gerendert mit `kicad-cli`.

### 2.1 Grundgedanke

Wie in Rev B:
- **Energiefluss links:** 12 V und Buck liegen links, weit weg von Modul, Quarz, USB und 1-Wire.
- **Modul rechts oben:** U.FL an der Oberkante.
- **Schnittstellen über ihren Steckern:** Schutz direkt am Steckerpin.

Änderungen gegenüber Rev B:
- **Z9 AUTOTERM** ist breiter (16 statt 10 mm), weil der diskrete Pegelwandler 5 Transistoren und 7 Widerstände statt einem IC braucht.
- **Z10 Taster/LED** und **Z11 1-Wire** sind nach rechts verschoben.
- **Z6** nimmt den RTC-Baustein mit Quarz auf. Dort lag in Rev B der Reset-Baustein U5, der entfallen ist. Der Quarz liegt damit in der ruhigsten Ecke, etwa 30 mm vom SW-Knoten.
- **Z8 USB:** Statt der eFuse sitzt hier die diskrete Rückstromsperre Q2/Q3/Q4. Die Dämpfung R47/C32 kommt direkt an den VBUS-Pin von J5.

### 2.2 Zonen und Auslastung

Koordinaten in mm (Platinenursprung (100, 100), y nach unten). Auslastung = Courtyard-Fläche der Bauteile geteilt durch die freie Zonenfläche.

| Zone | Bereich | Inhalt | Auslastung, TP oben | Auslastung, TP unten |
|---|---|---|---|---|
| Z1 12V-Eingang | 100,5–121 × 127–137,4 | B1 | 78 % | 68 % |
| Z2 Buck 3V3 | 108,5–121 × 113,5–127 und 100,5–108,5 × 116,5–127 | B3 | 60 % | 54 % |
| Z3 Diagnose | 108,5–126 × 100,3–113,5 | B10 | 43 % | 33 % |
| Z4 Knopfzelle | 126–142,8 × 100,3–117 | BT1, D5, D6, C19 | 27 % | 27 % |
| Z5 MCU | Modul 152–172 × 102–122,3 | U4, R9–R11 | – | – |
| Z6 RTC/Reset/Status | 142,8–152 × 100,3–121,5 | U6, Y1, C16, R12–R14, Status-LEDs, C12–C14, R7/C15 | 82 % | 68 % |
| Z7 BOOT | 172–180 × 107,5–121,5 | SW1, SW2, R8 | 45 % | 18 % |
| USB-Korridor | 150–171 × 122,3–125,5 | nur D± | – | – |
| Z8 USB | 159,5–171 × 125,5–148 und 171–180 × 133,4–142,5 | B2 | 50 % | 44 % |
| Z9 AUTOTERM | 121–137 × 117–137,4 | B7 | 76 % | 63 % |
| Z10 Taster/LED | 137–148 × 117–137,4 | B9, Kupferfläche Q13 | 56 % | 50 % |
| Z11 1-Wire | 148–159,5 × 125,5–137,4 | B8 | 78 % | 69 % |

Die Courtyard-Rechtecke überschätzen den Bedarf, Routing braucht aber Zwischenraum. Erfahrungswert für 4 Lagen mit GND-Innenlage: bis etwa 70 % gut routbar, darüber eng.

### 2.3 Trennabstände

| Störquelle | Schutzgut | Abstand (Plan) |
|---|---|---|
| SW-Knoten/L1 (Z2) | Quarz Y1 (Z6) | ≥ 25 mm |
| SW-Knoten/L1 (Z2) | USB-Korridor | ≥ 29 mm |
| SW-Knoten/L1 (Z2) | U.FL | ≥ 40 mm |
| SW-Knoten/L1 (Z2) | 1-Wire (Z11) | ≥ 27 mm |
| SW-Knoten/L1 (Z2) | AUTOTERM (Z9) | ≥ 3 mm mit GND dazwischen; 5-V-UART unempfindlich, Q-Stufen an die rechte Seite von Z9 |

### 2.4 Platzierungsreihenfolge (Schritt 3)

1. **Mechanische Anker (fest):** wie oben.
2. **Große Bauteile:**
   - U3 + L1 nach TI-Referenzlayout,
   - U6 + Y1,
   - U10,
   - die SRV05-4 an ihren Steckern,
   - Q2/Q3, Q13, Q10.
3. **Kritische Passive:**
   - Abblockung (C7, C6/C28, C8, C9, COUT, C12–C14, C19, C20/C22/C27, C23/C24),
   - C16 am Quarz,
   - R47/C32 an J5,
   - D1, D7 an ihren Steckern,
   - R9/R10, R7/C15, R11.
4. **Übrige Bauteile:** im jeweiligen Block auf gemeinsamen Achsen, gleiche Bauteile gleich ausgerichtet.
5. **Testpunkte:** blockweise, siehe Entscheidung E-1.

Werkzeug: `tools/place_revc.py`, ein reproduzierbares KiCad-Python-Skript mit expliziten, begründeten Koordinaten je Block. Danach folgen:
- DRC,
- Courtyard-Prüfung,
- Trennabstände,
- Datenblattpunkte,
- Platzierungsbericht mit Rendering.

## 3. Zur Freigabe

| # | Entscheidung | Empfehlung |
|---|---|---|
| E-1 | **Testpunkte (28 Stück) auf die Unterseite.** Testpunkte sind unbestückte Kupferpads. Auf der Unterseite entsteht daher keine Zweiseiten-Bestückung und keine Mehrkosten. Die dichtesten Zonen fallen damit von 82 % auf 69 % Auslastung. Gemessen wird von unten am ausgebauten Board, die Beschriftung kommt auf den unteren Bestückungsdruck. K-08 („beschriftet und zugänglich“) bleibt erfüllt, aber nicht mehr von oben. | **ja** – Alternative „oben“ ist möglich, aber Z1, Z6 und Z11 werden mit etwa 80 % eng |
| E-2 | SW3 0,4 mm nach rechts (Abschnitt 1.5) | ja |
| E-3 | Zonen wie in 2.2 (Änderungen gegenüber Rev B in 2.1) | ja |
| E-4 | Regeldatei: Die Regel „Pad-Pad im Feinraster-IC“ (0,12 mm) nennt die entfallenen U2/U7 und U6, das jetzt SOIC-8 ist. Ich beschränke sie auf U3. Das ist eine Verschärfung, keine Lockerung. | ja |
