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
| [PROT] | BQ77915 datasheet, SLUSCU0L (rev. August 2023) |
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

## Charger: the EVM, one value changed

Values from the [EVM] BOM (p.10) and schematic (p.17):

| Function | Parts | Value | Check |
| --- | --- | --- | --- |
| Charge voltage (VFB) | R10 + R13 / R15 | **30.1 k + 453 k, 1 % / 100 k, 0.1 %** (EVM 0 + 499 k / 100 k, 1 %) | 2.1 V × (1 + 4.831) = 12.25 V, 4.082 V/cell ([DS] p.12 eq. 1). Worst case (VFB 2.1 V +0.5 %, resistor tolerances, 100 nA VFB leakage, [DS] p.6): 12.47 V, 4.156 V/cell. With 100 ppm/°C on R10 and R13 and 25 ppm/°C on R15 over 60 K, all opposed: 4.18 V/cell, under the 4.20 V cell limit. The EVM values reach 4.30 V/cell. Checked in `hardware/sim/`. |
| MPP voltage | R17 / R19 | 499 k / 36 k | 1.2 V × (1 + 13.86) = 17.83 V ([DS] p.14 eq. 2) |
| Charge current | R6 | 20 mΩ, WSLP1206 | 40 mV / 20 mΩ = 2.0 A ([DS] p.14 eq. 3) |
| Inductor | L1 | 10 µH, IHLP2525CZ: 7 A saturation, 3 A for a 40 °C rise | [EVM] p.10. Peak 2.9 A at 28 V in, 8 µH, 510 kHz and 2.08 A |
| Switches | Q1 | SI7288DP dual N-FET, 40 V | [EVM] p.10 |
| Input block / system path | D1, D3 | PDS1040-13, 10 A 40 V | [EVM] p.10 |
| Bootstrap | D2 | ZLLS350, REGN → BTST | [EVM] p.17, [REV-A] |
| TS network | R9 / R12 | 5.23 k / 30.1 k, 103AT NTC | [EVM] p.10, [DS] p.17 eq. 7–8 |
| Disable | Q2 | 2N7002 pulls MPPSET low | [EVM] p.3 Table 2 (JP4); [DS] p.7 V_MPPSET_CD 75 mV |

Accuracy: charge voltage ±0.5 % ([DS] p.1), charge current ±3 %, MPPSET
±0.6 % ([DS] pp.6–7).

The [REV-A] findings are answered by the EVM values themselves: bootstrap
diode REGN → BTST with the capacitor to PH, a 20 mΩ sense resistor for 2 A,
a 7 A inductor, 10 A Schottkys, and copper sized for the charge current.

### Changes from the EVM

- **Load path.** The EVM's VSYS (VIN, or the battery through D3) goes to the
  slice's own output terminal. It does not connect to J1: [SI1] has the Loaf
  as the only source on pins 2 and 9, through a barrel jack with no fuse or
  reverse protection, and [SI2] keeps that model.
- **Logic.** The AP63205 5 V buck and the Nano run from bus +12V, so I²C
  works with no panel or battery.
- **Stop.** E_STOP LOW, or an open line, turns Q2 on and disables charging.
  VSYS stays live from the battery through D3. The open-line case relies on
  R121 (100 kΩ) and on nothing else pulling the line up, as SI1 requires.
  The DCMT and RLHT firmware's internal pull-up on that pin breaks it for
  any stack they are in (bread-infra issue #20).
- **Status.** The EVM's STAT LEDs (D4/D5, R20/R21) become 10 kΩ pull-ups to
  5 V, read by the Nano on D6/D7.
- **Battery fuse.** F201 in series with battery + at J201, for a reversed or
  shorted pack when the protector is left off.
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
per cell and no JLC part matches it; the lower voltage costs some capacity. That margin is per cell on average only: the BQ7791501 balances
when cells differ by its 100 mV step ([PROT] Table 9-2, VSTART 3.8 V), so
the highest of three cells can sit up to about 67 mV above the average,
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

OCC clears the 2.08 A maximum charge current. OCD1 is above what the FETs can
carry. Q201 has both 19 mΩ (maximum, 25 °C) FETs in series in one PowerPAK
SO-8, 80 °C/W at steady state on 1 in² of copper (Vishay 65366, p.1, and the
RDS(on) curve on p.3). Junction temperature, worst part:

| Air | 2 A | 3 A | 4 A | 5 A |
| --- | --- | --- | --- | --- |
| 25 °C | 38 °C | 57 °C | 94 °C | over 150 °C |
| 40 °C | 54 °C | 75 °C | 117 °C | over 150 °C |
| 60 °C | 76 °C | 100 °C | 150 °C | over 150 °C |

The board gives Q201's drains 22 mm² of copper, so the real figures are higher.
D103 carries the same current: about 0.75 W at 3 A and 1.5 W at 5 A (Diodes
DS30538, Fig. 1), at 50 to 95 °C/W. I rate the board at 3 A continuous, which
leaves 84 % under OCD1's least trip. An overload from 3 to 8.5 A is not cut by
the protector or by F201 (10 A), so the VSYS lead needs its own fuse. 5 A needs
two single FETs of a few milliohms in place of Q201, with more copper.

## Open

- F201's breaking capacity at 12.6 V DC against the pack's fault current (#8).
- The over-current trip and Q201, for more than 3 A (#7).
- Stock of every part before an order: JLC had 51 of U201 on 2026-12-23.
