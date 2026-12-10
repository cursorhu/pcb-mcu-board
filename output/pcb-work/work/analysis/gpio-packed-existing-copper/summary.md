# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 104 parts, 126 routed nets, air-wire crossings **623**, MST 2830.6 mm, RUDY peak 1.46 / overflow 8.46
- global route (estimate): 3699.5 mm, **37 signal vias** (+74 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- decaps: 13/28 beyond limit, median 2.88 mm, max 8.16 mm · crystal max 8.65 mm · diff pairs 2, worst skew 0.0 mm

## Issues (crossing 5, congestion 3, crystal 1, pin_escape 5, decap_loop 7)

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

### CG1 congestion · severity 0.867
- region [-968.5, -624.8, 281.5, 275.2]
- nets: +3V3, GPIO_PC12, GPIO_PD7, GPIO_PD2, GPIO_PE0, GPIO_PB9, GPIO_PE1, GPIO_PF9 …
- detail: source=global, peak_util=1.0, mean_util=0.97, cells=106, overflow=7.59, nets_through=70
- blame: U1 (fixed) 0.479: body covers 40% of region; nets through region: +3V3, GPIO_PC12, GPIO_PD7, GPIO_PD2…; J12 0.263: body covers 2% of region; nets through region: +3V3, GPIO_PC12, GPIO_PD7, GPIO_PD2…; J11 (fixed) 0.045: body covers 9% of region; nets through region: +3V3; J1 (fixed) 0.031: body covers 6% of region; nets through region: +3V3; R34 (fixed) 0.021: nets through region: UART_RX_MCU

### XT1 crystal · severity 0.662
- region [-203.4, -805.0, -27.4, -655.3]
- nets: +3V3, +3V3
- detail: dist_mm=8.65, limit_mm=6.35
- blame: Y1 1.0: +3V3 8.7 mm to U1.6, +3V3 7.0 mm to U1.6

### PE1 pin_escape · severity 0.517
- region [-1238.0, -928.4, -438.0, -778.4]
- detail: part=J12, side=S, pins=8, signal_escapes=8, plane_pins=0, blocked_frac=0.34, pressure=0.18
- blame: SW2 (fixed) 1.0: unrelated part inside J12 S escape band

### PE2 pin_escape · severity 0.504
- region [-1388.0, -78.5, -588.0, 71.5]
- detail: part=J11, side=S, pins=8, signal_escapes=8, plane_pins=0, blocked_frac=0.34, pressure=0.18
- blame: J1 (fixed) 1.0: unrelated part inside J11 S escape band

### XB4 crossing · severity 0.5
- region [-383.9, -19.7, 1059.3, 968.5]
- nets: CAN_RX, CAN_STB, CAN_TX
- detail: twisted_pairs=3, bundle=['U1', 'U8']
- blame: U1 0.5: pin order vs U8: 3 twisted air-wire pairs; U8 0.5: pin order vs U1: 3 twisted air-wire pairs

### PE3 pin_escape · severity 0.45
- region [-1388.0, 238.4, -588.0, 388.4]
- detail: part=J11, side=N, pins=8, signal_escapes=8, plane_pins=0, blocked_frac=0.3, pressure=0.17
- blame: C15 (fixed) 0.25: unrelated part inside J11 N escape band; R11 (fixed) 0.25: unrelated part inside J11 N escape band; R12 (fixed) 0.25: unrelated part inside J11 N escape band; R13 (fixed) 0.25: unrelated part inside J11 N escape band

### PE4 pin_escape · severity 0.431
- region [262.0, -661.6, 1062.0, -511.6]
- detail: part=J13, side=N, pins=8, signal_escapes=8, plane_pins=0, blocked_frac=0.29, pressure=0.17
- blame: R30 (fixed) 0.5: unrelated part inside J13 N escape band; R31 (fixed) 0.5: unrelated part inside J13 N escape band

### DL1 decap_loop · severity 0.422
- region [-811.0, 1018.9, -700.7, 1116.0]
- nets: +3V3, +5V_SYS
- detail: part=U6, caps_far=3, limit_mm=3.05, owner_sources={'config': 3}
- blame: C22 0.495: 6.9 mm from U6.6 (+3V3); owner by config; C23 0.493: 6.9 mm from U6.6 (+3V3); owner by config; C20 0.012: 3.1 mm from U6.2 (+5V_SYS); owner by config

### PE5 pin_escape · severity 0.394
- region [-1238.0, -611.5, -438.0, -461.5]
- detail: part=J12, side=N, pins=8, signal_escapes=8, plane_pins=0, blocked_frac=0.26, pressure=0.16
- blame: J2 (fixed) 1.0: unrelated part inside J12 N escape band

### CG2 congestion · severity 0.392
- region [31.5, 125.2, 881.5, 325.2]
- nets: LIN_EN, LIN_RX, CAN_STB, GPIO_PC6, +3V3, GPIO_PB13, GPIO_PB12, GPIO_PB11 …
- detail: source=global, peak_util=0.96, mean_util=0.95, cells=30, overflow=1.38, nets_through=14
- blame: U1 (fixed) 0.412: body covers 11% of region; nets through region: LIN_EN, LIN_RX, CAN_STB, GPIO_PC6…; J13 0.164: nets through region: GPIO_PC6, +3V3, GPIO_PB13, GPIO_PB12…; U9 (fixed) 0.091: nets through region: LIN_EN, LIN_RX; R39 (fixed) 0.062: body covers 3% of region; nets through region: LIN_RX, +3V3; R25 (fixed) 0.05: nets through region: LIN_EN

### XB5 crossing · severity 0.333
- region [-1709.7, 535.4, -1490.2, 724.4]
- nets: USB_DM, USB_DP, VBUS_USB
- detail: twisted_pairs=2, bundle=['J3', 'U3']
- blame: J3 0.5: pin order vs U3: 2 twisted air-wire pairs; U3 0.5: pin order vs J3: 2 twisted air-wire pairs

### DL2 decap_loop · severity 0.302
- region [-407.5, -467.9, 250.0, 210.6]
- nets: +3V3, VDDA_3V3, VREF_3V3
- detail: part=U1, caps_far=3, limit_mm=3.05, owner_sources={'pcb': 1, 'config': 2}, owner_guessed=['C11'], note=owner of these caps guessed from PCB proximity (several ICs share the rail); give a schematic snapshot (work/sch.json) or analysis.decap_owner to make it reliable
- blame: C11 0.708: 7.6 mm from U1.6 (+3V3); owner by pcb; C9 0.174: 4.2 mm from U1.36 (VREF_3V3); owner by config; C7 0.118: 3.8 mm from U1.37 (VDDA_3V3); owner by config

### CG3 congestion · severity 0.289
- region [-1418.5, 525.2, -1168.5, 725.2]
- nets: USB_ACTIVE, CP_TX, USB_RST_N, USB_VBUS_SENSE, CP_RX, USB_DM, USB_3V3, USB_DP
- detail: source=global, peak_util=1.0, mean_util=1.0, cells=10, overflow=1.0, nets_through=8
- blame: U2 (fixed) 0.609: body covers 88% of region; nets through region: USB_ACTIVE, CP_TX, USB_RST_N, USB_VBUS_SENSE…; U4 (fixed) 0.089: nets through region: CP_TX, CP_RX; JP1 (fixed) 0.059: nets through region: USB_ACTIVE; R14 (fixed) 0.059: nets through region: USB_ACTIVE; R13 (fixed) 0.045: nets through region: USB_RST_N, USB_3V3

### DL3 decap_loop · severity 0.288
- region [917.3, 54.1, 1207.9, 260.9]
- nets: LIN_VSUP
- detail: part=U9, caps_far=2, limit_mm=3.05, owner_sources={'config': 2}
- blame: C29 0.971: 8.2 mm from U9.7 (LIN_VSUP); owner by config; C28 0.029: 3.2 mm from U9.7 (LIN_VSUP); owner by config

### DL4 decap_loop · severity 0.218
- region [-1389.0, 516.6, -1146.6, 743.2]
- nets: USB_3V3, VBUS_USB
- detail: part=U2, caps_far=2, limit_mm=3.05, owner_sources={'config': 2}
- blame: C15 0.665: 5.7 mm from U2.6 (USB_3V3); owner by config; C14 0.335: 4.4 mm from U2.7 (VBUS_USB); owner by config

### DL5 decap_loop · severity 0.128
- region [-1601.8, 552.4, -1461.4, 693.5]
- nets: VBUS_USB
- detail: part=U3, caps_far=1, limit_mm=3.05, owner_sources={'pcb': 1}, owner_guessed=['C13'], note=owner of these caps guessed from PCB proximity (several ICs share the rail); give a schematic snapshot (work/sch.json) or analysis.decap_owner to make it reliable
- blame: C13 1.0: 7.0 mm from U3.5 (VBUS_USB); owner by pcb

### DL6 decap_loop · severity 0.067
- region [122.0, 997.0, 271.7, 1138.0]
- nets: +5V_DUT
- detail: part=U7, caps_far=1, limit_mm=3.05, owner_sources={'config': 1}
- blame: C25 1.0: 4.3 mm from U7.6 (+5V_DUT); owner by config

### DL7 decap_loop · severity 0.031
- region [881.8, 720.5, 1086.7, 1003.9]
- nets: +3V3
- detail: part=U8, caps_far=1, limit_mm=3.05, owner_sources={'config': 1}
- blame: C27 1.0: 3.6 mm from U8.5 (+3V3); owner by config

## Proposed rules (44; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-968.5, -624.8, 281.5, 275.2] ≥840 mil (10 nets); R2 [31.5, 125.2, 881.5, 325.2] ≥168 mil (10 nets); R3 [-1418.5, 525.2, -1168.5, 725.2] ≥96 mil (8 nets)
- keepout: R4 J11:N band [-1388.0, 238.4, -588.0, 388.4]; R5 J11:S band [-1388.0, -78.5, -588.0, 71.5]; R6 J12:S band [-1238.0, -928.4, -438.0, -778.4]; R7 J12:N band [-1238.0, -611.5, -438.0, -461.5]; R8 J13:N band [262.0, -661.6, 1062.0, -511.6]
- near (36): R9 C11→U1.6≤120, R10 C9→U1.36≤120, R11 C7→U1.37≤120, R12 C13→U3.5≤120, R13 C15→U2.6≤120, R14 C14→U2.7≤120, R15 C22→U6.6≤120, R16 C23→U6.6≤120, R17 C20→U6.2≤120, R18 C25→U7.6≤120, R19 C27→U8.5≤120, R20 C29→U9.7≤120, R21 C28→U9.7≤120, R22 Y1→U1.6≤250, R23 C1→Y1.*≤150, R24 C1→Y1.*≤150, R25 C11→Y1.*≤150, R26 C11→Y1.*≤150, R27 C17→Y1.*≤150, R28 C17→Y1.*≤150 …
