# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.53 / overflow 12.89
- global route (estimate): 2427.0 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 254.2 mm, **47 vias** (20 signal, 27 plane fan-out, 0 stitching), unrouted **226**, dangling 0, detour p50/p90 0.37/1.66, copper util peak 1.31
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 0.8 mm (critical 0.0), split crossings 0 (critical 0), slot crossings 1, layer changes without return path **1**/3, stubs 0 (0 mm), via stubs 0, diff layer mismatch 4.0 mm

## Issues (unrouted 226, crossing 4, pin_escape 6, congestion 8, detour 1, decap_loop 6, si_return_path 1, si_diffpair 2, si_reference 1, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-188.8, -35.2, -88.8, 64.8]
- nets: GND
- detail: from=U6.1, to=U6.9, gap_mm=1.21
- blame: U6 0.5: U6.1 not connected; U6 0.5: U6.9 not connected

### UR2 unrouted · severity 1.0
- region [-390.6, -442.7, -290.6, -342.7]
- nets: GND
- detail: from=C1.2, to=C12.2, gap_mm=3.41
- blame: C1 0.5: C1.2 not connected; C12 0.5: C12.2 not connected

### UR3 unrouted · severity 1.0
- region [-843.2, 114.9, -743.2, 214.9]
- nets: GND
- detail: from=J3.1, to=C13.2, gap_mm=2.47
- blame: J3 0.5: J3.1 not connected; C13 0.5: C13.2 not connected

### UR4 unrouted · severity 1.0
- region [-524.5, 313.1, -424.5, 413.1]
- nets: GND
- detail: from=U2.3, to=C14.2, gap_mm=1.53
- blame: U2 0.5: U2.3 not connected; C14 0.5: C14.2 not connected

### UR5 unrouted · severity 1.0
- region [-191.7, 211.8, -91.7, 311.8]
- nets: GND
- detail: from=C2.2, to=C17.2, gap_mm=1.64
- blame: C2 0.5: C2.2 not connected; C17 0.5: C17.2 not connected

### UR6 unrouted · severity 1.0
- region [-644.5, 117.3, -544.5, 217.3]
- nets: GND
- detail: from=C16.2, to=C18.2, gap_mm=0.98
- blame: C16 0.5: C16.2 not connected; C18 0.5: C18.2 not connected

… 251 more issues in report.json

## Proposed rules (26; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-284.3, 12.6, -184.3, 212.6] ≥72 mil (6 nets); R2 [-684.3, 262.6, -584.3, 462.6] ≥48 mil (4 nets); R3 [215.7, -237.4, 265.7, -137.4] ≥48 mil (4 nets); R4 [-584.3, -337.4, -234.3, 212.6] ≥444 mil (10 nets); R5 [115.7, -87.4, 465.7, 312.6] ≥372 mil (10 nets); R6 [-234.3, -637.4, 15.7, -337.4] ≥168 mil (10 nets)
- keepout: R7 J3:E band [-699.8, 228.8, -549.8, 503.6]; R8 U1:W band [-478.8, -324.8, -328.8, 167.3]; R9 U1:N band [-246.0, 250.1, 246.0, 400.1]; R10 U1:E band [328.8, -324.8, 478.8, 167.3]; R11 J11:S band [-650.0, 437.8, 650.0, 587.8]; R12 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R13 C13→U5.1≤120, R14 C19→U5.6≤120, R15 C18→U5.1≤120, R16 C16→U2.6≤120, R17 C17→U4.8≤120, R18 C22→U6.6≤120, R19 C20→U6.2≤120, R20 C23→U6.6≤120, R21 C25→U7.6≤120, R22 C24→U7.1≤120, R23 C29→U9.7≤120, R24 C28→U9.7≤120
- diff_pair: R25 CAN_H/CAN_L, R26 USB_DP/USB_DM
