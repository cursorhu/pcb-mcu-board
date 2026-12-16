# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **750**, MST 1833.2 mm, RUDY peak 2.23 / overflow 49.48
- global route (estimate): 2338.1 mm, **71 signal vias** (+76 plane fan-out), overflow **0.15** on 2 edges / 0 via cells, pin-access overflow 0.29, failed 0, util peak 1.05
- routing: 2402.7 mm, **199 vias** (172 signal, 27 plane fan-out, 0 stitching), unrouted **80**, dangling 2, detour p50/p90 1.18/1.93, copper util peak 2.21
- decaps: 12/28 beyond limit, median 2.29 mm, max 8.36 mm · crystal max 6.49 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 97.9 mm (critical 11.7), split crossings 0 (critical 0), slot crossings 105, layer changes without return path **3**/5, stubs 0 (0 mm), via stubs 1, diff layer mismatch 14.2 mm

## Issues (unrouted 80, congestion 6, crossing 3, pin_escape 7, detour 12, si_reference 31, decap_loop 5, crystal 1, si_return_path 3, dangling_copper 2, si_diffpair 2, si_via_stub 1, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-287.2, 191.2, -187.2, 291.1]
- nets: GND
- detail: from=U6.1, to=U6.9, gap_mm=1.21
- blame: U6 0.5: U6.1 not connected; U6 0.5: U6.9 not connected

### UR2 unrouted · severity 1.0
- region [-244.8, -465.0, -144.8, -365.0]
- nets: GND
- detail: from=C1.2, to=C12.2, gap_mm=9.28
- blame: C1 0.5: C1.2 not connected; C12 0.5: C12.2 not connected

### UR3 unrouted · severity 1.0
- region [-782.3, -158.9, -682.3, -58.9]
- nets: GND
- detail: from=J13.6, to=C13.2, gap_mm=4.55
- blame: J13 0.5: J13.6 not connected; C13 0.5: C13.2 not connected

### UR4 unrouted · severity 1.0
- region [-573.6, 21.8, -473.6, 121.8]
- nets: GND
- detail: from=C23.2, to=C14.2, gap_mm=3.96
- blame: C23 0.5: C23.2 not connected; C14 0.5: C14.2 not connected

### UR5 unrouted · severity 1.0
- region [-537.1, 398.4, -437.1, 498.4]
- nets: GND
- detail: from=U2.1, to=C17.2, gap_mm=1.37
- blame: U2 0.5: U2.1 not connected; C17 0.5: C17.2 not connected

### UR6 unrouted · severity 1.0
- region [-510.6, 11.0, -410.6, 111.0]
- nets: GND
- detail: from=C23.2, to=C18.2, gap_mm=2.24
- blame: C23 0.5: C23.2 not connected; C18 0.5: C18.2 not connected

### UR7 unrouted · severity 1.0
- region [-739.0, -175.6, -639.0, -75.6]
- nets: GND
- detail: from=J13.6, to=C19.2, gap_mm=5.6
- blame: J13 0.5: J13.6 not connected; C19 0.5: C19.2 not connected

### UR8 unrouted · severity 1.0
- region [-299.6, -144.5, -199.7, -44.5]
- nets: GND
- detail: from=C2.2, to=C24.2, gap_mm=5.93
- blame: C2 0.5: C2.2 not connected; C24 0.5: C24.2 not connected

### UR9 unrouted · severity 1.0
- region [-145.4, -458.1, -45.4, -358.1]
- nets: GND
- detail: from=C1.2, to=C25.2, gap_mm=4.31
- blame: C1 0.5: C1.2 not connected; C25 0.5: C25.2 not connected

### UR10 unrouted · severity 1.0
- region [583.7, -221.2, 683.7, -121.2]
- nets: GND
- detail: from=D5.2, to=C29.2, gap_mm=1.35
- blame: D5 0.5: D5.2 not connected; C29 0.5: C29.2 not connected

### UR11 unrouted · severity 1.0
- region [621.2, 275.1, 721.2, 375.1]
- nets: GND
- detail: from=C26.2, to=D1.2, gap_mm=1.98
- blame: C26 0.5: C26.2 not connected; D1 0.5: D1.2 not connected

### UR12 unrouted · severity 1.0
- region [548.3, -433.9, 648.3, -333.9]
- nets: GND
- detail: from=U9.5, to=D4.2, gap_mm=3.25
- blame: U9 0.5: U9.5 not connected; D4 0.5: D4.2 not connected

… 143 more issues in report.json

## Proposed rules (50; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-444.9, -567.7, 505.1, 532.3] ≥1068 mil (10 nets); R2 [-644.9, 82.3, -294.9, 582.3] ≥168 mil (10 nets); R3 [405.1, 82.3, 755.1, 382.3] ≥168 mil (10 nets); R4 [405.1, 482.3, 605.1, 632.3] ≥84 mil (7 nets); R5 [-594.9, -467.7, -394.9, -367.7] ≥72 mil (6 nets); R6 [-744.9, 232.3, -594.9, 532.3] ≥96 mil (8 nets)
- keepout: R7 J3:E band [-676.2, 201.1, -526.2, 476.1]; R8 U2:S band [-440.9, 108.9, -303.2, 258.9]; R9 J11:S band [-650.0, 416.6, 650.0, 566.6]; R10 J12:N band [-650.0, -566.6, 650.0, -416.6]; R11 U1:W band [-553.7, -263.8, -403.7, 171.2]; R12 U1:N band [-224.4, 364.3, 224.4, 514.3]; R13 U1:E band [403.7, -263.8, 553.7, 171.2]
- near (35): R14 C5→U1.24≤120, R15 C13→U5.1≤120, R16 C19→U5.6≤120, R17 C18→U5.1≤120, R18 C14→U2.7≤120, R19 C16→U2.6≤120, R20 C15→U2.6≤120, R21 C22→U6.6≤120, R22 C20→U6.2≤120, R23 C23→U6.6≤120, R24 C29→U9.7≤120, R25 C28→U9.7≤120, R26 Y1→U1.6≤250, R27 C1→Y1.*≤150, R28 C1→Y1.*≤150, R29 C11→Y1.*≤150, R30 C11→Y1.*≤150, R31 C17→Y1.*≤150, R32 C17→Y1.*≤150, R33 C2→Y1.*≤150 …
- diff_pair: R49 CAN_H/CAN_L, R50 USB_DP/USB_DM
