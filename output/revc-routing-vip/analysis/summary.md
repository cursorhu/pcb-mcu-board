# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.6 mm, RUDY peak 1.78 / overflow 21.78
- routing: 2813.8 mm, **232 vias** (165 signal, 67 plane fan-out, 0 stitching), unrouted **4**, dangling 0, detour p50/p90 1.32/2.18, copper util peak 1.99
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 142.5 mm (critical 7.7), split crossings 0 (critical 0), slot crossings 138, layer changes without return path **1**/6, stubs 0 (0 mm), via stubs 5, diff layer mismatch 9.8 mm

## Issues (unrouted 4, congestion 3, crossing 4, pin_escape 6, detour 12, decap_loop 6, si_return_path 1, si_reference 39, si_diffpair 2, si_via_stub 3, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-736.1, 375.2, -636.1, 475.2]
- nets: VBUS_USB
- detail: from=J3.A4B9, to=U3.5, gap_mm=2.69
- blame: J3 0.5: J3.A4B9 not connected; U3 0.5: U3.5 not connected

### UR2 unrouted · severity 1.0
- region [352.6, 251.8, 452.6, 351.8]
- nets: GPIO_PE10
- detail: from=U1.41, to=J11.6, gap_mm=17.06
- blame: U1 0.5: U1.41 not connected; J11 0.5: J11.6 not connected

### UR3 unrouted · severity 1.0
- region [352.6, -450.2, 452.6, -350.2]
- nets: GPIO_PB1
- detail: from=U1.33, to=J12.26, gap_mm=12.36
- blame: U1 0.5: U1.33 not connected; J12 0.5: J12.26 not connected

### UR4 unrouted · severity 1.0
- region [-30.3, -553.5, 69.7, -453.6]
- nets: GPIO_PC0
- detail: from=U1.15, to=J12.16, gap_mm=6.16
- blame: U1 0.5: U1.15 not connected; J12 0.5: J12.16 not connected

### CG1 congestion · severity 1.0
- region [-734.3, -587.4, 515.7, 612.6]
- nets: +3V3, GND, +5V_SYS, NRST, USB_ACTIVE, BOOT0, GPIO_PD7, SWCLK_TCK …
- detail: source=routed, peak_util=1.99, mean_util=0.95, cells=199, overflow=69.79, nets_through=108, vias_in_region=174
- blame: U1 (fixed) 0.212: body covers 30% of region; nets through region: +3V3, GND, NRST, BOOT0…; J1 (fixed) 0.052: body covers 5% of region; nets through region: +3V3, GND, NRST, SWCLK_TCK; U8 (fixed) 0.036: body covers 2% of region; nets through region: +3V3, GND, +5V_SYS, CAN_RX; J11 (fixed) 0.036: body covers 4% of region; nets through region: +3V3, GND, GPIO_PD7; U2 (fixed) 0.03: body covers 4% of region; nets through region: GND, USB_ACTIVE, VBUS_USB

### XB1 crossing · severity 1.0
- region [-700.0, -157.5, 600.0, 723.2]
- nets: GPIO_PA12, GPIO_PB10, GPIO_PB11, GPIO_PB14, GPIO_PB15, GPIO_PB2, GPIO_PC10, GPIO_PC11 …
- detail: twisted_pairs=22, bundle=['J11', 'U1']
- blame: J11 0.5: pin order vs U1: 22 twisted air-wire pairs; U1 0.5: pin order vs J11: 22 twisted air-wire pairs

### XB2 crossing · severity 1.0
- region [-400.0, -723.2, 700.0, -137.8]
- nets: GPIO_PA0, GPIO_PA1, GPIO_PA2, GPIO_PA3, GPIO_PB0, GPIO_PB1, GPIO_PC14, GPIO_PC15 …
- detail: twisted_pairs=18, bundle=['J12', 'U1']
- blame: J12 0.5: pin order vs U1: 18 twisted air-wire pairs; U1 0.5: pin order vs J12: 18 twisted air-wire pairs

### PE1 pin_escape · severity 1.0
- region [-246.0, 250.1, 246.0, 400.1]
- detail: part=U1, side=N, pins=25, signal_escapes=23, plane_pins=2, blocked_frac=0.42, pressure=0.97
- blame: SW1 (fixed) 1.0: unrelated part inside U1 N escape band

### PE2 pin_escape · severity 1.0
- region [328.8, -324.8, 478.8, 167.3]
- detail: part=U1, side=E, pins=25, signal_escapes=23, plane_pins=2, blocked_frac=0.64, pressure=1.57
- blame: C29 (fixed) 0.333: unrelated part inside U1 E escape band; JP3 (fixed) 0.333: unrelated part inside U1 E escape band; R27 (fixed) 0.333: unrelated part inside U1 E escape band

### PE3 pin_escape · severity 1.0
- region [-650.0, 437.8, 650.0, 587.8]
- detail: part=J11, side=S, pins=13, signal_escapes=13, plane_pins=0, blocked_frac=0.76, pressure=0.5
- blame: U2 (fixed) 0.167: unrelated part inside J11 S escape band; U3 (fixed) 0.167: unrelated part inside J11 S escape band; D7 (fixed) 0.167: unrelated part inside J11 S escape band; SW1 (fixed) 0.167: unrelated part inside J11 S escape band; SW2 (fixed) 0.167: unrelated part inside J11 S escape band

### DT1 detour · severity 0.7
- region [-679.9, -492.1, -364.3, 334.6]
- nets: USB_ACTIVE
- detail: source=routed, routed_mm=71.3, ideal_mm=22.5, ratio=3.17
- blame: JP1 0.333: endpoint of USB_ACTIVE; R14 0.333: endpoint of USB_ACTIVE; U2 0.333: endpoint of USB_ACTIVE

### DT2 detour · severity 0.7
- region [118.1, -110.0, 506.5, 226.4]
- nets: LIN_EN
- detail: source=routed, routed_mm=51.9, ideal_mm=13.2, ratio=3.93
- blame: R25 0.333: endpoint of LIN_EN; U1 0.333: endpoint of LIN_EN; U9 0.333: endpoint of LIN_EN

… 70 more issues in report.json

## Proposed rules (23; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-734.3, -587.4, 515.7, 612.6] ≥1296 mil (10 nets); R2 [-884.3, 62.6, -684.3, 212.6] ≥108 mil (9 nets); R3 [615.7, 262.6, 765.7, 462.6] ≥96 mil (8 nets)
- keepout: R4 J3:E band [-699.8, 228.8, -549.8, 503.6]; R5 U1:W band [-478.8, -324.8, -328.8, 167.3]; R6 U1:N band [-246.0, 250.1, 246.0, 400.1]; R7 U1:E band [328.8, -324.8, 478.8, 167.3]; R8 J11:S band [-650.0, 437.8, 650.0, 587.8]; R9 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R10 C13→U5.1≤120, R11 C19→U5.6≤120, R12 C18→U5.1≤120, R13 C16→U2.6≤120, R14 C17→U4.8≤120, R15 C22→U6.6≤120, R16 C20→U6.2≤120, R17 C23→U6.6≤120, R18 C25→U7.6≤120, R19 C24→U7.1≤120, R20 C29→U9.7≤120, R21 C28→U9.7≤120
- diff_pair: R22 CAN_H/CAN_L, R23 USB_DP/USB_DM
