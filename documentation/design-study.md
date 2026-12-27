# Design study — Slice_SOLR G3 r1

The remake of the solar charger slice. The charger is a copy of TI's
BQ24650EVM-639; everything around it follows the BREAD slice format. This
file records what the board must do, where each value comes from, and what
is still open.

## Sources

| Ref | Document |
| --- | --- |
| [DS] | BQ24650 datasheet, SLUSA75B (rev. January 2020) |
| [EVM] | BQ24650EVM user guide, SLUU444A (HPA639 A, rev. October 2010) |
| [XAL] | Coilcraft XAL60xx datasheet, Document 887 (rev. February 2026) |
| [PROT] | BQ77915 datasheet, SLUSCU0L (rev. August 2023) |
| [FUSE] | Littelfuse MINI 32 V blade fuse datasheet, 297 series (rev. 2024-09-27) |
| [HOLD] | Keystone 3568 drawing (rev. E, 2023-05-17) |
| [SI1] | bread-infra `spec/slice/slice-interface-1.md` |
| [SI2] | bread-infra `rfcs/0001-slice-interface-2/06-power.md` (draft) |
| [REV-A] | `documentation/reviews/2025-03-29-motakabbir/README.md` |

## Requirements

| Item | Value | Source |
| --- | --- | --- |
| Battery | 3S Li-ion, 12.25 V charge voltage (EVM: 12.58 V, eq. 1 with R13 499k, R15 100k; the guide rounds it to 12.6 V) | [EVM] p.3 eq. 1, BOM; lowered, see below |
| Charge current | 2 A | [EVM] p.4 eq. 3 |
| Panel | "12 V" class, Vmp about 18 V; MPP set 17.8 V | [EVM] p.3 eq. 2 |
| Input range | 5–28 V | [EVM] p.3 Table 3 |
| Logic supply | from bus +12V (J1 pins 2, 9) | [SI1] Power |
| Charger output | slice's own terminal (VSYS), never J1 | [SI1] Power, [SI2] PWR-3 |
| Stop | E_STOP (J1 pin 6) LOW or open disables charging | [SI1] E-stop |
| Format | S 70 × 100 mm, 2 layers | [SI1], fleet G3 |

## Charger: the EVM, one value and one part changed

Values from the [EVM] BOM (p.10) and schematic (p.17):

| Function | Parts | Value | Check |
| --- | --- | --- | --- |
| Charge voltage (VFB) | R10 + R13 / R15 | **30.1 k + 453 k, 1 % / 100 k, 0.1 %** (EVM 0 + 499 k / 100 k, 1 %) | 2.1 V × (1 + 4.831) = 12.25 V, 4.082 V/cell ([DS] p.12 eq. 1). Worst case (VFB 2.1 V +0.5 %, resistor tolerances, 100 nA VFB leakage, [DS] p.6): 12.47 V, 4.156 V/cell. With 100 ppm/°C on R10 and R13 and 25 ppm/°C on R15 over 60 K, all opposed: 4.18 V/cell, under the 4.20 V cell limit. Both figures are for 0 to 85 °C at U1; the reference is ±0.7 % outside that. The EVM values reach 4.30 V/cell. Checked in `hardware/sim/`. |
| MPP voltage | R17 / R19 | 499 k / 36 k | 1.2 V × (1 + 13.86) = 17.83 V ([DS] p.14 eq. 2) |
| Charge current | R6 | 20 mΩ, WSLP1206 | 40 mV / 20 mΩ = 2.0 A ([DS] p.14 eq. 3) |
| Inductor | L1 | **10 µH, XAL6060-103: 7.6 A saturation, 5 A for a 20 °C rise** (EVM IHLP2525CZ, 7 A and 3 A) | [XAL]. Peak 2.9 A and 2.1 A RMS at 28 V in, 8 µH, 510 kHz and 2.08 A; see [Inductor](#inductor) |
| Switches | Q1 | SI7288DP dual N-FET, 40 V | [EVM] p.10 |
| Input block | D1 | PDS1040-13, 10 A 40 V; D3 is replaced, see below | [EVM] p.10 |
| Bootstrap | D2 | ZLLS350, REGN → BTST | [EVM] p.17, [REV-A] |
| TS network | R9 / R12 | 5.23 k / 30.1 k, 103AT NTC | [EVM] p.10, [DS] p.17 eq. 7–8 |
| Disable | Q2 | 2N7002 pulls MPPSET low | [EVM] p.3 Table 2 (JP4); [DS] p.7 V_MPPSET_CD 75 mV |

Accuracy: charge voltage ±0.5 % ([DS] p.1), charge current ±3 %, MPPSET
±0.6 % ([DS] pp.6–7).

The [REV-A] findings are answered by the EVM values themselves: bootstrap
diode REGN → BTST with the capacitor to PH, a 20 mΩ sense resistor for 2 A,
a 7.6 A inductor, 10 A Schottkys, and copper sized for the charge current.

### Inductor

JLC had no stock of the EVM's IHLP2525CZER100MA1 on 2026-12-23. The replacement must
survive the charger's cycle-by-cycle limit, not only the normal 2.9 A peak. That
limit is 80 mV over R6, so 4 A; [DS] p.8 gives it as typical, with no maximum.
At 28 V in and 8 µH the current still climbs by about 0.3 A if the switch turns
off 150 ns late (my assumption).

| Part | Saturation | Limit it covers | Copper loss at 2.1 A RMS | Height |
| --- | --- | --- | --- | --- |
| IHLP2525CZER100MA1 (EVM) | 7 A | 133 mV | 0.48 W | 3.0 mm |
| **XAL6060-103MEC** | 7.6 A | 145 mV | 0.14 W | 6.1 mm |
| MWSA0603S-100MT | 4.5 or 5.5 A | 83 or 103 mV | 0.31 W | 2.8 mm |

I take the XAL6060. It covers 1.8 times the typical limit and loses the least.
It has its own land, so L101's pads changed. At 6.1 mm it is well under the
21.57 mm the case leaves above the board. The saturation
currents are typical, for a 20 % drop in inductance at Vishay and 30 % at Coilcraft.
The losses are at 25 °C, with the highest DC resistance (JLC's figure for the
Sunlord), and without core loss, which I have not worked out.

The Sunlord part is the second choice: JLC gives 4.5 and 5.5 A without saying which is
the saturation current, and I have not read its datasheet.

### Changes from the EVM

- **Inductor.** A Coilcraft XAL6060 replaces the Vishay IHLP-2525; same 10 µH, so the
  output filter's resonance stays the same.
- **Battery to VSYS.** The EVM's D3 becomes an ideal diode, Q104 and U102; see
  [Current limits](#current-limits).
- **Load path.** The EVM's VSYS (VIN, or the battery) goes to the
  slice's own output terminal. It does not connect to J1: [SI1] has the Loaf
  as the only source on pins 2 and 9, through a barrel jack with no fuse or
  reverse protection, and [SI2] keeps that model.
- **Logic.** The AP63205 5 V buck and the Nano run from bus +12V, so I²C
  works with no panel or battery.
- **Stop.** E_STOP LOW, or an open line, turns Q2 on and disables charging.
  VSYS stays live from the battery through Q104. The open-line case relies on
  R121 (100 kΩ) and on nothing else pulling the line up, as SI1 requires.
  The DCMT and RLHT firmware's internal pull-up on that pin breaks it for
  any stack they are in (bread-infra issue #20).
- **Status.** The EVM's STAT LEDs (D4/D5, R20/R21) become 10 kΩ pull-ups to
  5 V, read by the Nano on D6/D7.
- **Battery fuse.** F201 in series with battery + at J201, for a reversed or
  shorted pack when the protector is left off. A 10 A MINI blade fuse in a holder, so
  that it can be changed without soldering.
- **Mechanics.** The EVM's terminal blocks, jumpers and 3 × 3 in, 4-layer
  board become the slice format. Test points stay only where they would be
  probed. From the [EVM] layout guideline (p.9) the board keeps thermal pad
  vias to GND, Kelvin sense at SRP/SRN, decouplers at their pins and the
  input capacitors beside Q1. It does not split power and signal ground:
  there is one GND net, an F.Cu pour over a B.Cu plane, with six GND
  vias each at Q1's low-side source and at C1, and eight at C2.

## Cell protection: BQ7791501, fit or leave off

Bare cells need protection the charger does not give. A BQ77915 block
follows [PROT] §10.2 (pp.39–42), wired for three cells: CCFG to the 3-cell
level ([PROT] p.11) and the unused VCx pins shorted to the highest unused VCx
pin ([PROT] §11, p.44). It drives two low-side N-FETs on the battery negative.
For a pack with its own BMS the block is left unpopulated and a 0 Ω link
(R217) bridges the FETs.

Variant BQ7791501 ([PROT] p.3 Table 6-1): OV 4.25 V, UV 2.8 V, OCD1 35 mV,
OCD2 60 mV, SCD 120 mV, OCC 20 mV. Its OV is too close to the EVM's 12.58 V
charge: with 1 % divider resistors the worst case reached 4.30 V per cell.
The charge voltage is therefore 12.25 V (4.082 V per cell, 4.156 V worst
case with VFB leakage), 94 mV under OV for balanced cells. A 493 k 0.1 %
resistor in one piece gave 12.45 V, but its worst case with drift was 4.206 V
per cell and no JLC part matches it; the lower voltage costs some capacity.
That margin is per cell on average only: the BQ7791501 balances when
cells differ by its 100 mV step ([PROT] Table 9-2, VSTART 3.8 V), so the
highest of three cells can sit up to about 67 mV above the average,
about 4.22 V, and OV accuracy is −28/+26 mV from 0 to 60 °C ([PROT]
electrical characteristics, ±10 mV only at 25 °C). A badly unbalanced pack
can still trip OV near the end of charge. That stops charging, which is
safe; balancing then narrows the spread.

Sense resistor: OCC 20 mV must not trip at the 2 A charge current; 5 mΩ puts
OCC at 4 A, OCD1 at 7 A, OCD2 at 12 A and SCD at 24 A, nominal.

## Current limits

The trip points over the ±20 % detection accuracy ([PROT] 8.5, −40 to 85 °C),
and R206's 1 % and 110 ppm/°C over 60 K:

| Trip | Least | Nominal | Most |
| --- | --- | --- | --- |
| OCC | 3.1 A | 4 A | 4.9 A |
| OCD1 | 5.5 A | 7 A | 8.5 A |
| OCD2 | 9.4 A | 12 A | 14.6 A |
| SCD | 18.9 A | 24 A | 29.3 A |

OCC clears the 2.08 A maximum charge current. OCD1's least trip sets the
rating: 5 A continuous, 10 % under it. OCD1 and OCD2 act after 180 ms (155 to
205 ms), SCD after 0.96 ms (0.53 to 1.45 ms) ([PROT] Table 6-1 and 8.5). The
FETs, the shunt and the copper are sized for the 8.5 A that OCD1 may let
through for good. F201 is not: see below.

**FETs.** Q201 (discharge), Q202 (charge) and Q104 (battery to VSYS) are
CSD18512Q5B, 40 V, one die each (TI SLPS624A). RDS(on) is 1.6 mΩ maximum at
10 V and 2.3 mΩ at 4.5 V. The BQ77915 drives at least VDD − 1.5 V ([PROT]
8.5), 6.9 V at the 8.4 V cut-off; I take 1.8 mΩ there. Junction temperature
with the 125 °C/W minimum-pad maximum and Fig. 8 for the rise with temperature
(TI gives 125 °C/W on 2 oz copper; this board is 1 oz, with more area than the
minimum pad, so it is a guide):

| Air | 5 A | 8.5 A |
| --- | --- | --- |
| 25 °C | 31 °C | 43 °C |
| 40 °C | 46 °C | 59 °C |
| 60 °C | 66 °C | 80 °C |

The common drain has 92 mm² of F.Cu and Q104's drain about 200 mm². The drains
have no thermal vias: the B.Cu under them is the GND plane, and an island
there would cut it to save a degree or two.

**Gate drive.** Ciss is 7.1 nF at most, inside the 10 nF load the BQ77915's
rise and fall times are given for ([PROT] 8.5). R209 and R211 are 10 kΩ, against
4.5 kΩ and 1 kΩ in TI's table, which tells the designer to set both for the rise
and fall time wanted ([PROT] 8.3, Table 10-1; TI also shows 1 MΩ for the CHG
gate). I chose 10 kΩ for the hard short below. The other runs of
`hardware/sim/hard_short.py` (turn-on, trips, panel) give what it costs:

- *Normal running.* R210 (1 MΩ) takes 1 % and R212 (3.3 MΩ) 0.4 % of the gate
  voltage: 6.9 V instead of 6.94 V at a 9 V pack. The FET's 100 nA of gate
  leakage drops 1 mV.
- *OCD1 and OCD2.* At 8.5, 15 and 29 A Q201 turns off about 65 µs later, after
  a delay of 180 ms, and heats by 3 °C at most.
- *Turn-on.* Into the board's own capacitors, or 5 A with up to 4700 µF, the
  FETs heat by less than 5 °C and stay under a third of TI's 100 µs curve
  (SLPS624A Fig. 10). An added 2200 µF draws more than SCD's least
  trip for about 0.4 ms, against its least delay of 0.53 ms, so more than that
  can trip SCD, with either resistor.
- *Charge FET with a failed charger.* With 28 V behind a shorted Q101 and 4.9 A,
  Q202 blocks in 7.5 to 11 ms instead of 4 to 8 ms and heats by 25 °C, at 83 %
  of TI's 10 ms curve with either resistor. R212 sets most of that time.
  An OV trip in normal charging costs nothing.
- *Load detection and recovery* go through R213 and do not change.

A lower R209 is not enough: at 8.2 kΩ the stiffer pack below passes 40 V with
3 µH, and at R211 = 4.7 kΩ Q202's gate still passes 20 V there. Those two are
estimates from runs of the same model that are not in the repo.

**Hard short: better, but still not shown to be safe.** `hardware/sim/hard_short.py`
models it in ngspice: a 12.2 V pack behind 55 mΩ, my own fit of TI's FET sheet,
and U201 as a delay and two drivers. The current is about 165 A. The short pulls
the VBAT node down to about 3 V, so U201 lives on C205 through R205 (1 kΩ) until
SCD acts. C205 was 1 µF, which TI recommends; it is now 10 µF.

With 3 µH of battery lead, typical part at 0.96 ms / worst part at 1.45 ms:

| | 1 µF, 4.53 k, 1 k | 10 µF, 4.53 k, 1 k | 10 µF, 10 k, 10 k (fitted) |
| --- | --- | --- | --- |
| U201's VDD | 6.1 / 5.7 V | 10.2 / 7.6 V | 10.2 / 7.5 V |
| VGS of Q201, still on | 4.6 / 3.6 V | 8.7 / 5.3 V | 8.7 / 5.3 V |
| Q201's junction rise before turn-off | 9 / 53 °C | 7 / 12 °C | 7 / 12 °C |
| Q201's highest junction rise | 49 / 77 °C | 48 / 52 °C | 42 / 46 °C |
| Highest VDS of Q201 (limit 40 V) | avalanche | avalanche | 27 / 30 V |
| Lowest VGS of Q202 (limit −20 V) | −32 / −29 V | −32 / −33 V | −12 / −12 V |
| Q104's rise, in its body diode | 35 / 36 °C | 36 / 46 °C | 37 / 46 °C |

Q202 needs its gate less than it looks: the short runs from its source to its
drain, so its body diode carries what the channel does not.

What the model says about the limits, with the fitted parts:

- **Up to 3 µH at 165 A** VDS stays under 40 V, 35 V with gate capacitances 25 %
  low. At 5 µH it reaches 36 to 39 V, and avalanches with the low capacitances.
- **A stiffer pack**, 25 mΩ and 276 A at turn-off, keeps VDS at 37 V with 3 µH, but
  Q201 heats by 125 °C, over its 150 °C limit in warm air. At 1 µH it heats by
  74 °C, and Q104 by 98 °C.
- **The cell taps** still move against U201's VSS, because of the drop and the
  kick in the negative lead: about −4.5 V during the short and 8 to 10 V at
  turn-off (15 V before), behind R204's 100 Ω. The model puts half the pack's and
  leads' resistance there. VC0's limits are −0.3 and 3.6 V, and the model assumes
  that U201 still works with VC0 outside them.

**Safe operating area.** At 3 µH Q201's turn-off spends about 20 µs above TI's
100 µs curve (Fig. 10), at up to about twice its current, and stays under the
10 µs one. The junction rises above assume an evenly heated die, which that curve
does not. At 1 µH and 165 A it stays under the 100 µs curve, or touches it with the
low capacitances.

Nothing of this is measured. C205 must keep about 1.5 µF of its 10 µF at 12 V
bias to hold Q201 on for 1.45 ms. I have no maker's bias curve, so the model
takes 2 µF at worst, and the bench must check it. 10 µF is outside TI's 1 µF
recommendation; TI states no maximum. The longer time constant costs:

- Power-up: VDD reaches the 4 V POR level in a few ms, then U201 holds both
  drivers off for 5 ms, by when VDD is at least 5.7 V with an 8.4 V pack and
  7.4 V with 12.6 V.
- A real loss of the pack is seen later by up to about 20 ms. UV and open wire
  are read at the cell pins with 1 s and 4.5 s delays, so they do not change.
- Customer test mode needs VDD 8.5 V above VC5 for 50 ms, far longer than the
  capacitor holds VDD up.
- Plugging in the pack puts 13 mA through R205, falling away in some 10 ms.

These runs leave F201 closed. Two more in the same file let it melt: see F201 below. A
current-stepped bench test must settle it.

**Load detection.** After a UV, OCD or SCD trip U201 waits for its LD pin to
fall below 1.25 to 1.35 V. With both FETs off the board's own load pulls GND
up towards VBAT: the two dividers (583 kΩ and 1.15 MΩ), U102 (80 µA) and U101
(15 µA at most). Through R213 and the 200 kΩ inside U201 the dividers alone
leave LD at 1.7 V (8.4 V pack, UV) to 2.3 V (12.6 V), and with the ICs 1.7 to
3.0 V; R209 and R211 play no part. So unplugging the load clears nothing. The
charger does, because it brings GND back to BAT −. Dividers of ten times
the value would not fix it, because U102 still draws. About 22 kΩ from GND to
BAT −, across R217's pads, would bring LD to about 1.1 V, but the ICs would then
go on drawing up to about 0.2 mA from an empty pack after a UV trip. I leave
that for the next layout.

**Ideal diode.** Q104 and U102 (LM74700-Q1, SNOSD17G) replace the EVM's D3. A
PDS1040 dissipates about 3 W at 8.5 A (Diodes DS30538, Fig. 1), which at its
best 50 °C/W is a 150 °C rise. Q104 dissipates about 0.15 W. U102 blocks
reverse current within 0.75 µs and draws 80 µA (130 µA at most).

**D101** stays a PDS1040 and limits PV IN: about 1.1 W at 4 A, a 55 to 104 °C
rise at 50 to 95 °C/W. A panel cannot exceed its short-circuit current, so I
rate the input at 4 A and nothing on the board cuts it.

**F201** covers a short ahead of the protector and is the only cut on the board when the
protector is left off. It is a 10 A MINI blade fuse (Littelfuse 0297010, red) in a
Keystone 3568 holder. It may carry 8.6 A at 40 °C and 8.0 A at 60 °C, from typical
derating curves with a 20 % margin ([FUSE] p.3). At the 5 A rating it has margin. A long
overload near 8.5 A, where OCD1 may not trip, may age or open it in warm air, which fails
safe. [HOLD] gives no current rating and no contact resistance, so the bench must show
that the holder stays cool.

*What F201 can break.* 1000 A at 32 V DC ([FUSE] p.1). A lower voltage is easier to break,
so that holds at 12.6 V. The NANO2 451 I had drawn before breaks 400 A at 32 V DC. The
fault current depends on the pack, its leads and where the short is:

| Pack, leads and F201 | Short at VSYS OUT, through the board (model, 12.2 V) | Short right behind F201 (12.6 V, nothing else in the path) |
| --- | --- | --- |
| 55 mΩ | about 165 A | 229 A |
| 25 mΩ | 276 A at turn-off | 504 A |
| 12.6 mΩ | not modelled | 1000 A, the rating |

F201 itself is 7.42 mΩ cold ([FUSE] p.2), so the rating holds while the pack and its leads
have about 5 mΩ or more. I do not know the pack, so the 55 and 25 mΩ are assumptions. The
fuse at the pack stays required: it also covers the leads.

*Which opens first.* F201's typical melting I²t is 122 A²s ([FUSE] p.2). U201's short trip
acts after 0.53 to 1.45 ms:

| Current | F201 melts after | First to open |
| --- | --- | --- |
| 165 A | 4.5 ms | U201 |
| 276 A | 1.6 ms | U201, with little to spare |
| 290 to 480 A | 1.45 to 0.53 ms | either |
| over 480 A | under 0.53 ms | F201 |

The sheet gives no tolerance for the I²t, so the limits are not sharp. It takes the I²t
from the breaking test, at high current. Its time table (600 % in 0.03 to 0.1 s, p.3)
gives 108 to 360 A²s at 60 A. At a few hundred amperes F201 may be slower than that, so
Q201 may have to cut more.

*What that means for the FETs.* The NANO2's 26.5 A²s melted earlier. `hard_short.py`, runs
`fuse` and `vbat`, compares the two with 3 µH, the fitted parts at their worst, and U201
at 0.53 / 0.96 / 1.45 ms. Junction rise of Q201, over the case:

| Short, pack with leads and fuse | NANO2 451, 10 A | MINI, 10 A |
| --- | --- | --- |
| VSYS OUT, 55 mΩ | 41 / 43 / 9 °C | 41 / 43 / 46 °C |
| VSYS OUT, 25 mΩ | 12 / 12 / 12 °C | **110 / 117 / 125 °C** |
| VSYS OUT, 25 mΩ, 1 µH | – | 57 / 66 / 74 °C |
| right behind F201, 55 mΩ | 52 / 9 / 9 °C | 52 / 56 / 59 °C |
| right behind F201, 25 mΩ | 13 / 13 / 13 °C | **155 / 164 / 44 °C** |

The 25 mΩ include both fuses, so only a strong pack on short leads comes near it, and then
the inductance is low too. The 1 µH row is the run `fuse` with `ltot` set to 1 µH.

So **with a stiff pack Q201 is worse off with the MINI**: the NANO2 melted after 0.35 to
0.45 ms and Q201 never had to cut the current. With the MINI it does, at 38 V with a short
at VSYS OUT, and right behind F201 at 40 V, in avalanche, and about ten times over TI's
100 µs curve. From a warm case both pass its 150 °C limit. Q202 only conducts, and heats
by up to 46 °C at VSYS OUT and 65 °C right behind F201, against 12 to 14 °C. In return
F201 can break the current of nearly any pack: if Q201 fails shorted, F201 is left to
open. I have not shown that nothing else is damaged by then.

*The holder.* The blades are 7.5 mm long and the holder is 7.37 mm high ([FUSE] p.2,
[HOLD]), so their tips can touch the board. Under the holder the top copper therefore
carries only VBAT on one side and BAT+ on the other, with 3 mm bare between them, and no
via and no other track. A tip can land up to 1.3 mm off if the fuse leans by 10°; from a
straight blade it is at least 2.7 mm to copper of any other net. Two rule areas and a
design rule keep it so: DRC fails if another pour comes back under the holder. With the
fuse in, it stands 16.3 mm off the board.

**VSYS OUT.** The panel through D101 (4 A) and the battery through Q104 (up to
8.5 A) add up to 12.5 A at J102, and nothing cuts the sum. 5 A is the rating
for the total.

**Output clamp.** When Q201 opens, or J201 is pulled, under an inductive load, the
load pulls VSYS below ground. In [my model](../hardware/sim/inductive_load.cir), 5 A
in 5 mH takes VSYS to −1.50 V, VCC to −1.48 V and SRP and SRN to −0.98 V, against
−0.3 V for U101 (SLUSA75B, 7.1). At 8.5 A:

| Fitted | VSYS | VCC | SRP, SRN |
| --- | --- | --- | --- |
| D103 | −0.48 V | −0.48 V | −0.11 V |
| D103 and D104 | −0.48 V | −0.28 V | −0.11 V |

D103 (PDS1040, across J102) carries the current. It is rated for 10 A, and 275 A for
8.3 ms. It cannot hold VCC, which follows VSYS through R103 within about 10 µs.
D104 (1N5819HW, at VCC) does, with about 20 mA through R103. The model uses the typical curve
for D103 and the maximum for D104 at 25 °C. The margin on VCC is 0.02 V, and
colder diodes drop more, so the load still needs its own diode.

Both hang on the pack. At 12 V their typical curves give 8 and 11 µA at 25 °C, and
about 0.17 and 0.16 mA at 60 °C, interpolated.

**Reversed connections.** A reversed panel puts its voltage plus VSYS across
D101: 28 V and 12.6 V make 40.6 V, over its 40 V. A reversed pack is not proven
safe: with the protector fitted the FETs' state and the currents through
U201's and U101's pins are not worked out, and without it only F201 acts.

The narrowest copper in the battery path is about 3 mm, between R206 and Q201; it was
1.6 mm there, and 2.2 mm between F201 and Q104. I solved the current's spread in each pour
on a 0.05 mm grid. Where it crowds most, off the pads, it is as dense as in an even strip
of 2.4 mm. By Onderdonk's formula such a strip of 1 oz copper melts at about 570 A²s
(before: 1.5 mm and 220 A²s). F201's 122 A²s heat it by about 110 °C.

## Open

- The pack itself: its resistance and its short-circuit current are not known. A stiff
  one can cost Q201 in a hard short, as F201 shows above.

- The bench tests in the [README](../README.md#bench-tests), first of all the
  temperatures and the hard short (#7).
- Capacitance of C205 at 12 V bias.
- Next layout: a bleed for the load-detect pin, and a clamp from VBAT to BAT −
  for the cell taps and longer leads.
- Stock of every part before an order. On 2026-12-23 JLC had 51 of U201
  (BQ7791501, C2876947) and 100 of Q101 (SI7288DP, C126988): enough for a
  small batch only.
