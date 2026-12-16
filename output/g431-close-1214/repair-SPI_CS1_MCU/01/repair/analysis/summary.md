# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **750**, MST 1833.2 mm, RUDY peak 2.08 / overflow 33.73
- global route (estimate): 2338.1 mm, **71 signal vias** (+76 plane fan-out), overflow **0.15** on 2 edges / 0 via cells, pin-access overflow 0.29, failed 0, util peak 1.05
- routing: 2859.4 mm, **207 vias** (173 signal, 34 plane fan-out, 0 stitching), unrouted **42**, dangling 1, detour p50/p90 1.25/2.17, copper util peak 2.41
- decaps: 12/28 beyond limit, median 2.29 mm, max 8.36 mm · crystal max 6.49 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 151.6 mm (critical 12.4), split crossings 0 (critical 0), slot crossings 133, layer changes without return path **8**/9, stubs 0 (0 mm), via stubs 5, diff layer mismatch 12.2 mm

## Issues (unrouted 42, congestion 5, crossing 3, pin_escape 7, detour 12, si_reference 39, decap_loop 5, si_return_path 5, crystal 1, plane_net_traces 1, dangling_copper 1, si_diffpair 2, si_via_stub 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-359.9, -482.1, -259.9, -382.1]
- nets: GND
- detail: from=R5.2, to=C12.2, gap_mm=3.39
- blame: R5 0.5: R5.2 not connected; C12 0.5: C12.2 not connected

### UR2 unrouted · severity 1.0
- region [-659.2, -42.1, -559.2, 57.9]
- nets: GND
- detail: from=U5.2, to=C13.2, gap_mm=4.26
- blame: U5 0.5: U5.2 not connected; C13 0.5: C13.2 not connected

### UR3 unrouted · severity 1.0
- region [-616.0, -4.7, -516.0, 95.3]
- nets: GND
- detail: from=U5.2, to=C14.2, gap_mm=1.48
- blame: U5 0.5: U5.2 not connected; C14 0.5: C14.2 not connected

### UR4 unrouted · severity 1.0
- region [-603.1, -69.6, -503.1, 30.4]
- nets: GND
- detail: from=R16.2, to=C19.2, gap_mm=3.27
- blame: R16 0.5: R16.2 not connected; C19 0.5: C19.2 not connected

### UR5 unrouted · severity 1.0
- region [-266.4, -353.1, -166.4, -253.1]
- nets: GND
- detail: from=R5.2, to=C24.2, gap_mm=5.8
- blame: R5 0.5: R5.2 not connected; C24 0.5: C24.2 not connected

### UR6 unrouted · severity 1.0
- region [-260.6, -475.2, -160.6, -375.2]
- nets: GND
- detail: from=R5.2, to=C25.2, gap_mm=1.89
- blame: R5 0.5: R5.2 not connected; C25 0.5: C25.2 not connected

### UR7 unrouted · severity 1.0
- region [-492.1, -131.6, -392.1, -31.6]
- nets: GND
- detail: from=C18.2, to=J1.9, gap_mm=5.22
- blame: C18 0.5: C18.2 not connected; J1 0.5: J1.9 not connected

### UR8 unrouted · severity 1.0
- region [-542.1, -131.6, -442.1, -31.6]
- nets: GND
- detail: from=C18.2, to=J1.5, gap_mm=5.18
- blame: C18 0.5: C18.2 not connected; J1 0.5: J1.5 not connected

### UR9 unrouted · severity 1.0
- region [-588.8, -125.6, -488.8, -25.6]
- nets: GND
- detail: from=R16.2, to=J1.3, gap_mm=5.52
- blame: R16 0.5: R16.2 not connected; J1 0.5: J1.3 not connected

### UR10 unrouted · severity 1.0
- region [-463.4, 62.2, -363.4, 162.2]
- nets: GND
- detail: from=C23.2, to=R12.2, gap_mm=2.04
- blame: C23 0.5: C23.2 not connected; R12 0.5: R12.2 not connected

### UR11 unrouted · severity 1.0
- region [-349.1, 142.9, -249.1, 242.9]
- nets: GND
- detail: from=U6.5, to=R15.2, gap_mm=0.36
- blame: U6 0.5: U6.5 not connected; R15 0.5: R15.2 not connected

### UR12 unrouted · severity 1.0
- region [-388.2, -156.2, -288.2, -56.2]
- nets: GND
- detail: from=C2.2, to=R17.2, gap_mm=5.75
- blame: C2 0.5: C2.2 not connected; R17 0.5: R17.2 not connected

… 115 more issues in report.json

## Proposed rules (49; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-694.9, -467.7, 455.1, 582.3] ≥1128 mil (10 nets); R3 [405.1, 482.3, 505.1, 582.3] ≥84 mil (7 nets); R4 [-544.9, -617.7, -344.9, -367.7] ≥156 mil (10 nets); R5 [555.1, 82.3, 755.1, 332.3] ≥120 mil (10 nets)
- keepout: R6 J3:E band [-676.2, 201.1, -526.2, 476.1]; R7 U2:S band [-440.9, 108.9, -303.2, 258.9]; R8 J11:S band [-650.0, 416.6, 650.0, 566.6]; R9 J12:N band [-650.0, -566.6, 650.0, -416.6]; R10 U1:W band [-553.7, -263.8, -403.7, 171.2]; R11 U1:N band [-224.4, 364.3, 224.4, 514.3]; R12 U1:E band [403.7, -263.8, 553.7, 171.2]
- near (35): R13 C5→U1.24≤120, R14 C13→U5.1≤120, R15 C19→U5.6≤120, R16 C18→U5.1≤120, R17 C14→U2.7≤120, R18 C16→U2.6≤120, R19 C15→U2.6≤120, R20 C22→U6.6≤120, R21 C20→U6.2≤120, R22 C23→U6.6≤120, R23 C29→U9.7≤120, R24 C28→U9.7≤120, R25 Y1→U1.6≤250, R26 C1→Y1.*≤150, R27 C1→Y1.*≤150, R28 C11→Y1.*≤150, R29 C11→Y1.*≤150, R30 C17→Y1.*≤150, R31 C17→Y1.*≤150, R32 C2→Y1.*≤150 …
- diff_pair: R48 CAN_H/CAN_L, R49 USB_DP/USB_DM
