# Rev C – Bauteilliste, Live-Prüfung 17.10.2026

Erzeugt mit `python3 tools/check_bom.py LandyHeater.kicad_sch 5`. J1–J4 werden von Hand bestückt (nicht JLCPCB).

| Referenzen | Wert | LCSC | Hersteller-Nr. (LCSC) | Hersteller | Typ | Lager JLCPCB | Bedarf (5 Platinen) | Befund |
|---|---|---|---|---|---|---|---|---|
| BT1 | BR1225 | C20606803 | MY-1225-01-J | MYOUNG | Extended | 1196 | 5 | ok |
| C1 | 47uF | C2895270 | RVE47UF35V67RV0167 | KNSCHA | Extended | 8471 | 5 | ok |
| C12,C13 | 22uF | C12891 | CL31A226KAHNNNE | Samsung Electro-Mechanics | Basic | 492017 | 10 | ok |
| C16 | 18pF | C1647 | CL10C180JB8NNNC | Samsung Electro-Mechanics | Basic | 351353 | 5 | ok |
| C2,C15,C20,C23,C24 | 1uF | C15849 | CL10A105KB8NNNC | Samsung Electro-Mechanics | Basic | 9281307 | 25 | ok |
| C26 | 2.2uF | C50254 | CL31B225KBHNNNE | Samsung Electro-Mechanics | Basic | 338334 | 5 | ok |
| C27 | 10uF | C15850 | CL21A106KAYNNNE | Samsung Electro-Mechanics | Basic | 6507241 | 5 | ok |
| C3 | 470nF | C1623 | CL10B474KA8NNNC | Samsung Electro-Mechanics | Basic | 1323842 | 5 | ok |
| C4,C25 | 10nF | C57112 | 0603B103K500NT | FH | Basic | 5459463 | 10 | ok |
| C5 | 4.7uF | C19666 | CL10A475KO8NNNC | Samsung Electro-Mechanics | Basic | 3539258 | 5 | ok |
| C6,C10,C11,C28,C29,C30,C31 | 4.7uF | C29823 | 1206B475K500NT | FH | Basic | 653833 | 35 | ok |
| C7,C9,C14,C19,C22 | 100nF | C14663 | CC0603KRX7R9BB104 | YAGEO | Basic | 31924290 | 25 | ok |
| C8 | 1uF | C28323 | CL21B105KBFNNNE | Samsung Electro-Mechanics | Basic | 2338920 | 5 | ok |
| D1,D7 | SMBJ18CA | C78413 | SMBJ18CA/TR13 | Brightking | Extended | 185955 | 10 | ok |
| D11,D12,D13,D14,D19,D20,D21 | rot | C2286 | KT-0603R | Hubei KENTO Elec | Basic | 7573342 | 35 | ok |
| D2 | SS210 | C14996 | SS210 | MDD(Microdiode Semiconductor) | Basic | 786587 | 5 | ok |
| D4 | B5819W | C8598 | B5819W SL | JSCJ | Basic | 362760 | 5 | ok |
| D5,D6,D22,D15,D16,D17,D18 | 1N4148WS | C2128 | 1N4148WS | JSCJ | Basic | 2714724 | 35 | ok |
| FB1 | 600R | C1017 | – | – | Basic | 676453 | 5 | ok |
| J1 | 12V IN | C17345480 | 1053131302 | MOLEX | Extended | 80 | 5 | ok |
| J2 | AUTOTERM | C17554326 | 1053131304 | MOLEX | Extended | 9 | 5 | ok |
| J3 | 1-Wire | C17198650 | 1053131303 | MOLEX | Extended | 0 | 5 | Lager 0 < Bedarf 5 |
| J4 | Taster/LED | C17316840 | 1053131305 | MOLEX | Extended | 0 | 5 | Lager 0 < Bedarf 5 |
| J5 | USB4105-GF-A-060 | C3025063 | USB4105-GF-A-060 | Global Connector Technology | Extended | 1562 | 5 | ok |
| L1 | 6.8uH | C3040386 | FAUL0420-6R8MT | cjiang | Extended | 2772 | 5 | ok |
| Q11,Q13,Q14 | MMBT5401 | C8326 | MMBT5401(RANGE:200-300) | JSCJ | Basic | 554681 | 15 | ok |
| Q2,Q3,Q7,Q10 | AO3401A | C15127 | AO3401A | AOS | Basic | 698281 | 20 | ok |
| Q4,Q5,Q6,Q8 | AO3400A | C20917 | AO3400A | AOS | Basic | 1092984 | 20 | ok |
| Q9,Q12,Q1,Q15,Q16 | 2N7002 | C8545 | 2N7002 | JSCJ | Basic | 2598078 | 25 | ok |
| R1,R2 | 5.1k | C23186 | 0603WAF5101T5E | UNI-ROYAL | Basic | 23527865 | 10 | ok |
| R11 | 510R | C23193 | 0603WAF5100T5E | UNI-ROYAL | Basic | 3328838 | 5 | ok |
| R12,R13,R20,R36,R45 | 4.7k | C23162 | 0603WAF4701T5E | UNI-ROYAL | Basic | 18652387 | 25 | ok |
| R15,R16,R24 | 100R | C22775 | 0603WAF1000T5E | UNI-ROYAL | Basic | 10785234 | 15 | ok |
| R17,R22,R28,R32,R33 | 1k | C21190 | 0603WAF1001T5E | UNI-ROYAL | Basic | 23275243 | 25 | ok |
| R21 | 0R | C21189 | 0603WAF0000T5E | UNI-ROYAL | Basic | 23656308 | 5 | ok |
| R26 | 12k | C22790 | 0603WAF1202T5E | UNI-ROYAL | Basic | 951591 | 5 | ok |
| R27 | 3.3k | C22978 | 0603WAF3301T5E | UNI-ROYAL | Basic | 5895798 | 5 | ok |
| R3 | 220k | C22961 | 0603WAF2203T5E | UNI-ROYAL | Basic | 1265663 | 5 | ok |
| R30 | 1.8k | C4177 | 0603WAF1801T5E | UNI-ROYAL | Basic | 808617 | 5 | ok |
| R4 | 1M | C22935 | 0603WAF1004T5E | UNI-ROYAL | Basic | 5467378 | 5 | ok |
| R40,R46 | 10R | C22859 | 0603WAF100JT5E | UNI-ROYAL | Basic | 6081198 | 10 | ok |
| R43 | 51R | C23197 | 0603WAF510JT5E | UNI-ROYAL | Basic | 1969044 | 5 | ok |
| R5,R7,R8,R39,R42,R23,R29 | 10k | C25804 | 0603WAF1002T5E | UNI-ROYAL | Basic | 31150472 | 35 | ok |
| R6,R14,R18,R19,R37,R38,R41,R25,R31,R34,R35,R44 | 100k | C25803 | 0603WAF1003T5E | UNI-ROYAL | Basic | 19381541 | 60 | ok |
| R9,R10 | 22R | C23345 | 0603WAF220JT5E | UNI-ROYAL | Basic | 7758091 | 10 | ok |
| SW1 | RESET | C318884 | TS-1187A-B-A-B | XKB Connection | Basic | 295786 | 5 | ok |
| SW2 | BOOT | C318884 | TS-1187A-B-A-B | XKB Connection | Basic | 295786 | 5 | ok |
| SW3 | DIAG | C318884 | TS-1187A-B-A-B | XKB Connection | Basic | 295786 | 5 | ok |
| U1,U11,U12,U13 | SRV05-4 | C85364 | SRV05-4-P-T7 | PROTEK | Preferred | 36937 | 20 | ok |
| U10 | 78L05 | C71136 | 78L05G-AB3-R | UTC | Basic | 192003 | 5 | ok |
| U3 | LMR43610MB3RPER | C5899189 | LMR43610MB3RPER | TI | Extended | 1034 | 5 | ok |
| U4 | ESP32-S3-WROOM-1U-N16R8 | C3013946 | ESP32-S3-WROOM-1U-N16R8 | ESPRESSIF | Extended | 19518 | 5 | ok |
| U6 | PCF8563T | C7440 | PCF8563T/5,518 | NXP | Preferred | 38556 | 5 | ok |
| Y1 | 32.768kHz | C32346 | Q13FC13500004 | EPSON | Basic | 338338 | 5 | ok |
