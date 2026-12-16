# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 0.94 / overflow 1.78
- global route (estimate): 2333.0 mm, **59 signal vias** (+85 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- routing: 2016.9 mm, **191 vias** (119 signal, 67 plane fan-out, 5 stitching), unrouted **309**, dangling 79, detour p50/p90 1.45/3.67, copper util peak 56.85
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 588.8 mm (critical 76.2), split crossings 0 (critical 0), slot crossings 0, layer changes without return path **0**/0, stubs 0 (0 mm), via stubs 0, diff layer mismatch 4.4 mm

## Issues (unrouted 309, si_reference 43, congestion 9, crossing 4, pin_escape 6, detour 12, decap_loop 6, dangling_copper 79, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-283.2, 261.0, -183.2, 361.0]
- nets: GND
- detail: from=R14.2, to=C2.2, gap_mm=3.84
- blame: R14 0.5: R14.2 not connected; C2 0.5: C2.2 not connected

### UR2 unrouted · severity 1.0
- region [-198.6, 261.0, -98.6, 361.0]
- nets: GND
- detail: from=R14.2, to=C3.2, gap_mm=8.04
- blame: R14 0.5: R14.2 not connected; C3 0.5: C3.2 not connected

### UR3 unrouted · severity 1.0
- region [274.8, 16.9, 374.8, 116.9]
- nets: GND
- detail: from=C8.2, to=C4.2, gap_mm=6.5
- blame: C8 0.5: C8.2 not connected; C4 0.5: C4.2 not connected

### UR4 unrouted · severity 1.0
- region [112.4, -398.4, 212.4, -298.4]
- nets: GND
- detail: from=C24.2, to=C5.2, gap_mm=2.75
- blame: C24 0.5: C24.2 not connected; C5 0.5: C5.2 not connected

### UR5 unrouted · severity 1.0
- region [-268.5, -365.0, -168.5, -265.0]
- nets: GND
- detail: from=C1.2, to=C6.2, gap_mm=4.61
- blame: C1 0.5: C1.2 not connected; C6 0.5: C6.2 not connected

### UR6 unrouted · severity 1.0
- region [274.8, -95.3, 374.8, 4.7]
- nets: GND
- detail: from=C8.2, to=C7.2, gap_mm=2.52
- blame: C8 0.5: C8.2 not connected; C7 0.5: C7.2 not connected

### UR7 unrouted · severity 1.0
- region [274.8, -187.8, 374.8, -87.8]
- nets: GND
- detail: from=C8.2, to=C9.2, gap_mm=5.06
- blame: C8 0.5: C8.2 not connected; C9 0.5: C9.2 not connected

### UR8 unrouted · severity 1.0
- region [225.6, -164.2, 325.6, -64.2]
- nets: GND
- detail: from=C8.2, to=C10.2, gap_mm=3.2
- blame: C8 0.5: C8.2 not connected; C10 0.5: C10.2 not connected

… 464 more issues in report.json

## Proposed rules (29; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [715.7, 12.6, 1015.7, 812.6] ≥168 mil (10 nets); R2 [-984.3, 312.6, -384.3, 812.6] ≥228 mil (10 nets); R3 [-34.3, 712.6, 415.7, 812.6] ≥96 mil (8 nets); R4 [-134.3, -787.4, 165.7, -737.4] ≥96 mil (8 nets); R5 [-684.3, -487.4, -384.3, -237.4] ≥96 mil (8 nets); R6 [15.7, -187.4, 415.7, 262.6] ≥348 mil (10 nets); R7 [-384.3, -337.4, -284.3, -37.4] ≥216 mil (10 nets); R8 [-384.3, -37.4, -184.3, 212.6] ≥240 mil (10 nets); R9 [215.7, 212.6, 265.7, 462.6] ≥96 mil (8 nets)
- keepout: R10 J3:E band [-715.4, 228.8, -565.4, 503.6]; R11 U1:W band [-465.1, -324.8, -315.1, 167.3]; R12 U1:N band [-246.0, 236.4, 246.0, 386.4]; R13 U1:E band [322.9, -324.8, 472.9, 167.3]; R14 J11:S band [-650.0, 463.2, 650.0, 613.2]; R15 J12:N band [-650.0, -613.2, 650.0, -463.2]
- near (12): R16 C13→U5.1≤120, R17 C19→U5.6≤120, R18 C18→U5.1≤120, R19 C16→U2.6≤120, R20 C17→U4.8≤120, R21 C22→U6.6≤120, R22 C20→U6.2≤120, R23 C23→U6.6≤120, R24 C25→U7.6≤120, R25 C24→U7.1≤120, R26 C29→U9.7≤120, R27 C28→U9.7≤120
- diff_pair: R28 CAN_H/CAN_L, R29 USB_DP/USB_DM
