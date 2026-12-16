# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **750**, MST 1833.2 mm, RUDY peak 2.23 / overflow 50.15
- global route (estimate): 2340.6 mm, **70 signal vias** (+76 plane fan-out), overflow **0.15** on 2 edges / 0 via cells, pin-access overflow 0.29, failed 0, util peak 1.05
- routing: 2420.9 mm, **166 vias** (166 signal, 0 plane fan-out, 0 stitching), unrouted **97**, dangling 0, detour p50/p90 1.26/1.89, copper util peak 2.6
- decaps: 12/28 beyond limit, median 2.29 mm, max 8.36 mm · crystal max 6.49 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 86.8 mm (critical 19.0), split crossings 0 (critical 0), slot crossings 92, layer changes without return path **8**/9, stubs 0 (0 mm), via stubs 5, diff layer mismatch 12.1 mm

## Issues (unrouted 97, si_reference 29, congestion 7, crossing 3, pin_escape 7, detour 9, decap_loop 5, crystal 1, si_return_path 6, si_diffpair 2, si_via_stub 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-407.9, -590.6, -307.9, -490.6]
- nets: GND
- detail: from=J12.1, to=C1.2, gap_mm=19.22
- blame: J12 0.5: J12.1 not connected; C1 0.5: C1.2 not connected

### UR2 unrouted · severity 1.0
- region [-572.2, 36.1, -472.2, 136.1]
- nets: GND
- detail: from=J3.1, to=C2.2, gap_mm=11.45
- blame: J3 0.5: J3.1 not connected; C2 0.5: C2.2 not connected

### UR3 unrouted · severity 1.0
- region [-500.9, 101.1, -400.9, 201.1]
- nets: GND
- detail: from=J3.1, to=C3.2, gap_mm=14.31
- blame: J3 0.5: J3.1 not connected; C3 0.5: C3.2 not connected

### UR4 unrouted · severity 1.0
- region [341.4, 444.4, 441.4, 544.4]
- nets: GND
- detail: from=J11.1, to=C4.2, gap_mm=18.89
- blame: J11 0.5: J11.1 not connected; C4 0.5: C4.2 not connected

### UR5 unrouted · severity 1.0
- region [461.5, -179.1, 561.5, -79.1]
- nets: GND
- detail: from=J7.2, to=C5.2, gap_mm=14.76
- blame: J7 0.5: J7.2 not connected; C5 0.5: C5.2 not connected

### UR6 unrouted · severity 1.0
- region [412.9, -301.5, 513.0, -201.5]
- nets: GND
- detail: from=J7.2, to=C6.2, gap_mm=17.16
- blame: J7 0.5: J7.2 not connected; C6 0.5: C6.2 not connected

### UR7 unrouted · severity 1.0
- region [460.0, -78.5, 560.0, 21.5]
- nets: GND
- detail: from=J7.2, to=C7.2, gap_mm=16.68
- blame: J7 0.5: J7.2 not connected; C7 0.5: C7.2 not connected

### UR8 unrouted · severity 1.0
- region [470.7, 274.6, 570.7, 374.6]
- nets: GND
- detail: from=J5.3, to=C8.2, gap_mm=16.52
- blame: J5 0.5: J5.3 not connected; C8 0.5: C8.2 not connected

### UR9 unrouted · severity 1.0
- region [466.0, -118.8, 566.0, -18.8]
- nets: GND
- detail: from=J7.2, to=C9.2, gap_mm=15.48
- blame: J7 0.5: J7.2 not connected; C9 0.5: C9.2 not connected

### UR10 unrouted · severity 1.0
- region [517.0, 260.8, 617.0, 360.8]
- nets: GND
- detail: from=J5.3, to=C10.2, gap_mm=14.62
- blame: J5 0.5: J5.3 not connected; C10 0.5: C10.2 not connected

### UR11 unrouted · severity 1.0
- region [405.7, -342.3, 505.7, -242.3]
- nets: GND
- detail: from=J7.2, to=C11.2, gap_mm=18.0
- blame: J7 0.5: J7.2 not connected; C11 0.5: C11.2 not connected

### UR12 unrouted · severity 1.0
- region [-587.0, -626.4, -487.0, -526.4]
- nets: GND
- detail: from=J12.1, to=C12.2, gap_mm=10.45
- blame: J12 0.5: J12.1 not connected; C12 0.5: C12.2 not connected

… 158 more issues in report.json

## Proposed rules (51; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-444.9, -517.7, 455.1, 482.3] ≥1044 mil (10 nets); R2 [405.1, 32.3, 705.1, 332.3] ≥168 mil (10 nets); R3 [555.1, 382.3, 655.1, 532.3] ≥48 mil (4 nets); R4 [-294.9, -667.7, -144.9, -467.7] ≥120 mil (10 nets); R5 [-744.9, -317.7, -644.9, -67.7] ≥96 mil (8 nets); R6 [-694.9, -617.7, -444.9, -17.7] ≥312 mil (10 nets); R7 [-744.9, 232.3, -594.9, 532.3] ≥96 mil (8 nets)
- keepout: R8 J3:E band [-676.2, 201.1, -526.2, 476.1]; R9 U2:S band [-440.9, 108.9, -303.2, 258.9]; R10 J11:S band [-650.0, 416.6, 650.0, 566.6]; R11 J12:N band [-650.0, -566.6, 650.0, -416.6]; R12 U1:W band [-553.7, -263.8, -403.7, 171.2]; R13 U1:N band [-224.4, 364.3, 224.4, 514.3]; R14 U1:E band [403.7, -263.8, 553.7, 171.2]
- near (35): R15 C5→U1.24≤120, R16 C13→U5.1≤120, R17 C19→U5.6≤120, R18 C18→U5.1≤120, R19 C14→U2.7≤120, R20 C16→U2.6≤120, R21 C15→U2.6≤120, R22 C22→U6.6≤120, R23 C20→U6.2≤120, R24 C23→U6.6≤120, R25 C29→U9.7≤120, R26 C28→U9.7≤120, R27 Y1→U1.6≤250, R28 C1→Y1.*≤150, R29 C1→Y1.*≤150, R30 C11→Y1.*≤150, R31 C11→Y1.*≤150, R32 C17→Y1.*≤150, R33 C17→Y1.*≤150, R34 C2→Y1.*≤150 …
- diff_pair: R50 CAN_H/CAN_L, R51 USB_DP/USB_DM
