# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 104 parts, 126 routed nets, air-wire crossings **623**, MST 2830.6 mm, RUDY peak 1.77 / overflow 15.54
- global route (estimate): 3699.5 mm, **37 signal vias** (+74 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- routing: 3929.1 mm, **257 vias** (186 signal, 71 plane fan-out, 0 stitching), unrouted **16**, dangling 0, detour p50/p90 1.23/1.65, copper util peak 1.61
- decaps: 13/28 beyond limit, median 2.88 mm, max 8.16 mm · crystal max 8.65 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 0.0 mm (critical 0.0), split crossings 0 (critical 0), slot crossings 0, layer changes without return path **4**/8, stubs 0 (0 mm), via stubs 0, diff layer mismatch 8.5 mm

## Issues (unrouted 16, crossing 5, congestion 8, detour 7, crystal 1, pin_escape 5, decap_loop 7, si_return_path 4, plane_net_traces 1, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-581.5, -366.0, -481.5, -266.0]
- nets: +3V3
- detail: from=R37.1, to=C1.1, gap_mm=4.45
- blame: R37 0.5: R37.1 not connected; C1 0.5: C1.1 not connected

### UR2 unrouted · severity 1.0
- region [-469.3, 351.6, -369.3, 451.6]
- nets: +3V3
- detail: from=C17.1, to=C2.1, gap_mm=9.26
- blame: C17 0.5: C17.1 not connected; C2 0.5: C2.1 not connected

### UR3 unrouted · severity 1.0
- region [-84.3, 361.4, 15.6, 461.4]
- nets: +3V3
- detail: from=R8.1, to=C3.1, gap_mm=8.73
- blame: R8 0.5: R8.1 not connected; C3 0.5: C3.1 not connected

### UR4 unrouted · severity 1.0
- region [32.7, -676.9, 132.7, -576.9]
- nets: +3V3
- detail: from=R4.1, to=C5.1, gap_mm=6.3
- blame: R4 0.5: R4.1 not connected; C5 0.5: C5.1 not connected

### UR5 unrouted · severity 1.0
- region [-369.9, -483.1, -269.9, -383.1]
- nets: +3V3
- detail: from=C6.1, to=U1.100, gap_mm=5.16
- blame: C6 0.5: C6.1 not connected; U1 0.5: U1.100 not connected

### UR6 unrouted · severity 1.0
- region [-469.3, 319.1, -369.3, 419.1]
- nets: +3V3
- detail: from=C17.1, to=U1.75, gap_mm=10.66
- blame: C17 0.5: C17.1 not connected; U1 0.5: U1.75 not connected

### UR7 unrouted · severity 1.0
- region [48.5, 92.7, 148.4, 192.7]
- nets: +3V3
- detail: from=C4.1, to=U1.64, gap_mm=10.25
- blame: C4 0.5: C4.1 not connected; U1 0.5: U1.64 not connected

### UR8 unrouted · severity 1.0
- region [210.9, 48.4, 310.9, 148.4]
- nets: +3V3
- detail: from=C4.1, to=U1.49, gap_mm=1.75
- blame: C4 0.5: C4.1 not connected; U1 0.5: U1.49 not connected

### UR9 unrouted · severity 1.0
- region [32.7, -630.6, 132.7, -530.6]
- nets: +3V3
- detail: from=R4.1, to=U1.24, gap_mm=8.47
- blame: R4 0.5: R4.1 not connected; U1 0.5: U1.24 not connected

### UR10 unrouted · severity 1.0
- region [-286.2, -517.5, -186.2, -417.5]
- nets: +3V3
- detail: from=C6.1, to=U1.6, gap_mm=2.46
- blame: C6 0.5: C6.1 not connected; U1 0.5: U1.6 not connected

### UR11 unrouted · severity 1.0
- region [-673.0, 1014.0, -573.0, 1114.0]
- nets: +3V3
- detail: from=L1.2, to=U6.6, gap_mm=4.48
- blame: L1 0.5: L1.2 not connected; U6 0.5: U6.6 not connected

### UR12 unrouted · severity 1.0
- region [69.8, -766.6, 169.8, -666.6]
- nets: +3V3
- detail: from=R4.1, to=J13.2, gap_mm=4.81
- blame: R4 0.5: R4.1 not connected; J13 0.5: J13.2 not connected

### UR13 unrouted · severity 1.0
- region [-1341.3, 350.5, -1241.3, 450.5]
- nets: VBUS_USB
- detail: from=C14.1, to=R11.1, gap_mm=7.25
- blame: C14 0.5: C14.1 not connected; R11 0.5: R11.1 not connected

### UR14 unrouted · severity 1.0
- region [-1443.7, 444.1, -1343.7, 544.1]
- nets: VBUS_USB
- detail: from=C14.1, to=U2.7, gap_mm=4.38
- blame: C14 0.5: C14.1 not connected; U2 0.5: U2.7 not connected

### UR15 unrouted · severity 1.0
- region [-728.2, 1023.8, -628.2, 1123.8]
- nets: BUCK_SW
- detail: from=L1.1, to=U6.7, gap_mm=1.65
- blame: L1 0.5: L1.1 not connected; U6 0.5: U6.7 not connected

### UR16 unrouted · severity 1.0
- region [-405.8, -27.1, -305.8, 72.9]
- nets: GPIO_PE10
- detail: from=U1.41, to=J11.11, gap_mm=29.87
- blame: U1 0.5: U1.41 not connected; J11 0.5: J11.11 not connected

### XB1 crossing · severity 1.0
- region [-1288.0, -745.0, -118.1, 59.1]
- nets: GPIO_PB9, GPIO_PC10, GPIO_PC11, GPIO_PC12, GPIO_PC13, GPIO_PC14, GPIO_PC15, GPIO_PD2 …
- detail: twisted_pairs=56, bundle=['J12', 'U1']
- blame: J12 0.5: pin order vs U1: 56 twisted air-wire pairs; U1 0.5: pin order vs J12: 56 twisted air-wire pairs

### XB2 crossing · severity 1.0
- region [-1338.0, -255.9, 226.4, 205.0]
- nets: GPIO_PB0, GPIO_PB1, GPIO_PB10, GPIO_PB11, GPIO_PB14, GPIO_PB2, GPIO_PC5, GPIO_PE10 …
- detail: twisted_pairs=24, bundle=['J11', 'U1']
- blame: J11 0.5: pin order vs U1: 24 twisted air-wire pairs; U1 0.5: pin order vs J11: 24 twisted air-wire pairs

### XB3 crossing · severity 1.0
- region [-275.6, -795.0, 1112.0, 187.0]
- nets: GPIO_PA0, GPIO_PA1, GPIO_PA11, GPIO_PA12, GPIO_PA2, GPIO_PB12, GPIO_PB13, GPIO_PC0 …
- detail: twisted_pairs=23, bundle=['J13', 'U1']
- blame: J13 0.5: pin order vs U1: 23 twisted air-wire pairs; U1 0.5: pin order vs J13: 23 twisted air-wire pairs

### CG1 congestion · severity 0.976
- region [-368.5, 75.2, 131.5, 525.2]
- nets: GPIO_PB1, DUT_FAULT_N, SYS_FAULT_N, CAN_RX, GPIO_PC8, GPIO_PE15, GPIO_PC9, STATUS_LED …
- detail: source=routed, peak_util=1.41, mean_util=0.89, cells=23, overflow=6.69, nets_through=26, vias_in_region=24
- blame: U1 (fixed) 0.522: body covers 30% of region; nets through region: GPIO_PB1, DUT_FAULT_N, SYS_FAULT_N, CAN_RX…; J11 (fixed) 0.143: nets through region: GPIO_PB1, GPIO_PE15, GPIO_PE9, GPIO_PE8; J13 0.083: nets through region: GPIO_PC8, GPIO_PC9, GPIO_PA12; U8 (fixed) 0.042: nets through region: CAN_RX; R22 (fixed) 0.032: nets through region: DUT_FAULT_N

### CG2 congestion · severity 0.953
- region [-668.5, -524.8, -68.5, 25.2]
- nets: GPIO_PC4, GPIO_PE5, GPIO_PD7, BOOT0, JTDI, GPIO_PE1, CAN_TX, GPIO_PB14 …
- detail: source=routed, peak_util=1.32, mean_util=0.83, cells=28, overflow=6.56, nets_through=31, vias_in_region=29
- blame: U1 (fixed) 0.547: body covers 51% of region; nets through region: GPIO_PC4, GPIO_PE5, GPIO_PD7, BOOT0…; J12 0.144: nets through region: GPIO_PE5, GPIO_PD7, GPIO_PE1, GPIO_PC14…; J11 (fixed) 0.07: nets through region: GPIO_PC4, GPIO_PB14; U8 (fixed) 0.044: nets through region: CAN_TX, CAN_RX; R5 (fixed) 0.035: body covers 2% of region; nets through region: BOOT0

### DT1 detour · severity 0.7
- region [-838.0, 0.0, 226.4, 205.0]
- nets: GPIO_PE13
- detail: source=routed, routed_mm=95.9, ideal_mm=27.5, ratio=3.48
- blame: J11 0.5: endpoint of GPIO_PE13; U1 0.5: endpoint of GPIO_PE13

### DT2 detour · severity 0.7
- region [-838.0, -19.7, 226.4, 105.0]
- nets: GPIO_PE12
- detail: source=routed, routed_mm=76.2, ideal_mm=27.2, ratio=2.8
- blame: J11 0.5: endpoint of GPIO_PE12; U1 0.5: endpoint of GPIO_PE12

### DT3 detour · severity 0.7
- region [-1338.0, -255.9, 226.4, 205.0]
- nets: GPIO_PC5
- detail: source=routed, routed_mm=88.4, ideal_mm=41.4, ratio=2.14
- blame: J11 0.5: endpoint of GPIO_PC5; U1 0.5: endpoint of GPIO_PC5

### DT4 detour · severity 0.7
- region [-1088.0, -745.0, -383.9, -39.4]
- nets: GPIO_PD2
- detail: source=routed, routed_mm=63.1, ideal_mm=25.3, ratio=2.49
- blame: J12 0.5: endpoint of GPIO_PD2; U1 0.5: endpoint of GPIO_PD2

… 33 more issues in report.json

## Proposed rules (51; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-368.5, 75.2, 131.5, 525.2] ≥312 mil (10 nets); R3 [-668.5, -524.8, -68.5, 25.2] ≥372 mil (10 nets); R4 [-568.5, 175.2, -268.5, 325.2] ≥120 mil (10 nets); R5 [-18.5, -524.8, 131.5, -374.8] ≥84 mil (7 nets); R6 [31.5, 125.2, 881.5, 325.2] ≥168 mil (10 nets); R7 [-1418.5, 525.2, -1168.5, 725.2] ≥96 mil (8 nets); R8 [-968.5, 175.2, -468.5, 275.2] ≥72 mil (6 nets)
- keepout: R9 J11:N band [-1388.0, 238.4, -588.0, 388.4]; R10 J11:S band [-1488.0, -78.6, -588.0, 71.4]; R11 J12:S band [-1338.0, -928.4, -438.0, -778.4]; R12 J12:N band [-1338.0, -611.5, -438.0, -461.5]; R13 J13:N band [262.0, -661.6, 1062.0, -511.6]
- near (36): R14 C11→U1.6≤120, R15 C9→U1.36≤120, R16 C7→U1.37≤120, R17 C13→U3.5≤120, R18 C15→U2.6≤120, R19 C14→U2.7≤120, R20 C22→U6.6≤120, R21 C23→U6.6≤120, R22 C20→U6.2≤120, R23 C25→U7.6≤120, R24 C27→U8.5≤120, R25 C29→U9.7≤120, R26 C28→U9.7≤120, R27 Y1→U1.6≤250, R28 C1→Y1.*≤150, R29 C1→Y1.*≤150, R30 C11→Y1.*≤150, R31 C11→Y1.*≤150, R32 C17→Y1.*≤150, R33 C17→Y1.*≤150 …
- diff_pair: R50 CAN_H/CAN_L, R51 USB_DP/USB_DM
