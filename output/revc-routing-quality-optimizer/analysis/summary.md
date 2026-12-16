# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2704.7 mm, **207 vias** (150 signal, 57 plane fan-out, 0 stitching), unrouted **12**, dangling 0, detour p50/p90 1.4/2.19, copper util peak 2.1
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 110.6 mm (critical 6.7), split crossings 0 (critical 0), slot crossings 112, layer changes without return path **1**/4, stubs 0 (0 mm), via stubs 6, diff layer mismatch 9.8 mm

## Issues (unrouted 12, congestion 2, crossing 4, pin_escape 6, detour 12, si_reference 33, decap_loop 6, si_return_path 1, si_via_stub 2, plane_net_traces 1, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-427.1, 256.1, -327.1, 356.1]
- nets: USB_ACTIVE
- detail: from=U2.11, to=R14.1, gap_mm=1.59
- blame: U2 0.5: U2.11 not connected; R14 0.5: R14.1 not connected

### UR2 unrouted · severity 1.0
- region [-523.5, 71.5, -423.6, 171.6]
- nets: MCU_CON_TX
- detail: from=U4.5, to=R15.1, gap_mm=12.33
- blame: U4 0.5: U4.5 not connected; R15 0.5: R15.1 not connected

### UR3 unrouted · severity 1.0
- region [-379.8, 33.7, -279.8, 133.7]
- nets: SYS_FAULT_N
- detail: from=R18.1, to=U1.61, gap_mm=20.11
- blame: R18 0.5: R18.1 not connected; U1 0.5: U1.61 not connected

### UR4 unrouted · severity 1.0
- region [-741.0, -72.7, -641.0, 27.4]
- nets: SYS_FAULT_N
- detail: from=R18.1, to=U5.4, gap_mm=1.9
- blame: R18 0.5: R18.1 not connected; U5 0.5: U5.4 not connected

### UR5 unrouted · severity 1.0
- region [-257.0, -77.6, -157.0, 22.4]
- nets: SPI_SCK
- detail: from=R28.2, to=J13.1, gap_mm=36.08
- blame: R28 0.5: R28.2 not connected; J13 0.5: J13.1 not connected

### UR6 unrouted · severity 1.0
- region [324.0, -109.0, 424.0, -9.0]
- nets: SPI_MOSI_MCU
- detail: from=R29.1, to=U1.29, gap_mm=10.59
- blame: R29 0.5: R29.1 not connected; U1 0.5: U1.29 not connected

### UR7 unrouted · severity 1.0
- region [-502.6, 291.2, -402.6, 391.2]
- nets: GPIO_PC12
- detail: from=U1.81, to=J11.28, gap_mm=16.17
- blame: U1 0.5: U1.81 not connected; J11 0.5: J11.28 not connected

### UR8 unrouted · severity 1.0
- region [-552.5, 351.0, -452.6, 451.0]
- nets: GPIO_PC11
- detail: from=U1.80, to=J11.29, gap_mm=19.2
- blame: U1 0.5: U1.80 not connected; J11 0.5: J11.29 not connected

### UR9 unrouted · severity 1.0
- region [-252.8, 156.2, -152.8, 256.2]
- nets: MCU_CON_RX
- detail: from=U1.71, to=U4.6, gap_mm=2.52
- blame: U1 0.5: U1.71 not connected; U4 0.5: U4.6 not connected

### UR10 unrouted · severity 1.0
- region [352.6, 251.8, 452.6, 351.8]
- nets: GPIO_PE10
- detail: from=U1.41, to=J11.6, gap_mm=17.06
- blame: U1 0.5: U1.41 not connected; J11 0.5: J11.6 not connected

### UR11 unrouted · severity 1.0
- region [202.6, 182.9, 302.6, 282.9]
- nets: GPIO_PB2
- detail: from=U1.34, to=J11.12, gap_mm=20.01
- blame: U1 0.5: U1.34 not connected; J11 0.5: J11.12 not connected

### UR12 unrouted · severity 1.0
- region [402.6, -469.9, 502.6, -369.9]
- nets: GPIO_PC5
- detail: from=U1.31, to=J12.28, gap_mm=12.76
- blame: U1 0.5: U1.31 not connected; J12 0.5: J12.28 not connected

… 71 more issues in report.json

## Proposed rules (23; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-734.3, -537.4, 465.7, 562.6] ≥816 mil (10 nets); R3 [365.7, -287.4, 615.7, -87.4] ≥108 mil (9 nets)
- keepout: R4 J3:E band [-699.8, 228.8, -549.8, 503.6]; R5 U1:W band [-478.8, -324.8, -328.8, 167.3]; R6 U1:N band [-246.0, 250.1, 246.0, 400.1]; R7 U1:E band [328.8, -324.8, 478.8, 167.3]; R8 J11:S band [-650.0, 437.8, 650.0, 587.8]; R9 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R10 C13→U5.1≤120, R11 C19→U5.6≤120, R12 C18→U5.1≤120, R13 C16→U2.6≤120, R14 C17→U4.8≤120, R15 C22→U6.6≤120, R16 C20→U6.2≤120, R17 C23→U6.6≤120, R18 C25→U7.6≤120, R19 C24→U7.1≤120, R20 C29→U9.7≤120, R21 C28→U9.7≤120
- diff_pair: R22 CAN_H/CAN_L, R23 USB_DP/USB_DM
