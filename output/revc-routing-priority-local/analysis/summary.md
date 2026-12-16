# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2719.2 mm, **254 vias** (197 signal, 57 plane fan-out, 0 stitching), unrouted **37**, dangling 1, detour p50/p90 1.19/2.46, copper util peak 1.84
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 118.6 mm (critical 6.8), split crossings 0 (critical 0), slot crossings 110, layer changes without return path **0**/3, stubs 0 (0 mm), via stubs 2, diff layer mismatch 10.0 mm

## Issues (unrouted 37, congestion 4, crossing 4, pin_escape 6, detour 12, si_reference 34, decap_loop 6, dangling_copper 1, plane_net_traces 1, si_diffpair 2, si_via_stub 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [373.4, -422.8, 473.4, -322.8]
- nets: LIN_PULLUP
- detail: from=D6.1, to=R27.1, gap_mm=5.45
- blame: D6 0.5: D6.1 not connected; R27 0.5: R27.1 not connected

### UR2 unrouted · severity 1.0
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR3 unrouted · severity 1.0
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

### UR4 unrouted · severity 1.0
- region [-505.1, -158.3, -405.1, -58.3]
- nets: SWCLK_TCK
- detail: from=J1.4, to=U1.77, gap_mm=14.64
- blame: J1 0.5: J1.4 not connected; U1 0.5: U1.77 not connected

### UR5 unrouted · severity 1.0
- region [-530.1, -148.5, -430.1, -48.5]
- nets: SWDIO_TMS
- detail: from=J1.2, to=U1.76, gap_mm=15.75
- blame: J1 0.5: J1.2 not connected; U1 0.5: U1.76 not connected

### UR6 unrouted · severity 1.0
- region [-817.3, 155.7, -717.3, 255.7]
- nets: USB_CC2
- detail: from=J3.B5, to=R10.1, gap_mm=5.11
- blame: J3 0.5: J3.B5 not connected; R10 0.5: R10.1 not connected

### UR7 unrouted · severity 1.0
- region [-326.6, 25.3, -226.6, 125.3]
- nets: BOOT0
- detail: from=U1.95, to=SW2.3, gap_mm=14.89
- blame: U1 0.5: U1.95 not connected; SW2 0.5: SW2.3 not connected

### UR8 unrouted · severity 1.0
- region [-243.9, 25.3, -143.9, 125.3]
- nets: BOOT0
- detail: from=U1.95, to=SW2.4, gap_mm=15.86
- blame: U1 0.5: U1.95 not connected; SW2 0.5: SW2.4 not connected

### UR9 unrouted · severity 1.0
- region [147.4, -480.5, 247.4, -380.5]
- nets: JNTRST
- detail: from=U1.91, to=J12.29, gap_mm=29.54
- blame: U1 0.5: U1.91 not connected; J12 0.5: J12.29 not connected

### UR10 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR11 unrouted · severity 1.0
- region [-468.4, 78.9, -368.4, 178.9]
- nets: MCU_CON_TX
- detail: from=R15.1, to=U1.70, gap_mm=15.09
- blame: R15 0.5: R15.1 not connected; U1 0.5: U1.70 not connected

### UR12 unrouted · severity 1.0
- region [-523.5, 71.5, -423.6, 171.6]
- nets: MCU_CON_TX
- detail: from=R15.1, to=U4.5, gap_mm=12.33
- blame: R15 0.5: R15.1 not connected; U4 0.5: U4.5 not connected

… 99 more issues in report.json

## Proposed rules (25; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-884.3, -537.4, 465.7, 612.6] ≥1152 mil (10 nets); R3 [365.7, -287.4, 615.7, 62.6] ≥144 mil (10 nets); R4 [465.7, 262.6, 715.7, 562.6] ≥96 mil (8 nets); R5 [-84.3, -737.4, 65.7, -587.4] ≥60 mil (5 nets)
- keepout: R6 J3:E band [-699.8, 228.8, -549.8, 503.6]; R7 U1:W band [-478.8, -324.8, -328.8, 167.3]; R8 U1:N band [-246.0, 250.1, 246.0, 400.1]; R9 U1:E band [328.8, -324.8, 478.8, 167.3]; R10 J11:S band [-650.0, 437.8, 650.0, 587.8]; R11 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R12 C13→U5.1≤120, R13 C19→U5.6≤120, R14 C18→U5.1≤120, R15 C16→U2.6≤120, R16 C17→U4.8≤120, R17 C22→U6.6≤120, R18 C20→U6.2≤120, R19 C23→U6.6≤120, R20 C25→U7.6≤120, R21 C24→U7.1≤120, R22 C29→U9.7≤120, R23 C28→U9.7≤120
- diff_pair: R24 CAN_H/CAN_L, R25 USB_DP/USB_DM
