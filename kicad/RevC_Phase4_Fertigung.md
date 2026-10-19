# Rev C – Phase 4: Fertigungsdaten JLCPCB

Stand 19.10.2026, Branch `claude/revC-costdown`. Grundlage: [Routing](RevC_Phase3_Routing.md), freigegeben 19.10.2026.

**Änderung 19.10.2026 (Entscheidung Auftraggeber, Variante A):** Bestückung als JLCPCB „Economic PCBA“ (Angebot
73,77 $ statt 176,27 $ Standard). Economic bestückt das ESP32-Modul U4 nicht, deshalb lötest du U4 selbst
(Abschnitt 5). Für die Handlötung hat U4 einen projektlokalen Footprint (`LandyHeater:ESP32-S3-WROOM-1U_Handloetung`,
erzeugt mit `tools/make_fp_esp32_hand.py`):
- im GND-Mittelpad 5 Lötbohrungen 0,8 mm (unten freigestellt) statt 12 Wärmevias 0,2 mm,
- keine Lotpaste auf dem Mittelpad.

Damit ist 0,3 mm die kleinste Bohrung (JLCPCB-Standard, kein Aufpreis). Nach der Änderung ist der Prüfstand
unverändert: alle Prüfungen erneut gelaufen.

Prüfstand des Boards:
- ERC 0, DRC 0 mit Schaltplan-Parität 0,
- `check_connectivity`, `check_routing`, `check_plane_vias`, `check_usb`: alle OK.

## 1. Dateien

Erzeugt mit `python3 tools/fab_jlcpcb.py` (KiCad-Python) nach `output/jlcpcb/`. Die Dateien sind nicht eingecheckt; nach der Freigabe kommen sie als Paket nach `manufacturing/`.

| Datei | Inhalt |
|---|---|
| `LandyHeater_RevC_Gerber.zip` | 11 Gerber-Lagen (F/In1/In2/B.Cu, Lötstopp, Paste, Druck, Kontur; Protel-Endungen, ohne X2, Lötstopp vom Druck abgezogen) + Excellon (mm, PTH/NPTH getrennt, Langlöcher als Fräsweg) + Bohrpläne |
| `LandyHeater_RevC_BOM_JLCPCB.csv` | 46 Positionen, 125 Bauteile (Comment, Designator, Footprint, LCSC Part #) |
| `LandyHeater_RevC_CPL_JLCPCB.csv` | 125 Bauteile, nur Oberseite (Designator, Mid X, Mid Y, Layer, Rotation) |

**Nicht von JLCPCB bestückt:**
- J1–J4 (Molex Nano-Fit) und U4 (ESP32-Modul), beide lötest du selbst,
- C4, C17, C18 (DNP),
- Testpunkte, Befestigungslöcher, Passermarken.

**Prüfung der Daten:**

| Prüfung | Ergebnis |
|---|---|
| Bohrungen PTH | 324 × 0,3 mm (Vias), 1 × 0,4 mm (VBUS_PROT, Via der Netzklasse Power), 5 × 0,8 mm (Lötbohrungen U4), 14 × 1,2 mm (J1–J4), 4 Langlöcher 0,6 mm (J5-Schirm) |
| Bohrungen NPTH | 8 × 1,7 mm (Molex-Stifte), 2 × 0,65 mm (J5-Führung), 4 × 3,2 mm (Befestigung) |
| BOM live (LCSC/JLCPCB, 5 Platinen) | alle Positionen mit LCSC-Nummer, Hersteller-Nr. passend, Lager ausreichend; Ausnahme J3/J4 (Lager 0), die nicht über JLCPCB bestellt werden. Tabelle: [doc/RevC_BOM_Pruefung.md](doc/RevC_BOM_Pruefung.md) |
| Platinendatei | durch den Export unverändert |

## 2. Drehlage (CPL) – JLCPCB-Bestückungsvorschau 19.10.2026

Geprüft am Screenshot der Vorschau: Pin-1-Punkt bzw. Polungsmarke von JLCPCB gegen Pin 1 bzw. Kathode unserer Pads.

| Footprint | Korrektur | Bauteile | Ergebnis Vorschau |
|---|---|---|---|
| SOT-23 | 180° | Q1–Q16 | richtig |
| SOT-23-6 SRV05-4 | **180°** (vorher −90°) | U1, U11, U12, U13 | war 90° verdreht, korrigiert |
| SOIC-8 PCF8563T | **−90°** (vorher 0°) | U6 | war 90° verdreht, korrigiert |
| SOT-89-3 78L05 | **180°** (vorher 0°) | U10 | war 180° verdreht, korrigiert |
| VQFN-HR LMR43610 | 0° | U3 | richtig |
| CP_Elec | 0° | C1 | richtig (Plus rechts) |
| Dioden, LEDs | 0° | D2, D4, D5, D6, D11–D22 | richtig (Kathode wie Bestückungsdruck) |
| bidirektional / ungepolt | 0° | D1, D7, Taster, Y1, L1, FB1, BT1, J5 | keine Polung bzw. richtig |

Nach dem Hochladen der korrigierten CPL in der Vorschau erneut kontrollieren: U1, U6, U10, U11, U12, U13.

Vergleichsvorlage mit Pin-1- und Polungsmarken: [doc/Bestueckungszeichnung_RevC.pdf](doc/Bestueckungszeichnung_RevC.pdf) ([PNG](doc/Bestueckungszeichnung_RevC.png)).

Polungs- bzw. lagerichtig prüfen:
- **Dioden:** D2, D4 (Kathodenring), D5, D6, D15–D18, D22 (1N4148WS). D1 und D7 sind bidirektional.
- **LEDs:** D11–D14, D19–D21.
- **ICs:** U1, U3, U6, U10, U11–U13.
- **Transistoren:** Q1–Q16.
- **Sonstige:** C1, J5 (Steckseite zur Platinenkante), BT1.

## 3. Bestelleinstellungen (Empfehlung)

| Einstellung | Wert |
|---|---|
| Lagen / Größe / Dicke | 4 / 80 × 50 mm / 1,6 mm |
| Lagenaufbau | **JLC04161H-7628**. Danach ist das USB-Paar berechnet (0,27/0,15 mm = 90 Ω, `sim/usb_impedanz.py`) |
| Kupfer außen / innen | 1 oz / 0,5 oz |
| Impedanzkontrolle | nicht nötig (USB Full Speed); Lagenaufbau trotzdem wie oben |
| Via-Abdeckung | Tented |
| Min via hole size | Standard 0,3 mm (kleinste Bohrung 0,3 mm) |
| Oberfläche | ENIG (wie Rev B, eben für VQFN/0,5-mm-Raster) |
| Bestückung | **Economic PCBA**, nur Oberseite, 5 Stück; „Confirm parts placement" aktivieren |
| 4-Wire Kelvin Test | No |
| Randstreifen | falls verlangt „Added by JLCPCB" (J5 bündig, Taster und BT1 nahe der Kante) |

## 4. Offene Punkte

| Nr. | Punkt |
|---|---|
| P4-01 | Molex J1–J4 (105313-1302/-1303/-1304/-1305) selbst beschaffen und einlöten; Kabelseite siehe Abschnitt 6 |
| P4-04 | ESP32-S3-WROOM-1U-N16R8 (LCSC C3013946) × 5 selbst beschaffen und einlöten (Abschnitt 5) |
| P4-02 | Drehlagen der neuen Teile in der JLCPCB-Vorschau bestätigen (Abschnitt 2); Ergebnis in `tools/fab_jlcpcb.py` (ROT/ROT_REF) nachtragen |
| P4-03 | U3 LMR43610: 1035 Stück bei JLCPCB – bei Bestellung prüfen |

## 5. U4 von Hand löten

1. **Ausrichten:** Modul auflegen, Pin 1 zur Markierung. Die Randpads sind von JLCPCB vorverzinnt, weil die Paste dort gedruckt bleibt.
2. **Randpads:** zwei gegenüberliegende Ecken heften, Lage prüfen, dann alle Randpads mit Flussmittel löten.
3. **Mittelpad (GND, Wärme):** Platine umdrehen, Flussmittel in die 5 Bohrungen geben und mit dem Lötkolben (≥ 350 °C, breite Spitze) Lot in jede Bohrung fließen lassen, bis sie gefüllt ist. Die Bohrungen sind mit GND-Flächen verbunden und brauchen daher etwas Wärme.
4. **Prüfen:** Sicht auf Brücken an den Randpads; Widerstand 3V3_CORE gegen GND messen, er darf nicht nahe 0 Ω liegen.

## 6. Steckverbinder: Platinenseite und Kabelseite (Molex Nano-Fit, 2,50 mm, einreihig)

Selbst zu beschaffen (nicht über JLCPCB). Stand 19.10.2026 per Websuche: Molex-Zeichnung 105313, DigiKey-Übersicht 105300.
Vor der Bestellung auf molex.com unter der Buchse prüfen: „Mates With / Use With“ und die Beschichtung.

| Platine | Pole | Funktion | Buchse (Platine, gewinkelt, THT) | Steckergehäuse (Kabel) |
|---|---|---|---|---|
| J1 | 2 | 12 V IN | 105313-1302 | 105307-1202 |
| J3 | 3 | 1-Wire | 105313-1303 | 105307-1203 |
| J2 | 4 | AUTOTERM | 105313-1304 | 105307-1204 |
| J4 | 5 | Taster/LED | 105313-1305 | 105307-1205 |

- **Buchsen 105313-13xx:** Kontakte mit 0,76 µm Gold (Plating-Code „3“ der Molex-Zeichnung). Das Steckergehäuse 105307-12xx ist aus der Serie abgeleitet; bestätigt ist bisher nur 105307-1204.
- **Crimpkontakte, Serie 105300:** Gehäuse und Kontakte werden getrennt bestellt. Die Beschichtung muss zur Buchse passen (Gold gegen Gold, kein Zinn gegen Gold wegen Fretting-Korrosion).

| Kontakt | Leiter | Beschichtung | Einsatz |
|---|---|---|---|
| **105300-2300** | 20–22 AWG | 0,76 µm Gold | **Standard für alle Stecker**, mit 22-AWG-Litze (≈ 0,34 mm²; 12 V bis ≈ 1 A und Signale) |
| 105300-1300 | 24–26 AWG | 0,76 µm Gold | nur für dünnere vorhandene Leitungen (z. B. Autoterm-Kabelbaum) |
| 105300-x100 / -x200 | – | Zinn / 0,38 µm Gold | nicht verwenden (Zinn passt nicht zur Goldbuchse) |

- **Mengen je Platine:** 4 Gehäuse (2-, 3-, 4-, 5-polig) und 14 Kontakte. Für 5 Platinen 70 Kontakte, Bestellung 100 Stück (Reserve für Fehlcrimps).
- **Isolationsdurchmesser:** Der maximal zulässige Wert der Litze steht im Datenblatt des Kontakts; vor dem Litzenkauf prüfen.
- **Alternative ohne Crimpzange:** fertig gecrimpte Litzen („Nano-Fit pre-crimped leads“). Dann werden nur die Gehäuse benötigt.

## 7. Freigabe

Nach deiner Freigabe: Paket nach `manufacturing/LandyHeater_RevC_<Datum>/` und Git-Tag `revC-fab-released`. Bestellung und Bezahlung machst du selbst.
