# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2976.6 mm, **315 vias** (254 signal, 61 plane fan-out, 0 stitching), unrouted **34**, dangling 6, detour p50/p90 1.43/2.62, copper util peak 2.25
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 174.1 mm (critical 19.0), split crossings 0 (critical 0), slot crossings 119, layer changes without return path **1**/8, stubs 0 (0 mm), via stubs 4, diff layer mismatch 9.6 mm

## Issues (unrouted 34, si_reference 52, congestion 2, crossing 4, pin_escape 6, detour 12, decap_loop 6, si_return_path 1, dangling_copper 6, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR2 unrouted · severity 1.0
- region [-505.1, -158.3, -405.1, -58.3]
- nets: SWCLK_TCK
- detail: from=J1.4, to=U1.77, gap_mm=14.64
- blame: J1 0.5: J1.4 not connected; U1 0.5: U1.77 not connected

### UR3 unrouted · severity 1.0
- region [-572.1, -128.8, -472.1, -28.8]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=R14.1, gap_mm=22.48
- blame: JP1 0.5: JP1.1 not connected; R14 0.5: R14.1 not connected

### UR4 unrouted · severity 1.0
- region [-584.9, -157.2, -484.9, -57.2]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=U2.11, gap_mm=20.89
- blame: JP1 0.5: JP1.1 not connected; U2 0.5: U2.11 not connected

### UR5 unrouted · severity 1.0
- region [-395.5, 25.3, -295.5, 125.3]
- nets: BOOT0
- detail: from=SW2.3, to=R5.1, gap_mm=15.63
- blame: SW2 0.5: SW2.3 not connected; R5 0.5: R5.1 not connected

### UR6 unrouted · severity 1.0
- region [-326.6, 25.3, -226.6, 125.3]
- nets: BOOT0
- detail: from=SW2.3, to=U1.95, gap_mm=14.89
- blame: SW2 0.5: SW2.3 not connected; U1 0.5: U1.95 not connected

### UR7 unrouted · severity 1.0
- region [-622.9, -54.0, -522.9, 46.0]
- nets: SYS_ILIM
- detail: from=R17.1, to=U5.5, gap_mm=6.26
- blame: R17 0.5: R17.1 not connected; U5 0.5: U5.5 not connected

### UR8 unrouted · severity 1.0
- region [173.4, -399.4, 273.4, -299.4]
- nets: DUT_ILIM
- detail: from=R20.1, to=U7.5, gap_mm=6.35
- blame: R20 0.5: R20.1 not connected; U7 0.5: U7.5 not connected

### UR9 unrouted · severity 1.0
- region [131.1, -128.8, 231.1, -28.8]
- nets: DUT_FAULT_N
- detail: from=R22.1, to=U1.60, gap_mm=16.7
- blame: R22 0.5: R22.1 not connected; U1 0.5: U1.60 not connected

### UR10 unrouted · severity 1.0
- region [202.0, -336.5, 302.0, -236.5]
- nets: DUT_FAULT_N
- detail: from=R22.1, to=U7.4, gap_mm=5.59
- blame: R22 0.5: R22.1 not connected; U7 0.5: U7.4 not connected

### UR11 unrouted · severity 1.0
- region [181.2, 53.4, 281.2, 153.4]
- nets: LIN_EN
- detail: from=R25.1, to=U1.57, gap_mm=8.49
- blame: R25 0.5: R25.1 not connected; U1 0.5: U1.57 not connected

### UR12 unrouted · severity 1.0
- region [200.9, 87.8, 300.9, 187.8]
- nets: LIN_TX
- detail: from=R26.1, to=U1.55, gap_mm=6.54
- blame: R26 0.5: R26.1 not connected; U1 0.5: U1.55 not connected

… 119 more issues in report.json

## Proposed rules (23; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-884.3, -587.4, 715.7, 662.6] ≥996 mil (10 nets); R3 [765.7, 212.6, 915.7, 412.6] ≥84 mil (7 nets)
- keepout: R4 J3:E band [-699.8, 228.8, -549.8, 503.6]; R5 U1:W band [-478.8, -324.8, -328.8, 167.3]; R6 U1:N band [-246.0, 250.1, 246.0, 400.1]; R7 U1:E band [328.8, -324.8, 478.8, 167.3]; R8 J11:S band [-650.0, 437.8, 650.0, 587.8]; R9 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R10 C13→U5.1≤120, R11 C19→U5.6≤120, R12 C18→U5.1≤120, R13 C16→U2.6≤120, R14 C17→U4.8≤120, R15 C22→U6.6≤120, R16 C20→U6.2≤120, R17 C23→U6.6≤120, R18 C25→U7.6≤120, R19 C24→U7.1≤120, R20 C29→U9.7≤120, R21 C28→U9.7≤120
- diff_pair: R22 CAN_H/CAN_L, R23 USB_DP/USB_DM
