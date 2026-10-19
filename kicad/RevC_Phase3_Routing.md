# Rev C – Phase 3, Schritt 6: Routingbericht

Stand 18.10.2026, Branch `claude/revC-costdown`. **Freigegeben 19.10.2026** (alle drei Punkte aus Abschnitt 5, D+-Schleife bleibt). Grundlage: [Platzierung](RevC_Phase3_Platzierung.md), freigegeben 18.10.2026.

Werkzeugkette (reproduzierbar, in dieser Reihenfolge):

1. `tools/route_manual_revc.py` – kritische Pfade von Hand:
   - A: 12-V-Eingang
   - B: Buck nach TI SNVSBY5B
   - C: USB
   - D: Q13-Wärmefläche
2. `tools/route_planevias.py` – Anbindung der Pads an die Ebenen (GND L2, 3V3/VIN L3).
3. `tools/freeroute.py` – Freerouting 2.1.0 für die übrigen Signale.
4. `tools/route_finish_revc.py` – Nacharbeit:
   - Handkorrekturen,
   - Ergebnisse des Labyrinth-Routers `tools/maze_route.py`.
5. `tools/zones.py --fill-all`, `tools/stitch_gnd.py`, `tools/silkscreen.py`.
6. Prüfungen: DRC mit Schaltplan-Parität, `check_connectivity`, `check_routing`, `check_plane_vias`, **neu** `check_usb`.

## 1. Ergebnis

| Kriterium | Ergebnis |
|---|---|
| DRC (Projektregeln, nicht gelockert) | 0 Verletzungen, 0 offene Verbindungen |
| Schaltplan-Parität | 0 Abweichungen |
| `check_connectivity` (Kupfer allein) | OK: 0 Kurzschlüsse, 0 Unterbrechungen, Kupfer = Schaltplan |
| `check_routing` | OK |
| Y-03 (L4 über der L3-Teilung) | eingehalten; Ausnahmen nur die statischen Diagnose-Zuleitungen 12V_PROT und VBUS_PROT (≈ 1 mA, wie Rev B) |
| Vias unter Knopfzelle / Modul | keine (außer GND bzw. den Wärmevias des Moduls) |
| `check_plane_vias` | 108 Pads mit Via-Platz, 0 ohne |
| `check_usb` | OK: 0,27 mm, keine Ecken, Abstand 0,150 mm, D+ = D− in beiden Steckerlagen (Abschnitt 2) |
| Vias | 325: 137 GND-Heftvias, 65 Flächenvias, 48 manuell, 40 Freerouting, 35 Nacharbeit |
| Bahnlänge | L1 724 mm, L4 494 mm |
| Spitze Winkel | 3 Hinweise (GND bei 109,0/137,05, 3V3_SENSOR_SW an Q10.3, RTC_INT_N bei 146,3/120,4), unkritisch |

![L1 (Oberseite, Flächen ausgeblendet)](doc/RevC_Routing_1_L1.png)

![L4 (Unterseite, Durchsicht von oben, Flächen ausgeblendet)](doc/RevC_Routing_2_L4.png)

![L3: VIN_SYS (Band unten, Buck-Eingang links) und 3V3_CORE (Rest)](doc/RevC_Routing_3_L3.png)

## 2. USB D+/D− (Y-03)

### Impedanz: 0,27/0,15 mm statt 0,24/0,15 mm

Den Lagenaufbau habe ich mit einem 2D-Feldlöser nachgerechnet (`sim/usb_impedanz.py` / `.c`). Annahmen:
- JLC04161H-7628,
- L1 über L2-GND, Prepreg 0,2104 mm, εr 4,4,
- Kupfer 35 µm,
- Lötstopplack 15 µm, εr 3,8.

Kontrolle des Lösers an einer 0,35-mm-Einzelleitung: 52,7 Ω, Hammerstad-Jensen ergibt 52,9 Ω.

| Breite / Abstand | Zdiff mit Lack | ohne Lack |
|---|---|---|
| 0,24 / 0,15 mm (Rev B, bisher Rev C) | 94,3 Ω | 100,6 Ω |
| 0,26 / 0,15 mm | 91,4 Ω | 97,3 Ω |
| **0,27 / 0,15 mm (Rev C neu)** | **90,0 Ω** | 95,7 Ω |
| 0,28 / 0,15 mm | 88,7 Ω | 94,2 Ω |

- Die frühere Angabe „0,24/0,15 = 90 Ω (JLC-Rechner)“ in der Regeldatei war falsch, das Paar lag bei 94 Ω.
- Netzklasse USB (`.kicad_pro`) und der Kommentar in `LandyHeater.kicad_dru` sind auf 0,27 mm korrigiert.
- Das Rev-B-Board ist unverändert, die Rev-B-Bestellung ist angehalten. Bei einer Wiederaufnahme muss dort dieselbe Korrektur nachgezogen werden.

### Führung

- **Breite:** durchgehend 0,27 mm, auch:
  - zwischen den Steckerpads (Abstand zum Nachbarpad 0,215 mm),
  - in der D+-Schleife,
  - in der L4-Brücke,
  - auf der Modulseite der Serienwiderstände R9/R10.
- **Ecken:** keine. Jeder Richtungswechsel ist ein Bogen. Im gekoppelten Abschnitt sind die Bögen konzentrisch: Außenbahn r + 0,42 mm, Innenbahn r − 0,42 mm, Abstand also überall 0,15 mm.
  - Radien D− (Bezugsbahn): 1,0 mm an den 45°-Sprüngen, 0,4–0,5 mm an den 90°-Wenden.
  - In U1-Pads und an Pads: 0,2–0,3 mm.
- **Pinout-Kreuzung am Stecker:**
  - D+ (B6 ↔ A6) über eine Schleife hinter den Padenden,
  - D− (B7) über eine L4-Brücke zum Landevia von A7,
  - D− läuft waagrecht ins Via.
- **U1 (ESD, Durchfluss):** Beide Leitungen laufen über ihre Pads.
  - D− biegt in Pad 4 ab.
  - D+ wendet in Pad 1.
  - So entstehen keine Stiche.
- **Referenz:** L2-GND ist unter dem ganzen Paar ungeteilt. Das Paar wechselt außer der Brücke am Stecker keine Lage.

### Längen (Steckerpad → Modulpad, Via-Hülse 1,585 mm, R9/R10 gleiche Bauform)

| Steckerlage | D+ | D− | Unterschied |
|---|---|---|---|
| A (A6/A7) | 32,363 mm | 32,363 mm | 0,000 mm |
| B (B6/B7) | 37,063 mm | 37,063 mm | 0,000 mm |

Der Ausgleich wird in `route_manual_revc.py` aus der Geometrie gelöst und von `check_usb.py` unabhängig am Board nachgemessen (Grenze 0,05 mm):
- **Steckerlage B:** Der D−-Umweg über die L4-Brücke (inkl. zwei Via-Hülsen) wird durch die Tiefe der D+-Schleife ausgeglichen; sie reicht bis x 174,10.
  - Die Schleife liegt unter dem Steckerkörper, mit Lack bedeckt.
  - Abstand zu den Führungsbohrungen > 1,8 mm.
- **Steckerlage A:** Der D+-Umweg durch U1 Pad 1 wird durch eine Ausgleichsbucht ausgeglichen: 0,67 mm hoch, im noch ungekoppelten D−-Stück direkt nach U1.

![USB an U1 und J5](doc/RevC_Routing_4_USB_U1.png)

![USB am Modul (R9/R10)](doc/RevC_Routing_5_USB_Modul.png)

### Hinweis C17/C18 (DNP)

- C18.1 überlappt die D+-Bahn; die Verbindung bleibt innerhalb des Pads, also ohne Stich.
- C17.1 hängt an einem 0,44-mm-Stich, weil das Pad nicht auf der Bahn liegt (Platzierung freigegeben).
- Bei 12 Mbit/s spielt das keine Rolle (Flanken ≥ 4 ns, also ≥ 0,6 m auf der Leitung).

## 3. L3-Teilung und Y-03

- **VIN-Insel entfernt.** Die VIN_SYS-Insel unter der LED-Stromquelle samt Steg ist entfallen (`tools/zones.py`).
  - Ihr Rand lag quer unter sechs L4-Bahnen: AUTOTERM_RX, I2C_SDA/SCL, Q15-G, Q13-B, AUTOTERM_12V.
  - R43.1, Q14.2 und R44.1 (≈ 11 mA) werden jetzt über Bahnen versorgt, die in der 3V3-Fläche bleiben. Ihre Flächenvias sind entfallen.
- **Labyrinth-Router.** `maze_route.py` sperrt auf L4 ein Band von 0,5 mm beiderseits der Teilung (außer den Ausnahmen aus `check_routing`).
  - Kreuzungen der Teilung liegen damit auf L1 über L2-GND.
- **Neu geführt.** Diese Freerouting-Abschnitte kreuzten auf L4 den VIN-Streifen (y 137,6) und sind jetzt auf L1 bzw. mit Via davor:
  - 1WIRE_DQ_C → TP22,
  - 3V3_SENSOR_SW → TP23,
  - CTRL_TX J2.3 → TP17,
  - USB_VBUS → R5.1.

## 4. Nacharbeit (`tools/route_finish_revc.py`)

| Stelle | Lösung |
|---|---|
| U4.10–12 (AUTOTERM TX/RX/OE) | je ein Via in der 2-mm-Gasse links der Pads, weiter auf L4; I2C_SDA dafür bei x 151,0 an den Pads vorbei |
| U4.9 I2C_SCL | Freerouting hatte L1 unter dem Modul und ein Via unter dem Modulkörper. Neu: Via in derselben Gasse, auf L4 unter der Padreihe (östlich der TX/RX/OE-Vias) nach unten, bei y 121,51 zu U6.6 |
| U4.18 LED-PWM, U4.22 SENSOR_EN | Via direkt unter dem Pad, in der Gasse zwischen Padreihe und USB-Paar, auf L4 unter dem Paar hindurch |
| VBUS_PROT → R27 | Freerouting lag diagonal unter der Modulhälfte und blockierte die Pads. Neu auf L4 bei y 112,0, links an den Mittelpad-Vias von U4 vorbei, Via oberhalb von SENSOR_EN |
| Q13-Basis | auf L1 durch VIN-Pads gesperrt; über L4 am rechten Rand der Q13-Wärmefläche (die L4-Fläche bleibt über ihren unteren Teil zusammenhängend) |
| RXD0 → TP11 | Via außerhalb des Modulkörpers (x 172,0) statt darunter |
| VBAT, RTC_VDD | ohne Vias unter der Knopfzelle, auf L1 |
| Restliche Signale | Labyrinth-Router (A*, 0,1-mm-Raster, Projektabstände), Ausgabe unverändert im Skript |

**Weitere Korrekturen:**
- C8.2 und C29.2 sind voll an die Buck-GND-Fläche angebunden (DRC hatte „starved thermal“ gemeldet).
- Die Beschriftungen „1“, „2“, „STATUS“ sind 0,8 mm hoch, weil die Regel mindestens 0,8 mm verlangt. „DIAG“ ist 0,2 mm tiefer gesetzt.

## 5. Offene Punkte / zur Freigabe

1. **USB-Paarbreite 0,27/0,15 mm** (90 Ω) statt der bisherigen 0,24 mm. Die Rev-B-Unterlagen sind nicht angepasst.
2. **Wegfall der VIN-Insel auf L3** (Y-03). Die LED-Stromquelle wird über Bahnen versorgt; die Zuleitung ist ≈ 25 mm lang bei 0,2 mm Breite, der Spannungsabfall liegt bei 11 mA unter 1 mV.
3. **D+-Schleife unter dem Steckerkörper** bis x 174,1, zum Längenausgleich der Steckerlage B.

Nach Freigabe folgen die Fertigungsdaten (Gerber, Bohrdaten, BOM/CPL für JLCPCB).
