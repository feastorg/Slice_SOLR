# Field Solar Power (SOLR)

SOLR charges a 3S Li-ion battery from a solar panel in the field. The charger
is TI's BQ24650EVM-639 reference design (BQ24650 synchronous MPPT buck), with
an optional BQ7791501 protector for bare cells. The Nano reports charge status
and the panel and battery voltages over the BREAD bus, and runs from the bus
+12V through the slice's own 5 V buck, so it works with no sun or battery.

**Board:** S, 70 × 100 mm, 2 layers · **MCU:** Arduino Nano, socketed ·
**Generation:** G3 · details in [`slice.yaml`](slice.yaml)

**Site:** [schematic, board renders, fab outputs and case](https://feastorg.github.io/hardware/Slice_SOLR/)

| Item | Value |
| --- | --- |
| Panel | 12 V class, 5–28 V input; MPP regulation at 17.8 V |
| Battery | 3S Li-ion, charge to 12.25 V (4.08 V/cell; 4.18 V at most), 2.0 A |
| Temperature (103AT NTC on J103) | starts a charge from 0.5 to 40.7 °C; continues up to 44.2 °C |
| Protection (BQ7791501) | OV 4.25 V, UV 2.8 V per cell; charge over-current 4 A; discharge 7 A / 12 A / 24 A (short) |
| Power paths | 5 A continuous on battery and VSYS OUT, 4 A on PV IN, at 40 °C air; calculated, not measured. Battery fused (F201, 10 A). See [Load limit](#load-limit) |

The charge voltage is 12.25 V rather than the EVM's 12.58 V so the charger's
worst case stays under the protector's 4.25 V over-voltage trip
([design study](documentation/design-study.md)).

## Connections

Front (right) edge, top to bottom, then the top edge:

| Ref | Label on the board | What it carries |
| --- | --- | --- |
| J101 | PV, + and − | 5.08 mm screw terminal. Pin 1 PV +, pin 2 PV − (GND) |
| J102 | VSYS, + and − | 5.08 mm screw terminal. Pin 1 VSYS, pin 2 GND |
| J201 | BAT+ and BAT- | 5.08 mm screw terminal. Pin 1 BAT −, **pin 2 BAT +**: the reverse of J101 and J102 |
| J202 | CELLS: B-, 1+, 2+, 3+ | JST XH, 4 pin: the 3S cell taps for the protector. Pin 1 is pack −, then the + of cells 1, 2 and 3 |
| J203 | NTC | JST PH, 2 pin: the protector's 103AT NTC. Pin 1 (lower) NTC, pin 2 BAT − |
| J103 | NTC | JST PH, 2 pin, on the top edge above JP101: the charger's 103AT NTC. Pin 1 NTC, pin 2 GND. The cable runs inside the case to the front wire slot |

**VSYS is unregulated.** It follows the panel through D101 (up to the
28 V input, less a diode drop), or the battery through Q104 when the panel
is down. Q104 and U102 act as a diode and draw about 0.1 mA from the battery. It never connects to the bus (J1). A load fed from VSYS, or a Loaf
fed by cable, must accept that range: a 12 V Loaf's 10.0–15.0 V input window
needs a regulator in between.

## Load limit

At 40 °C air, calculated and not yet measured:

- **Battery and VSYS OUT: 5 A continuous.** The protector cuts an overload
  somewhere from 5.5 to 8.5 A, and the parts in its path carry 8.5 A: the
  battery FETs (Q201, Q202, Q104) stay near 60 °C by their datasheet's
  minimum-pad figure.
- **PV IN: 4 A.** D101, a Schottky diode, sets this limit. Use a panel whose
  short-circuit current is 4 A or less; nothing on the board cuts it.
- **A pack with its own BMS** (U201 not fitted) has only F201, a 10 A fuse,
  on this board. Its BMS must cut at 10 A or less.

F201's breaking capacity is not confirmed yet
([#8](https://github.com/feastorg/Slice_SOLR/issues/8)). Until it is, put a
fuse rated for the pack's short-circuit current at the pack.

The arithmetic is in the [design study](documentation/design-study.md#current-limits).

## Nano pin map

| Pin | Net | Purpose |
| --- | --- | --- |
| D2 | ESTOP | E-stop input, LOW = stop, through R1 (1 kΩ) from bus pin 6 |
| D3 | INT | bus INT, through JP3 |
| D4 | SYNC | bus SYNC, through JP4 |
| D5 | LED | WS2812B-4020 status LED (D1), side-emitting through the case's −A wall |
| D6 | STAT1 | LOW while charging |
| D7 | STAT2 | LOW when charge is complete |
| A0 | VIN_SENSE | panel volts × 0.1304 (28 V reads 3.65 V) |
| A1 | VBAT_SENSE | battery volts × 0.1304 (12.25 V reads 1.60 V) |
| A4 | I2C_DAT | bus I2C data, through JP2 |
| A5 | I2C_CLK | bus I2C clock, through JP1 |

STAT1 and STAT2 are both HIGH when charging is suspended (temperature,
over-voltage, sleep) or no battery is present.

## Status

- Built: not yet built. The silkscreen title reads G3 r1 11-2026.
- Assembly: snap the JLC panel's rails off and sand the edge before soldering
  the hand parts; a break-off tab sits partly in front of D1.
- Hand parts: A1, J1, J101-J103, J201-J203, D1, U102,
  R106 and R206.
- Tested: no bench records yet. A SPICE check of the DC set points runs with
  `python3 hardware/sim/check.py` from the repo root, with `kicad-cli` and
  `ngspice` on PATH. It covers the divider set points, the temperature
  window, the sense scaling, the trip currents and the E_STOP chain; it does
  not cover switching, loop stability or timers.
- Known issues: [open issues](https://github.com/feastorg/Slice_SOLR/issues),
  including [#8](https://github.com/feastorg/Slice_SOLR/issues/8) (F201's
  breaking capacity).

## Use

1. Connect the battery to J201 (+ on pin 2), its cell taps to J202 and its
   NTCs to J103 and J203.
2. Connect the panel to J101.
3. Drive E_STOP (bus pin 6) HIGH to charge. LOW, or an open line, disables
   charging in hardware (Q103 and Q102 pull MPPSET low); VSYS stays live from
   the battery. The slice pulls the line to ground through R120 and R121
   (101 kΩ), so an open line reads LOW. A stack that also holds a G2 Slice
   whose firmware enables the pin's pull-up (Slice_DCMT, Slice_RLHT) holds an
   open line HIGH, and SOLR keeps charging
   ([bread-infra#20](https://github.com/feastorg/bread-infra/issues/20)).

Settings:

- **Bare cells:** fit the protection block and both 103AT NTCs, on the cells.
  With J103 open the charger stays suspended (TS sits at 85 % of VREF, above
  the 74.5 % cold limit). With J203 open the protector turns off charge and
  discharge after about 4.5 s. R218 (10 kΩ) stands in for the J203 NTC and
  removes the protector's temperature limits.
- **Pack with its own BMS:** leave the protection block (U201, Q201, Q202
  and their R and C parts) unpopulated and fit R217 (Vishay WSL251200000ZEA9, a
  0 Ω copper jumper rated 200 A) to bridge it. Keep J201 and F201. J202 and
  J203 are then unused; J103 still needs its NTC, or JP101 at 2-3. Nothing on
  the board but F201 then limits the battery current.
- **JP101** (TS): 1-2 uses the NTC on J103 (default); 2-3 puts R114
  (10 kΩ) in its place, which reads as 25 °C and so turns off the charger's
  temperature limits.
- **JP102** (TERM_EN): 1-2 enables charge termination (default); 2-3
  disables it.
- **JP1–JP4**: bus links for I2C clock, I2C data, INT and SYNC, closed by
  default.

The [design study](documentation/design-study.md) gives the requirements, the
EVM values and every change from them, with datasheet citations.

Firmware: none yet (`firmware/` holds a placeholder). It must read the e-stop
(D2 on a Nano) with no internal pull-up, as [Slice firmware](https://github.com/feastorg/bread-infra/blob/main/spec/slice/firmware.md#e-stop-input)
requires of a G3 board.
