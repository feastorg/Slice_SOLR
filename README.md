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
| Panel | 12 V class, 28 V at most open circuit; MPP regulation at 17.8 V (17.4 to 18.3 V). A panel that cannot hold about 17.4 V under load does not charge, although the charger IC runs from 5 V |
| Battery | 3S Li-ion, charge to 12.25 V (4.08 V/cell; 4.18 V at most, for 0 to 85 °C at the charger IC), 2.0 A |
| Temperature (103AT NTC on J103) | starts a charge from 0.5 to 40.7 °C; continues up to 44.2 °C |
| Protection (BQ7791501) | OV 4.25 V, UV 2.8 V per cell; charge over-current 4 A; discharge 7 A after 180 ms, 12 A after 180 ms, 24 A (short) after 0.96 ms. [Clearing a trip](#clearing-a-trip) takes the charger |
| Power paths | 5 A continuous on battery, 5 A in total at VSYS OUT, 4 A on PV IN, at 40 °C air; calculated, not measured. Battery fused (F201, a 10 A MINI blade fuse). See [Load limit](#load-limit) |

The charge voltage is 12.25 V rather than the EVM's 12.58 V so the charger's
worst case stays under the protector's 4.25 V over-voltage trip
([design study](documentation/design-study.md)).

## Connections

**With the protector fitted, never join the pack's − (BAT-) to the slice's or the
Loaf's ground.** The protector switches the minus lead, so a joint bypasses it:
its over-current, short, over-charge, over-discharge and temperature cuts no
longer work. Only the fuses are left, and the charger's own limits while it
charges. BAT- is J201 pin 1, J202 pin 1 and J203 pin 2; J103 pin 2 is GND, so the
two NTCs must not share a wire. A meter, a scope's ground clip, a charger, a load
or a second lead from the pack must not tie the two. Only a pack with its own BMS
is different: there R217 joins them on purpose (see [Use](#use)).

Front (right) edge, top to bottom, then the top edge:

| Ref | Label on the board | What it carries |
| --- | --- | --- |
| J101 | PV, + and −, 28V MAX | 5.08 mm screw terminal. Pin 1 PV +, pin 2 PV − (GND). **A panel may be connected live. Never plug in a live bench supply** (see below). D101 blocks a reversed panel up to its 40 V: at 28 V with a full battery it sees over 40 V. If PV − and the Loaf's supply already share a negative, D101 does not help: swapped wires short the panel through the bus ground |
| J102 | VSYS, + and − | 5.08 mm screw terminal. Pin 1 VSYS, pin 2 GND |
| J201 | BAT+ and BAT- | 5.08 mm screw terminal. Pin 1 BAT − (**not GND: never join them, unless R217 is fitted**), **pin 2 BAT +: the reverse of J101 and J102. A reversed pack is not proven safe; check with a meter before tightening** |
| J202 | CELLS: B-, 1+, 2+, 3+ | JST XH, 4 pin: the 3S cell taps for the protector. Pin 1 is pack −, then the + of cells 1, 2 and 3 |
| J203 | NTC | JST PH, 2 pin: the protector's 103AT NTC. Pin 1 (lower) NTC, pin 2 BAT − |
| J103 | NTC | JST PH, 2 pin, on the top edge above JP101: the charger's 103AT NTC. Pin 1 NTC, pin 2 GND. The cable runs inside the case to the front wire slot |

**From a bench supply on J101:** connect it switched off, then raise the voltage
from 0. Never plug in a live supply, not even 24 V: its leads ring with the input
capacitors. In my simulation, with 2 µH of lead, 28 V peaks at 48 V and 24 V at
41 V, and U101 takes 33 V at most, Q101 40 V. A 4 A panel stays under 30 V.

**VSYS is unregulated.** It follows the panel through D101 (up to the
28 V input, less a diode drop), or the battery through Q104 when the panel
is down. Q104 and U102 act as a diode and draw about 0.1 mA from the battery.
D103 and D104 leak about 0.02 mA more at 25 °C and 0.3 mA at 60 °C (typical).
VSYS never connects to the bus (J1). A load fed from VSYS, or a Loaf fed by
cable, must accept that range: a 12 V Loaf's 10.0–15.0 V input window needs a
regulator in between.

## Load limit

At 40 °C air, calculated and not yet measured:

- **Battery: 5 A continuous.** The protector cuts an overload somewhere from
  5.5 to 8.5 A. The FETs and copper carry 8.5 A. F201 may carry 8.6 A at 40 °C and
  8.0 A at 60 °C by its maker's typical curve, so a long overload near 8.5 A in warm
  air may age or open it, which fails safe.
- **VSYS OUT: 5 A in total.** The panel (4 A) and the battery (up to 8.5 A)
  together could reach 12.5 A there, and nothing cuts that.
- **PV IN: 4 A.** D101, a Schottky diode, sets this limit. Use a panel whose
  short-circuit current is 4 A or less; nothing on the board cuts it.
- **A pack with its own BMS** (U201 not fitted) has only F201 on this board.
  Its BMS must cut at 8.5 A or less.

**F201 is a 10 A MINI blade fuse, red, in a holder.** Buy Littelfuse 0297010.L (box of
50) or 0297010.H (100); the holder is Keystone 3568. It has no polarity. **Any MINI up
to 30 A fits the holder: put in nothing but 10 A.** Change it with the load off and the
pack unplugged, J202 first, then J201, and find out first why it opened.

**After F201 has opened, Q201 may be shorted, and the protector then no longer cuts a
discharge,** although the board seems to work. Before a pack goes on again, repeat step 2
(GND to BAT-, both ways) and steps 7 and 8 of the [first
power-up](docs/testing.md#before-power) with a bench supply. If J102 does not go off at
the under-voltage, replace Q201 and Q202.

It breaks up to 1000 A at 32 V DC (Littelfuse 297 data sheet, revised 2024-09-27,
page 1), so also at the pack's 12.6 V. A pack passes that only if it has less than about
5 mΩ together with its leads. In a hard short below about 290 A the protector opens
before F201 does, by the fuse's typical figure, and above about 480 A F201 opens first.
At a few hundred amperes F201 may be slower than that, so Q201 may have to cut more.

**A fuse rated for the pack's short-circuit current is required at the pack,** whatever
F201 can break: an in-line car-fuse holder close to the pack's plus. It covers the leads
too, which F201 does not.

The board is not shown to survive a hard short, and nothing about one has been
measured. In my model, at about 165 A with up to 3 µH of battery lead, the FETs'
VDS and VGS stay inside their limits, but Q201's turn-off passes TI's 100 µs
safe-area curve for about 20 µs. The model also assumes that C205 keeps 2 µF of
its 10 µF at 12 V. A stiffer pack or longer leads go past the limits: at 276 A
and 3 µH Q201 heats by up to 125 °C as it cuts the current, and F201 is too slow to spare
it. At 1 µH it is up to 74 °C.

**Keep the battery leads short and twist them together: half a metre or less,** and with
a strong RC pack as short as you can.
Two loose leads of a metre each come to about 3 µH.

Keep capacitance added on VSYS under about 2000 µF. Charging more can look like
a short to the protector.

The arithmetic is in the [design study](documentation/design-study.md#current-limits).

## Clearing a trip

**If the battery stays under 9 V after a morning of sun, take the pack out of
use.** One shorted cell leaves about 8.2 V, under the 9.04 V where the full charge
current starts. The charger then gives 0.2 A for 30 minutes, stops on a fault, and
tries again each morning.

Unplugging the load does not clear an under-voltage, over-current or short
trip. The board's own dividers and ICs then hold the protector's load-detect
pin near 1.7 to 3 V, above its 1.25 to 1.35 V threshold, so VSYS stays off.
Run the charger from the panel (E_STOP HIGH), or disconnect the pack for a few
seconds: **load off first, then J202, then J201.** Connect it again as J201, then
J202. An under-voltage trip also needs the cells back
above 3.2 V.

## Nano pin map

| Pin | Net | Purpose |
| --- | --- | --- |
| D2 | ESTOP | E-stop input, LOW = stop: bus pin 6, R1 (1 kΩ), R4 (100 kΩ) to GND, through the buffer U202 |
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
- Stock at JLC on 2026-12-23: 100 of Q101 (SI7288DP, C126988) and 51 of U201
  (BQ7791501, C2876947), enough for a small batch only. Check both before an
  order.
- Hand parts (12): A1, J1, J101-J103, J201-J203, D1, R106, R206 and F201, the holder,
  with its fuse.
- Inspect the solder joints of Q201, Q202 and Q104 on the first boards: their
  footprint is close to TI's land, not the same.
- Tested: no bench records yet; see [Bench tests](#bench-tests). A SPICE
  check of the DC set points runs with
  `python3 hardware/sim/check.py` from the repo root, with `kicad-cli` and
  `ngspice` on PATH. It covers the divider set points, the temperature
  window, the sense scaling, the trip currents and the E_STOP chain; it does
  not cover switching, loop stability or timers. `hardware/sim/hard_short.py`
  is a separate estimate of a hard short, from my own model.
- Known issues: [open issues](https://github.com/feastorg/Slice_SOLR/issues). The board
  is not shown to survive a hard short; see [Load limit](#load-limit).

## Bench tests

The board must not run unattended, or with a real pack at full current, before
these pass:

Raise every supply from 0: never plug in a live one. With dummy cells too, J201 goes in
before J202, and J202 comes out before J201.

1. The [first power-up](docs/testing.md), with resistors and bench supplies in place of the cells and the
   panel: rails, charge voltage, under- and over-voltage, and each NTC unplugged.
2. Each trip: OV, UV, OCC, OCD1, OCD2 and SCD, value and delay.
3. Recovery from each trip, by the charger and by disconnecting the pack in the order
   given in [Clearing a trip](#clearing-a-trip): load off, J202, J201.
4. Temperatures of Q201, Q202, Q104, D101 and F201 at 5, 7 and 8.5 A on the
   battery path, and of D101 at 4 A from the panel side. F201 is the fuse and its
   holder's pins: the holder's drawing gives no current rating.
5. A hard short with the current stepped up from a limited source, with VDS
   and VGS of Q201 and Q202 on a scope. Use differential probes: a scope's
   ground clip on Q201's source joins BAT- to ground. Note whether F201 opened, and
   fit a new one after each short, open or not.
6. Last, and only on a board you can lose: a reversed pack at J201, with J202 and the
   panel unplugged, from a supply limited to 20 mA. It takes U201 outside its ratings.
   With J202 plugged in, about 0.13 A destroys R204 and U201.
7. The switching node (TP101) and charger stability at 18 V and 28 V input, each
   raised from 0.
8. One full charge and discharge, watched throughout, with a fuse at the pack.

## Use

**USB.** The 5 V buck starts at about 7.6 V on the bus (8.1 V at most) and stops at
about 6.7 V (7.4 V at most), so it stays off while only USB feeds the Slice. USB still puts
about 4 V on the bus of an unpowered Loaf: do not plug USB into a Slice there. Unplug it
before you switch the Loaf off: other Slices may lack this protection.

1. Wire the load to J102 before the battery, switched off. **Connect J102's minus
   first and remove it last.** Keep the load's minus off the Loaf's ground: the two
   are joined on this board, so part of the load current would return through the bus
   ground, about 1 to 2 A of 3 A by calculation, even with the wires right.
   J102 is an output: a battery or supply wired to it backwards is shorted through D103,
   and nothing on this board opens that, only its own fuse.
   **Fit a flyback diode at every motor, relay or solenoid.** D103 and D104 are only
   the backup for when the battery path opens under load.
2. **Switch the load off first. Plug J202 in last and unplug it first; never
   loosen J201 while J202 is connected.** With J201 loose the board's current
   returns through the cell taps: about 0.12 A through R204 (100 Ω), which burns
   it and destroys U201. **Before plugging J202 in, measure its plug from pin 1:
   about 4, 8 and 12 V on pins 2, 3 and 4.** If VSYS stays off after J202 goes in,
   [clear the trip](#clearing-a-trip).

   **Check J201's polarity: BAT+ is pin 2, the screw nearer VSYS, the other
   way round from J101 and J102.** Connect the battery to J201 through a fuse
   at the pack, in an in-line car-fuse holder, with short twisted leads, its cell
   taps to J202 and its NTCs to J103 and J203. **With the protector fitted, never join BAT- to GND
   or to the Loaf's supply negative: that bypasses it.**
3. Connect the panel to J101: 28 V open circuit and 4 A at most. A bench supply goes on
   switched off, and is then raised from 0.
4. Drive E_STOP (bus pin 6) HIGH to charge. **Charging starts again by itself when a
   stop is released.** LOW, or an open line, disables
   charging in hardware (Q103 and Q102 pull MPPSET low); VSYS stays live from
   the battery. The slice pulls the line to ground twice, through R120 and
   R121 at Q103 and through R1 and R4 at the buffer U202 (101 kΩ each, about 50 kΩ
   together), so an open line reads LOW. A stack that also holds a G2 Slice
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
  0 Ω copper jumper rated 200 A) to bridge it. Keep J201 and F201. With R217,
  BAT- is GND. Connect the BMS's output minus to it, never the cells' own minus
  (ahead of the BMS): that bypasses a BMS that switches the minus lead. J202 and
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

Firmware: `firmware/` holds a sketch for the bench, not a product. Once a second it
prints the stop line, the charge status and the panel and battery readings, for
[Testing](docs/testing.md). It has not run on hardware. The Nano switches nothing on
this board: it cannot stop the charger, nor keep it off after a stop.

**D2 is the stack's e-stop.** Never make it an output and never switch its pull-up
on: U202 keeps such a sketch from holding the other Slices at run, but this Slice
would no longer see a stop. Do not run example sketches that use pins 2 to 7: D3, D4
and D5 are INT, SYNC and the status LED, and D6 and D7 are the charger's status
outputs. Driven HIGH, they can damage it. The charger has its own path from the line
(Q103) and still stops.
([Slice firmware](https://github.com/feastorg/bread-infra/blob/main/spec/slice/firmware.md#e-stop-input))
