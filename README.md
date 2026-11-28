<div align="center">
  <!-- Title: -->
  <a href="https://github.com/uwo-fast">
    <img src="https://github.com/uwo-fast/.github/blob/main/branding/FAST%20Logo%20Orange%20on%20White%20Transparent.png" height="100">
  </a>
  <h2><a href="https://github.com/uwo-fast/Slice_SOLR"> Slice SOLR </a></h2>
  <!-- Labels: -->
  <!-- First row: -->
  <a href="https://github.com/uwo-fast/.github/blob/main/collaborating.md">
    <img src="https://img.shields.io/badge/Collaborators-Welcome-lightgreen" alt="Collaborators">
  </a>
  <a href="https://github.com/uwo-fast/.github/blob/main/contributing.md">
    <img src="https://img.shields.io/badge/Contributions-Welcome-lightgreen" alt="Contributions">
  </a>
  <a href="https://www.appropedia.org/Category:FAST_literature_reviews">
    <img src="https://img.shields.io/badge/Appropedia-Lit_Review-white" alt="Appropedia">
  </a>
  <a href="https://certification.oshwa.org/">
    <img src="https://img.shields.io/badge/OSHWA-Incomplete-cc3300?style=flat-square" height="20" alt="OSHWA">
    <!-- img src="https://img.shields.io/badge/OSHWA-Certified-darkgreen?style=flat-square" height="20" alt="OSHWA" -->       <!-- img src="https://img.shields.io/badge/OSHWA-Pending-darkorange?style=flat-square" height="20" alt="OSHWA" -->
  </a>
  <a href="https://osf.io/">
    <img src="https://img.shields.io/badge/OSF-Project-lightblue" alt="OSF">
  </a>
  <a href="https://doi.org">
    <img src="https://img.shields.io/badge/Paper-Unsubmitted-ff0066" alt="Paper">
  </a>
  <!-- Second row: -->
  <br>
  <a href="https://github.com/uwo-fast/Slice_SOLR/blob/main/LICENSE">
    <img src="https://img.shields.io/github/license/uwo-fast/Slice_SOLR" alt="License">
  </a>
  <a href="https://github.com/uwo-fast/Slice_SOLR">
    <img src="https://img.shields.io/github/repo-size/uwo-fast/Slice_SOLR" alt="Repo Size">
  </a>
  <a href="https://github.com/uwo-fast/Slice_SOLR/issues">
    <img src="https://img.shields.io/github/issues/uwo-fast/Slice_SOLR" alt="Issues">
  </a>
  <a href="https://github.com/uwo-fast/Slice_SOLR/network/members">
    <img src="https://img.shields.io/github/forks/uwo-fast/Slice_SOLR?style=social" alt="Forks">
  </a>
  <a href="https://github.com/uwo-fast/Slice_SOLR/stargazers">
    <img src="https://img.shields.io/github/stars/uwo-fast/Slice_SOLR?style=social" alt="Stars">
  </a>
  <!-- Short description: -->
  <h3>Field Solar Power Slice for BREAD.</h3>
</div>


## Introduction
Slice SOLR charges a 3S Li-ion battery from a solar panel in the field. The
charger is TI's BQ24650EVM-639 reference design (BQ24650 synchronous MPPT
buck) on a BREAD S slice, with an optional BQ7791501 protector for bare cells.
The Nano reports charge status and the panel and battery voltages over the
BREAD bus.

## Project Overview

| Item | Value |
| --- | --- |
| Panel | 12 V class, 5–28 V input; MPP regulation at 17.8 V |
| Battery | 3S Li-ion, charge to 12.45 V (4.15 V/cell), 2.0 A |
| Temperature (103AT NTC on J103) | starts a charge from 0.5 to 40.7 °C; continues up to 44.2 °C |
| Protection (BQ7791501) | OV 4.25 V, UV 2.8 V per cell; charge over-current 4 A; discharge 7 A / 12 A / 24 A (short) |
| Power paths | 5 A continuous on battery, VSYS OUT and PV IN (1 oz copper); battery fused (F201, 10 A) |
| Logic | Nano on the bus +12V through an AP63205 5 V buck; works with no sun or battery |
| Board | S, 70 × 100 mm, 2 layers, SI1 bus |

The charge voltage is 12.45 V rather than the EVM's 12.6 V so the charger's
worst case stays under the protector's 4.25 V over-voltage trip
([design study](documentation/design-study.md)).

### Connections

Screw terminals (5.08 mm) on the right edge, top to bottom:

| Ref | Label | Pin 1 | Pin 2 |
| --- | --- | --- | --- |
| J101 | PV IN | PV + | PV − (GND) |
| J102 | VSYS OUT | VSYS | GND |
| J201 | BATTERY | BAT − | **BAT +** |

J201's pin 2 is the positive terminal; the silkscreen marks + and −.

Below the terminals on the same front edge, top to bottom:

- **J202**: cell taps, 3S (JST XH, 4 pin), for the protector.
- **J203**: 103AT NTC for the protector (JST PH, 2 pin), marked NTC on the
  silk; pin 1 (lower) is the NTC, pin 2 BAT−.

On the top edge:

- **J103**: 103AT NTC for the charger (JST PH, 2 pin), on the top edge
  above JP101 and marked NTC on the silk; pin 1 is the NTC, pin 2 GND. Its
  run to the TS network is 7 mm, clear of every power terminal. The
  thermistor cable runs inside the case to the front wire slot.

**VSYS is unregulated.** It follows the panel through D101 (up to the
28 V input, less a diode drop), or the battery through D103 when the panel
is down. It never connects to the bus (J1). A load fed from VSYS, or a Loaf
fed by cable, must accept that range: a 12 V Loaf's 10.0–15.0 V input window
needs a regulator in between.

## Usage

### Basic Usage
1. Connect the battery to J201 (+ on pin 2), its cell taps to J202 and its
   NTCs to J103 and J203.
2. Connect the panel to J101.
3. Drive E_STOP (bus pin 6) HIGH to charge. LOW, or an open line, disables
   charging; VSYS stays live from the battery.

   The open-line stop holds only on a stack that meets SI1's E-stop rule:
   a pull-down on the Loaf and no pull-up on pin 6 anywhere
   ([bread-infra#20](https://github.com/feastorg/bread-infra/issues/20)).
   Today the DCMT and RLHT firmware enables the Nano's internal pull-up on
   that pin, so with either slice in the stack an open line reads HIGH and
   SOLR keeps charging.

The Nano reads:

| Pin | Signal | Meaning |
| --- | --- | --- |
| D6 | STAT1 | LOW while charging |
| D7 | STAT2 | LOW when charge is complete |
| A0 | VIN_SENSE | panel volts × 0.1304 (28 V reads 3.65 V) |
| A1 | VBAT_SENSE | battery volts × 0.1304 (12.45 V reads 1.62 V) |

STAT1 and STAT2 are both HIGH when charging is suspended (temperature,
over-voltage, sleep) or no battery is present.

### Advanced Usage
- **Pack with its own BMS:** leave the protection block (U201, Q201 and
  their parts) unpopulated and fit R217 (0 Ω) to bridge it. J202 and J203
  are then unused.
- **JP101** (TS): 1-2 uses the NTC on J103 (default); 2-3 puts R114
  (10 kΩ) in its place, which reads as 25 °C and so turns off the charger's
  temperature limits.
- **JP102** (TERM_EN): 1-2 enables charge termination (default); 2-3
  disables it.
- **JP1–JP4**: bus links for I2C clock, I2C data, INT and SYNC, closed by
  default.

## Documentation
- [Design study](documentation/design-study.md): requirements, the EVM
  values and every change from them, with datasheet citations.
- SPICE check of the DC set points: `python3 hardware/sim/check.py` from the
  repo root, with `kicad-cli` and `ngspice` on PATH. It covers the divider set
  points, the temperature window, the sense scaling, the trip currents and the
  E_STOP chain; it does not cover switching, loop stability or timers.

## Contributing
[Explain how others can contribute to the project. Include guidelines for submitting issues, pull requests, and any coding standards.]

### Code of Conduct
[Link to the project's code of conduct if available.]

## License
[State the license under which the project is distributed. Include a link to the full license text.]

## Acknowledgements
[Acknowledge any contributors, collaborators, funding sources, or organizations that supported the project.]

## Contact
[Provide contact information for the project maintainer(s) or lead researcher(s). Include an email address or a link to a contact form.]

---

<div align="center">
  <p>
    <img src="https://img.shields.io/badge/Developed_by-UWO--FAST-orange" alt="Developed by UWO-FAST">
    <img src="https://img.shields.io/badge/Powered_by-Open_Source-blue" alt="Powered by Open Source">
  </p>
</div>
