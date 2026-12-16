# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2746.8 mm, **238 vias** (177 signal, 61 plane fan-out, 0 stitching), unrouted **33**, dangling 1, detour p50/p90 1.35/2.45, copper util peak 2.13
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 139.7 mm (critical 43.9), split crossings 0 (critical 0), slot crossings 88, layer changes without return path **4**/9, stubs 0 (0 mm), via stubs 7, diff layer mismatch 9.6 mm

## Issues (unrouted 33, si_reference 37, congestion 6, crossing 4, pin_escape 6, detour 12, si_return_path 3, decap_loop 6, dangling_copper 1, si_via_stub 3, plane_net_traces 1, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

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
- region [643.5, 85.9, 743.5, 185.9]
- nets: CAN_TERM
- detail: from=JP2.1, to=R24.2, gap_mm=4.48
- blame: JP2 0.5: JP2.1 not connected; R24 0.5: R24.2 not connected

### UR6 unrouted · severity 1.0
- region [147.4, -480.5, 247.4, -380.5]
- nets: JNTRST
- detail: from=U1.91, to=J12.29, gap_mm=29.54
- blame: U1 0.5: U1.91 not connected; J12 0.5: J12.29 not connected

### UR7 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR8 unrouted · severity 1.0
- region [181.2, 53.4, 281.2, 153.4]
- nets: LIN_EN
- detail: from=R25.1, to=U1.57, gap_mm=8.49
- blame: R25 0.5: R25.1 not connected; U1 0.5: U1.57 not connected

### UR9 unrouted · severity 1.0
- region [425.4, -80.4, 525.5, 19.6]
- nets: LIN_TX
- detail: from=R26.1, to=U9.4, gap_mm=7.79
- blame: R26 0.5: R26.1 not connected; U9 0.5: U9.4 not connected

### UR10 unrouted · severity 1.0
- region [-168.4, -127.6, -68.4, -27.6]
- nets: SPI_MISO
- detail: from=R30.2, to=J13.3, gap_mm=40.53
- blame: R30 0.5: R30.2 not connected; J13 0.5: J13.3 not connected

### UR11 unrouted · severity 1.0
- region [412.5, -222.2, 512.5, -122.2]
- nets: SPI_MISO_MCU
- detail: from=R30.1, to=U1.28, gap_mm=9.57
- blame: R30 0.5: R30.1 not connected; U1 0.5: U1.28 not connected

### UR12 unrouted · severity 1.0
- region [-34.8, -358.9, 65.2, -258.9]
- nets: SPI_CS0
- detail: from=R31.2, to=J13.4, gap_mm=43.72
- blame: R31 0.5: R31.2 not connected; J13 0.5: J13.4 not connected

… 104 more issues in report.json

## Proposed rules (27; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-484.3, -487.4, 815.7, 162.6] ≥708 mil (10 nets); R3 [-734.3, -87.4, -84.3, 512.6] ≥396 mil (10 nets); R4 [-934.3, -187.4, -484.3, 212.6] ≥180 mil (10 nets); R5 [165.7, -637.4, 465.7, -387.4] ≥180 mil (10 nets); R6 [65.7, 212.6, 315.7, 512.6] ≥180 mil (10 nets); R7 [-234.3, -637.4, 15.7, -337.4] ≥168 mil (10 nets)
- keepout: R8 J3:E band [-699.8, 228.8, -549.8, 503.6]; R9 U1:W band [-478.8, -324.8, -328.8, 167.3]; R10 U1:N band [-246.0, 250.1, 246.0, 400.1]; R11 U1:E band [328.8, -324.8, 478.8, 167.3]; R12 J11:S band [-650.0, 437.8, 650.0, 587.8]; R13 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R14 C13→U5.1≤120, R15 C19→U5.6≤120, R16 C18→U5.1≤120, R17 C16→U2.6≤120, R18 C17→U4.8≤120, R19 C22→U6.6≤120, R20 C20→U6.2≤120, R21 C23→U6.6≤120, R22 C25→U7.6≤120, R23 C24→U7.1≤120, R24 C29→U9.7≤120, R25 C28→U9.7≤120
- diff_pair: R26 CAN_H/CAN_L, R27 USB_DP/USB_DM
