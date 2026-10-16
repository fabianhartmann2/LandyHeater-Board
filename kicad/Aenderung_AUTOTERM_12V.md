# Änderung AUTOTERM 12 V (16.10.2026)

## 1. Anlass

J2 Pin 1 führt **12 V**, nicht 5 V (Messfehler korrigiert, Messung Auftraggeber 16.10.2026). TX und RX bleiben
5-V-Pegel.

- Die Spannung liegt an, solange die Heizung an 12 V hängt. Sie versorgte das Original-Bedienteil von Autoterm.
- Ob Pin 1 direkt am Fahrzeug-12-V hängt, ist offen. Deshalb gilt dasselbe Transientenprofil wie am 12-V-Eingang J1
  (P-03, V-01).

Bisherige Schaltung: VCCB von U7 (TXU0202, **max. 5,5 V**) direkt über R15 100 Ω / C20 1 µF aus Pin 1, dazu ESD5Z5.0.
Mit 12 V wären U7 und die ESD-Diode zerstört worden.

## 2. Umsetzung

| Teil | Vorher | Jetzt | Begründung |
|---|---|---|---|
| Netz Pin 1 | `AUTOTERM_5V` | `AUTOTERM_12V` (Netzklasse Extern 0,3 mm) | Spannung |
| D7 | ESD5Z5.0 (SOD-523) | **SMBJ18CA** (D_SMB, LCSC C78413), direkt an J2 | gleicher TVS wie D1 an J1, V-03 |
| R15 | 100 Ω | 100 Ω (unverändert) | Strombegrenzung, Filter mit C20 |
| D22 | – | **1N4148WS** (SOD-323, C2128, Basic) | U10 IN darf nicht unter −0,3 V (TI Abs. Max.); sperrt negative Pulse und Entladung von C20/C27 nach J2 |
| C20 | 1 µF am VCCB | 1 µF / 50 V als LDO-Eingang | TI: CIN > 0,1 µF |
| U10 | – | **TPS7B6950QDBVRQ1** (SOT-23-5, C132202) | 5 V, 150 mA, IN bis 40 V (45 V/200 ms), Iq 15 µA, AEC-Q100 |
| C27 | – | 10 µF / 25 V X5R 0805 (C15850, Basic) | TI: CO 2,2–100 µF effektiv |
| C22 | 100 nF an VCCB | unverändert | TXU0202 11.1 |
| R29 | 3,3 kΩ | **10 kΩ** (C25804) | HEAT-LED an 12 V ≈ 0,9 mA |
| TP16 | „5VA“ | Netz `AUTOTERM_12V`, Druck **„HZ“** (Heizung) | Platz: links neben TP16 sitzt jetzt U10 |

**Abweichung von der ersten Empfehlung (PESD24VS1UB, SOD-523):** Die Simulation V-03 zeigt, dass eine kleine ESD-Diode
an Pin 1 bei Puls 2a überlastet wird. Gerechnet wurden 848 W gegen zulässige ≈ 100 W. Daher ist D7 jetzt der
600-W-TVS wie an J1. Ergänzt wurde außerdem die Sperrdiode D22, wegen des U10-Eingangsgrenzwerts bei negativen Pulsen.
Eine Reihenschaltung mit R15 vor einer kleinen TVS wäre auch möglich gewesen; für den Pulsbetrieb der 0603-Widerstände
gibt es aber keine Datenblattwerte (ROHM ESR, Panasonic ERJ-P, Vishay HP geprüft).

Schaltplan: Blatt 03, eigene Zeile über dem Pegelwandler. Erzeugt mit [tools/sch_autoterm_12v.py](tools/sch_autoterm_12v.py)
aus dem freigegebenen Stand; Bestellfelder setzt [tools/set_bom_fields.py](tools/set_bom_fields.py).

![Schaltplan](doc/AUTOTERM12V_Schaltplan.png)

## 3. Simulation V-03

[sim/v03_autoterm.py](sim/v03_autoterm.py), ngspice (KiCad). Modelle:

- SMBJ18CA wie V-01 (V_BR max 22,1 V, V_C 29,2 V bei 20,5 A).
- PESD24VS1UB nach Nexperia (V_BR 27 V, V_CL 36 V @ 1 A).
- TPS7B6950 als Verhaltensmodell (5 V, UVLO 3,65 V, 300 mA Begrenzung, Iq 15 µA, Substratdiode an IN).
- C20 auf 0,6 µF und C27 auf 6 µF reduziert (DC-Bias).
- HEAT-LED ungünstig: DIAG_K auf GND.

Variante A ist der erste Entwurf (verworfen), Variante B ist umgesetzt.

**Betriebspunkte (B), Last 1 mA:**

| J2.1 | VCCB | U10 IN | HEAT-LED | P R29 |
|---|---|---|---|---|
| 0 V | 0 V | 0 V | – | – |
| 6 V | 4,77 V (Dropout) | 4,8 V | 0,33 mA | 1 mW |
| 9 V | 5,00 V | 8,3 V | 0,63 mA | 4 mW |
| 12 V | 5,00 V | 11,3 V | 0,92 mA | 9 mW |
| 14,8 V | 5,00 V | 14,1 V | 1,20 mA | 14 mW |
| 16 V | 5,00 V | 15,3 V | 1,32 mA | 17 mW |

- Einschalten 0 → 14,8 V in 1 ms: VCCB max. 5,01 V, kein Überschwingen.
- Kurzschluss an J2.1: D22 sperrt, C27 hält VCCB, kein Rückstrom aus C20/C27 in den Stecker.

**Pulse (wie V-01, ISO 7637-2 Pegel IV, angenommen):**

| Puls | V(J2) max/min | U10 IN max/min | VCCB | D7 Spitze / zulässig* | D7 Energie | U_R D22 |
|---|---|---|---|---|---|---|
| 2a +112 V, 2 Ω, 50 µs | 47,5 / 13,5 V | 22,4 / 12,9 V | 5,00 V | 1666 W / 2683 W | 24 mJ | – |
| 1 −150 V, 10 Ω, 2 ms | 0 / −31,3 V | 0,0 / −0,0 V | 0 V | 370 W / 424 W | 189 mJ | 31 V (100 V) |
| 3a −220 V, 50 Ω, 0,1 µs | 13,5 / −25,3 V | 12,9 V | 5,00 V | 80 W | < 0,1 mJ | 38 V (100 V) |
| 3b +150 V, 50 Ω, 0,1 µs | 24,7 V | 12,9 V | 5,00 V | 58 W | < 0,1 mJ | – |
| ESD 8 kV / 330 Ω | 39,7 V | 12,9 V | 5,00 V | 949 W (ns) | < 0,1 mJ | – |

\* Spitzenleistung ∝ t^−½ aus 600 W (10/1000 µs), wie in V-01. Energie zulässig ≈ 0,86 J.

**Ergebnis:** Alle Werte liegen innerhalb der Grenzen:

| Bauteil | Grenze | Höchstwert |
|---|---|---|
| U10 IN | −0,3 … 40 V | −0,0 … 22,4 V |
| VCCB | ≤ 5,5 V | 5,01 V |
| C20 | 50 V | 22,4 V |
| HEAT-LED-Zweig in Sperrrichtung | BAS116 85 V | 31 V |

Variante A verletzt zwei Grenzen:

- D7 bei Puls 2a mit 848 W gegen 101 W zulässig, bei Puls 1 mit 14 A in Flussrichtung.
- U10 IN mit −0,8 V bei Puls 1.

**Grenzen (wie J1):** Eine Dauerspannung über ≈ 20 V überlastet D7, z. B. Starthilfe mit 24 V oder ein Lastabwurf
ohne zentrale Begrenzung. Die SPICE-Rechnung zeigt bei 24 V Dauer 1,4 A durch D7. Wie bei D1 ist das für die
Zweitbatterie hinter dem Ladebooster keine Anforderung. Abgesichert wird über die Fahrzeugsicherung der Heizung.

## 4. Layout

**Platzierung** ([tools/place_v2.py](tools/place_v2.py), Platzierungsprüfung ohne Fehler):

- D7 (SMB) liegt quer direkt über J2: Pad 1 über J2.1, Pad 2 (GND) über J2.2. Der Pulsstrom läuft über je eine
  0,8-mm-Bahn J2.1 → D7.1 und D7.2 → J2.2, dazu ein Flächenvia.
- R15, R16 und R17 sind 1,2 mm nach oben gerückt. R15 ist um 180° gedreht: das D22-Pad liegt in der 3V3-Hälfte, das
  12-V-Pad in der VIN-Hälfte von L3 (Y-03, siehe unten).
- U10 sitzt in der Lücke zwischen C11 (mit den Buck-Vias bei x 121), FID3 und den AUTOTERM-Testpunkten. Die beiden
  Testpunktreihen TP16–TP21 sind dafür um 1,1 mm nach rechts gerückt.
- C27 sitzt direkt über OUT/GND, C20 und D22 direkt unter IN (TI 11.1).
- C22 ist 0,3 mm höher, R18 0,5 mm tiefer gesetzt (Platz für R16 bzw. die TP16-Beschriftung).

**Routing:**

- Plattenabgleich mit [tools/sync_from_schematic.py](tools/sync_from_schematic.py): neue Footprints, D7-Tausch,
  Netze nach Netzliste. Kupfer aufgeteilter Netze wurde entfernt, ebenso altes Freerouting-Kupfer der betroffenen Netze
  im Bereich J2/U7.
- Handrouting U10-Block und D7 in [tools/route_manual.py](tools/route_manual.py) (Block I).
- Kanal links von U7 (TX/OE) und B2-Anschluss von Hand in [tools/route_finish.py](tools/route_finish.py); Rest mit dem
  Labyrinth-Router.
- Y-03: D22 liegt in der 3V3-Hälfte, R15.1 nach der Drehung ebenfalls. `AUTOTERM_12V` wechselt die Hälfte auf L1,
  L4 kreuzt die Teilung nicht. Ausnahmen bleiben nur 12V_PROT/VBUS_PROT wie bisher.

![Layout L1 (links) und L4 (rechts)](doc/AUTOTERM12V_Layout.png)

## 5. Prüfungen (16.10.2026)

| Prüfung | Ergebnis |
|---|---|
| ERC | 0 |
| DRC (alle Schweregrade, mit Schaltplanabgleich) | 0 Verletzungen, 0 offene Verbindungen, 0 Abweichungen |
| `check_connectivity` (Kupfer gegen Schaltplan-Netzliste) | 0 Kurzschlüsse, 0 Unterbrechungen |
| `check_routing` | Y-03 eingehalten (nur die bekannten Ausnahmen), 6 spitze Winkel wie bisher (R-05) |
| `check_placement` | keine Fehler; D7.1 → J2.1 4,3 mm, C20/C27 an U10 |
| `check_plane_vias` | alle Pads mit Via-Platz |
| `check_bom` (live, 5 Platinen) | alle neuen Teile lieferbar; U10: 415 Stück bei JLCPCB |

Kennzahlen: L1 684 mm, L4 453 mm, 315 Vias (144 Heftvias, 63 Handrouting, 55 Flächenanbindung, 35 Nacharbeit,
18 Freerouting).

## 6. Fertigung

- `tools/fab_jlcpcb.py` erzeugt jetzt 50 BOM-Positionen mit 100 Bauteilen. D1 und D7 bilden eine gemeinsame Position.
- Drehkorrektur U10 (SOT-23-5): −90° wie SOT-23-6 (U5). Bei der Bestückungsvorschau prüfen (siehe Phase5_Fertigung.md).

## 7. Offene Punkte

| Nr. | Punkt |
|---|---|
| AT-01 | U10 nur 415 Stück am Lager (JLCPCB/LCSC) – mit der Bestellung nicht warten. Ausweichteil bei Ausverkauf: TPS7B6950QDBVRQ1 über Mouser/DigiKey beistellen. |
| AT-02 | JLCPCB-Vorschau: Pin 1 von U10 (SOT-23-5), Polung D22 (Kathode zu C20) prüfen. |
| AT-03 | Abnahmetest 10: an der Heizung J2.1 messen (Ruhe und Fahrbetrieb), VCCB = 5,0 V, HEAT-LED. |
