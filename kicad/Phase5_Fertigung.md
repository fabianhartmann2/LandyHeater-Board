# Phase 5 – Fertigungsdaten JLCPCB (Rev B)

Stand 16.10.2026. Grundlage: Routing freigegeben (Tag `routing-approved`), danach Bestellfelder, die
datenblattbedingte Kondensatorwahl (C6) und die Änderung AUTOTERM 12 V ([Aenderung_AUTOTERM_12V.md](Aenderung_AUTOTERM_12V.md)). ERC 0 / DRC inkl. Schaltplanabgleich 0 / unabhängige Kupferprüfung OK.

## 1. Bauteilwahl

Live geprüft mit `tools/check_bom.py` (LCSC- und JLCPCB-Daten, Bedarf 5 Platinen) – Tabelle:
[doc/Phase5_BOM_Pruefung.md](doc/Phase5_BOM_Pruefung.md). Alle Positionen haben eine LCSC-Nummer, Hersteller-Teilenummer
passend, Lager ausreichend – außer J1–J4 (siehe unten).

| Entscheidung | Inhalt | Begründung / Freigabe |
|---|---|---|
| J1–J4 Molex Nano-Fit | **nicht** von JLCPCB bestückt; Auftraggeber bestellt 105313-1302/-1303/-1304/-1305 selbst und lötet sie (14 THT-Lötstellen je Platine) | bei JLCPCB/LCSC nicht lieferbar (0 bzw. 9 Stück); Entscheidung Auftraggeber 15.10.2026 |
| F1 | BORN SMD0805-005/60N, C22366098 (50 mA hold, 150 mA trip, 60 V) | Freigabe 15.10.2026 |
| Widerstände | JLCPCB-Basic (UNI-ROYAL 0603 1 %); seit 17.10.2026 auch R5 30 kΩ, R6 3,3 kΩ, R11 510 Ω als Basic (vorher 28,7 kΩ / 3,32 kΩ / 499 Ω Extended) | Kosten |
| Kondensatoren allgemein | Basic: 100 nF/10 nF X7R 50 V, 1 µF und 4,7 µF X5R (Samsung) | Auftraggeber: günstige Teile; X5R nur wo kein Datenblatt X7R fordert |
| Regler-Kondensatoren | **C6 10 µF 50 V X7R 1206** (TDK CGA5L1X7R1H106KT0Y0N, statt 4,7 µF), **C10–C13 22 µF 16 V X7R 1206** (Samwha), **C8 1 µF 16 V X7R** (Yageo) | LMR43620-Q1 Datenblatt 8.1 („X7R or better throughout"), 8.2.2.5 (Eingang ≥ 4,7 µF *effektiv* – mit 4,7 µF nominal bei 12–14 V DC-Bias nicht erfüllt), 8.2.2.7 (VCC 1 µF); Freigabe 15.10.2026 |
| C1 47 µF 35 V Elko | KNSCHA RVE47UF35V67RV0167 (6,3 × 5,4 mm, 105 °C/2000 h) | kein Basic-Teil; Footprint CP_Elec_6.3x7.7 bleibt (Pads nur 0,1 mm verschieden), Bauhöhe 5,4 statt 7,7 mm |
| FB1 600 Ω | Sunlord GZ2012D601TF (Basic, **500 mA**) | Spezifikation sah ≥ 1 A vor; realer Eingangsstrom ≤ ≈ 0,25 A → Faktor 2 Reserve; Auftraggeber: günstige Teile |
| U3 **LMR43610MB3RPER** (C5899189), L1 **6,8 µH** FAUL0420-6R8MT (C3040386), C26 **1 µF/50 V X7R** (C5199872) | ersetzt LMR43620MSC3RPERQ1 ($6,83, nur 11 Stück) – $2,11, 1035 Stück; 1 A, 1 MHz, ohne Spread Spectrum | Freigabe 17.10.2026, SPICE V-04 (sim/v04_buck.py). Frühere Entscheidung 15.10.2026 |
| AUTOTERM 12 V | U10 TPS7B6950QDBVRQ1 (C132202), C27 10 µF 0805 (C15850), D22 1N4148WS (C2128), D7 SMBJ18CA (C78413, wie D1), R29 10 kΩ | J2 Pin 1 führt 12 V (Messung 16.10.2026), SPICE V-03 |
| U9 **BCR421UW6-7** (C194382), U7 **TXU0202DCUR** (C5186957) | ohne AEC-Q, gleiche Pinbelegung und Temperaturbereich | Freigabe 17.10.2026 (U9-Ausweichteil schon am 15.10.2026 freigegeben) |

Bestückt werden 100 Bauteile in 50 Positionen (nur Oberseite, nur SMD). Nicht bestückt: J1–J4 (Hand), C4, C17, C18 (DNP),
Testpunkte, Befestigungslöcher, Passermarken.

## 2. Fertigungsdateien

Erzeugt mit `tools/fab_jlcpcb.py` nach `output/jlcpcb/` (nicht eingecheckt; nach Freigabe als Paket nach
`manufacturing/`):

| Datei | Inhalt |
|---|---|
| `LandyHeater_RevB_Gerber.zip` | 11 Gerber-Lagen (F/In1/In2/B.Cu, Lötstopp, Paste, Bestückungsdruck, Kontur; Protel-Endungen, ohne X2/Netzattribute, Lötstopp vom Druck abgezogen, Flächen vor dem Export geprüft) + Excellon-Bohrdaten (mm, PTH/NPTH getrennt, Langlöcher als Fräsweg) + Bohrpläne |
| `LandyHeater_RevB_BOM_JLCPCB.csv` | Comment, Designator, Footprint, LCSC Part # |
| `LandyHeater_RevB_CPL_JLCPCB.csv` | Designator, Mid X, Mid Y, Layer, Rotation (absolute Koordinaten wie die Gerber) |

Prüfung der Daten:

| Prüfung | Ergebnis |
|---|---|
| Bohrdaten gegen Platine | PTH: 316 × 0,3 mm (Vias), 12 × 0,2 mm (Wärmevias Modul), 14 × 1,2 mm (J1–J4), 4 Langlöcher 0,6 mm (J5-Schirm) · NPTH: 8 × 1,7 mm (Molex-Stifte), 2 × 0,65 mm (J5-Führung), 4 × 3,2 mm (Befestigung) – vollständig |
| Gerber | Einheit mm, Kontur 80 × 50 mm geschlossen, alle 4 Kupferlagen mit Inhalt, Paste nur oben |
| Platinendatei | durch den Export unverändert |

## 3. Drehlage der Bauteile (CPL)

JLCPCB bestückt nach eigenen Footprints, deren Nulllage oft um 90°/180° von KiCad abweicht. Angewandt sind die
Korrekturen der Community-Tabelle JLCKicadTools `cpl_rotations_db.csv` (auch von kicad-jlcpcb-tools genutzt):

| Footprint | Korrektur | Bauteile |
|---|---|---|
| SOT-23 | 180° | D5, D6, D8, D9, D10, D15–D18, Q1 |
| SOT-23-6 | −90° (U5), 180° (U9, anderer JLCPCB-Footprint) | U5, U9 |
| SOT-23-5 | −90° (wie SOT-23-6, **noch nicht in der Vorschau bestätigt**) | U10 |
| U3, U7, U9 (neue Teilenummern 17.10.2026) | wie bisher (U3 0°, U7 −90°, U9 180°) – **in der Vorschau prüfen**, JLCPCB kann für andere Teilenummern andere Footprints hinterlegen | U3, U7, U9 |
| SOT-353 / VSSOP-8 / Texas DRT-3 | −90° | U8 / U7 / U1 |
| CP_Elec_6.3x7.7 | 0° | C1 |

Ausgangspunkt war die Community-Tabelle; nach der ersten Bestückungsvorschau (15.10.2026) waren alle SOT-23-Teile, U1, U7,
U8, U9 um 90° und C1 um 180° verdreht – Werte oben entsprechend korrigiert. Diese Tabelle ist Erfahrungswissen, keine Garantie. **Maßgeblich ist die Bestückungsvorschau bei der JLCPCB-Bestellung**
(nach dem Hochladen von BOM und CPL): Dort bei diesen polungs-/lagerichtigen Bauteilen prüfen, dass Pin 1 bzw. die
Kathode auf der Markierung der Platine liegt, und gegebenenfalls drehen:

- Dioden: D2, D4 (SS16, Kathodenring), D3 (ESD5Z5.0), D22 (1N4148WS, Kathode links zu C20), D5, D6, D15–D18 (BAS116), D8, D9, D10 (PESD) – D1 und D7 (SMBJ18CA) sind bidirektional
- LEDs: D11–D14, D19–D21 (Kathode)
- ICs/Transistor: U1, U2, U3, U5, U6, U7, U8, U9, **U10 (neu)**, Q1, U4 (Modul; Antennenanschluss oben)
- C1 (Elko, Minus-Markierung), J5 (Steckseite zur Platinenkante), BT1 (Halter)

Vergleichsvorlage: Bestückungszeichnung mit Pin-1-/Polungsmarken [doc/Bestueckungszeichnung_RevB.pdf](doc/Bestueckungszeichnung_RevB.pdf) (PNG: [doc/Bestueckungszeichnung_RevB.png](doc/Bestueckungszeichnung_RevB.png)).

## 4. Bestelleinstellungen (Empfehlung)

| Einstellung | Wert |
|---|---|
| Lagen / Größe / Dicke | 4 / 80 × 50 mm / 1,6 mm |
| Lagenaufbau | **JLC04161H-7628** (danach ist das USB-Paar berechnet, Routing_Bericht 6.8) |
| Kupfer außen / innen | 1 oz / 0,5 oz |
| Impedanzkontrolle | nicht nötig (USB Full Speed); Lagenaufbau trotzdem wie oben wählen |
| Via-Abdeckung | Tented (Standard) |
| Oberfläche | **ENIG** (Entscheidung Auftraggeber 15.10.2026; eben – günstig für 0,5-mm-Raster und die VQFN-Gehäuse) |
| Lötstopp / Druck | frei wählbar (z. B. grün / weiß) |
| Bestellnummer auf der Platine | frei wählbar („Specify location" würde einen Platzhalter im Druck brauchen – nicht vorgesehen) |
| Bestückung | PCBA, nur **Oberseite**, Menge 5; Typ Economic, falls JLCPCB ihn für alle Teile anbietet, sonst Standard |
| Randstreifen (Edge Rails) | falls verlangt: „Added by JLCPCB" – mehrere Bauteile liegen < 3 mm an der Kante (J5 bündig, Taster, BT1) |
| Bestückungsbestätigung | „Confirm parts placement" aktivieren (zusätzliche Kontrolle der Drehlagen durch JLCPCB) |

J5 (USB-C) hat Durchsteck-Schirmlaschen; JLCPCB weist sie gegebenenfalls als Handlötung mit kleinem Aufpreis aus.

## 5. Offene Punkte

| Nr. | Punkt |
|---|---|
| P5-01 | Molex J1–J4 selbst beschaffen (105313-1302, -1303, -1304, -1305) und nach Erhalt einlöten |
| P5-02 | U10 nur 415 Stück Lager – bald bestellen (U3 seit 17.10.2026 gut lieferbar) |
| P5-03 | 3D-Modelle für U4, J1–J4, U2, U3, U6, L1, BT1 fehlen (nur Darstellung/Höhenprüfung, keine Auswirkung auf die Fertigung) |
| P5-04 | Messungen nach Bestückung (Anforderung V-02): Buck-Ripple und Lastsprung, effektive Kapazitäten |

## 6. Freigabe

Nach Freigabe durch den Auftraggeber: Paket nach `manufacturing/LandyHeater_RevB_<Datum>/`, Git-Tag `fab-released`.
