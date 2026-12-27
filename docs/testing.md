---
title: "Testing"
description: "First power-up and results."
---

# Testing

The board is not built, so nothing has been measured. If a step fails, switch off, do what it says, and
repeat it before you go on. **No lithium pack goes on during this page:** a bench supply stands in for it.

- **Sketch:** steps 1 to 3 need none. From step 4 on use the one in [`firmware/`](../firmware/). It has not
  run on a board yet. From the repo's root, `pio run -d firmware -t upload` builds it and loads it. Then
  `pio device monitor -d firmware` shows what it prints, at 115200 baud. Opening the monitor usually resets
  the Nano, which changes nothing on the board: the Nano switches nothing here, and the sketch takes no
  commands.
  - It prints one line a second:

    ```text
    D2=1 D6=0 D7=1 A0=568 A1=324
    ```

    D2 is 0 in a stop. D6 is 0 while it charges, D7 when the charge is complete. A0 is the panel, A1 the
    battery, both in ADC counts, 1023 at the Nano's +5V. The counts in the steps are for USB alone, 4.3 to
    4.9 V.
  - On the desk, with the Nano alone, every input is open, so any values are right: only the line has to
    come. In the board, on USB alone and with nothing connected, it shows D2=0, D6=1, D7=1, and A0 and A1
    near 0.
  - The LED is blue for the first second, then red while D2 is 0, else green. Without the stop lead red is
    right. It shows the stop line, not the charger.
- **You need** a Nano; two bench supplies whose minuses are separate: **PV** (0 to 28 V, 2 A) and **BAT** (0
  to 13 V, 4 A). A meter; an oscilloscope; 1 kΩ on two clip leads, the **stop lead**; 10 kΩ on two clip
  leads, the **clear lead**; three 47 Ω, 1 W, 1 %; two of the Loaf page's 8.2 Ω, 50 W on a metal plate, side
  by side as **the 4.1 Ω**, and a switch for 5 A DC; two 10 kΩ, 1 % in 2-pin JST PH plugs, which stand in
  for the NTCs at 25 °C; a 4-pin JST XH plug with leads; an infrared camera or a thermocouple.
- **What can hurt:** the 4.1 Ω and its plate burn fingers. A reversed supply can destroy the board. Take
  rings and watches off. Wear safety glasses.
- **Two grounds.** **GND** is TP105, J101 −, J102 − and J1 pins 1, 5 and 10. **BAT-** is J201 pin 1, J202
  pin 1 and BAT's minus. Joined, they bypass the protector. The computer earths GND through USB, so check
  first, with the supplies plugged in and their outputs off, that BAT's minus reads open to its earth
  terminal and to PV's minus. The oscilloscope's ground goes only to GND. Never join the minuses of PV and
  BAT.
- **"Switch off"** means: stop lead off, PV down to 0 V and off, the load's switch open, BAT off, USB out.
  J102 falls under 1 V.
- **If something smokes or gets hot: BAT and PV first, at their output switches, then USB.** The e-stop only
  stops charging, and charging starts again by itself when the stop is released. J102 stays live from the
  battery and from the panel.
- **Always raise PV from 0,** and connect it switched off: a live plug rings far above its voltage.

## Before power

1. **Look.** Lay the board on something that does not conduct, Nano out. R217 is empty. JP101 and JP102 are
   bridged at 1-2. F201 holds a **red 10 A** MINI fuse, pushed home; any other fits too, and is wrong. The
   bands of D101 to D104 are as on the silkscreen. Q104, Q201 and Q202: solder on every pin, no bridges.
2. **Measure,** meter on ohms. A climbing reading can take a minute.

   | Red lead | Black lead | Good | If not |
   | --- | --- | --- | --- |
   | J1 pin 2 (12V) | GND | climbs above 10 kΩ | near 0: a short |
   | +5V (socket, 5V) | GND | climbs above 1 kΩ | near 0: a short near U1, L1 or D1 |
   | U1 pin 1 (back, at `*`), on the pin itself | +5V | under 1 Ω | open: solder it. Without it +5V follows the 12 V |
   | J101 + | GND | climbs above 10 kΩ | near 0: a short |
   | J102 + | GND | climbs above 10 kΩ | near 0: a short, or D103 or D104 reversed |
   | J201 BAT+ | each of the two test points on top of the fuse F201 | under 1 Ω | open: the fuse, or its holder's pins |
   | either test point of F201 | GND | climbs above 10 kΩ | near 0: pull the fuse. If that clears it, a blade touches the board |
   | either test point of F201 | BAT- | climbs above 10 kΩ | near 0: the same, or a short at C205 or U201 |
   | GND, then again with the leads swapped | BAT- | climbs above 10 kΩ both ways | near 0: R217 is bridged, or Q201 or Q202 is shorted. The protector would do nothing |

## First power

Use BAT for this, at 12 V. Minus to J1 pin 1 ("GND", the end toward J103), plus to J1 pin 2 ("12V"), **limit
0.2 A**. Check the polarity at the wire ends first. Pin 3, beside the plus, is the bus clock: 12 V must not
touch it. All other connectors are empty.

3. Nano out. Set 6 V and switch on: +5V stays near 0 V. Raise it slowly to 12 V: +5V comes at 7.1 to 8.1 V
   and reads 4.95 to 5.10 V, and under 0.05 A flows. Lower it: +5V goes at 6.1 to 7.4 V.
   - +5V above 5.2 V: off at once, then check U1's pin 1. Other values: R2, R3, U1 and L1.

## USB and 12 V together

4. Switch off and put the Nano in, its USB socket over the word "USB". USB in, 12 V off: +5V reads 4.3 to
   4.9 V (calculated). Oscilloscope on +5V, single shot, trigger at 5.3 V. Set 12 V and switch it on: the
   peak stays under 5.5 V. Switch it off, wait 10 s, and repeat with the trigger halfway between the two
   readings of +5V: it must fire, or the first result proves nothing. Load the sketch: it prints D2 = 0, and
   the LED is red, as the stop line is open.
   - Above 5.5 V: check R2 and R3. D2 = 1: check U202 and R4. Nothing goes on until that is found. LED dark:
     check D1.
   - In both cases switch off and take the wires off J1. From here on USB feeds the Nano.

## Functions

**The charger alone.** J201 and J202 are empty, a 10 kΩ plug is in J103, USB is in.

5. PV to J101: plus to "+", minus to "−", limit 0.2 A. Raise it from 0 to 20 V, stop lead not connected.
   Against GND: J102 + reads 19.4 to 19.8 V, JP102's pad at the arrow 3.27 to 3.33 V, TP103 1.91 to 1.98 V,
   A0 2.5 to 2.7 V, and TP102 under 0.075 V. The sketch prints A0 = 520 to 645.
   - J102 at 0 V: PV reversed, or D101. TP103 off: J103's plug, R109, R112. TP102 higher: Q102, Q103; the
     stop does not work.
6. Clip the stop lead from the Nano's 5V pin through its 1 kΩ to J1 pin 6 ("ESTOP"), and check that it
   touches no other pin. D2 = 1, the LED is green, and TP102 reads 1.32 to 1.37 V. The charger looks for a
   battery: J201 BAT+ against GND swings between about 9 and 12 V, every second or two. **It never passes
   12.6 V** on the oscilloscope.
   - Above 12.6 V: never connect a pack. Check R110, R113 and R115. No swing: U101, Q101, L101 and R106.
   - Then switch off, PV off J101.

**The protector alone.** Solder the three 47 Ω in series and take the XH leads from their ends and joints:
pin 1 ("B-") at the bottom, then "1+", "2+", "3+" at the top. BAT's plus goes to the top and to J201 **BAT+,
the screw nearer VSYS**, its minus to the bottom and to BAT-. Plug the second 10 kΩ into J203. Limit 0.2 A.
First leave J202 unplugged: raise BAT to 11.4 V and measure the XH plug from pin 1: about 3.8, 7.6 and 11.4
V on pins 2, 3 and 4. Lower BAT to 0 and switch it off. Then plug it in. With everything connected, USB in
and BAT still off, measure with the **red lead on BAT-** and the black on GND: above 10 kΩ. Near 0:
something joins the two grounds; find it first. With the leads the other way round the charger's diodes
conduct through the 47 Ω: that reads low and is no fault.

7. Raise BAT from 0 to 11.4 V. Each 47 Ω has 3.7 to 3.9 V. J102 may stay near 0 V: the protector saw the low
   voltage on the way up and waits. **Clear it:** hold the clear lead from GND to BAT- for 5 s, and take it
   off again, each time: it joins the two grounds. J102 then reads within 0.1 V of BAT, and GND to BAT-
   reads under 0.01 V.
   - J102 stays off: check J203's plug, the taps' order, U201, Q201 and Q202.
8. **Limits.** Lower BAT slowly: J102 goes off when the lowest 47 Ω has 2.75 to 2.85 V. Back at 11.4 V it
   stays off until you clear it. Then raise BAT, never above 13 V: when the highest 47 Ω has 4.22 to 4.28 V,
   GND to BAT- jumps to about 0.5 V (calculated). It may come and go. Back at 11.4 V it returns to 0 by
   itself.
   - No jump at 4.3 V, or J102 on below 2.7 V: a pack would not be protected. Check R201 to R204 and U201.
9. **Its NTC.** Pull the plug out of J203: J102 goes off after about 5 s. Plug it in: J102 comes back, or
   after clearing.
   - If J102 stays on: check R218, which must be empty, and R215.
10. **A load.** Switch off. The 4.1 Ω from J102 + through the open switch to J102 −. Limit 4 A, BAT to 11.4
    V, clear, clear lead off. Close the switch: about 2.8 A flows, and J102 is within 0.15 V of J201. Open
    it after a minute.
    - More drop: read across the two test points of F201. Above 0.05 V it is the fuse. Otherwise a bad joint
      at Q104, Q201, Q202, F201's holder or J201.

**Both together.** Switch off. The 4.1 Ω now goes straight across BAT's own terminals, without the switch
and not to the board, because a bench supply cannot take the charge current. It stays on whenever PV is on.
**Every start from here on:** USB in, BAT to 11.4 V, limit 4 A: it shows about 2.8 A. Clear, clear lead off.
Stop lead on. Only then PV, from 0.

11. PV on J101, limit 0.5 A, up to 20 V, stop lead on: D6 = 0, PV is pulled down to 17.4 to 18.8 V and holds
    there, and BAT's current falls by about 0.7 A (calculated). That is the panel regulation. Then limit 2
    A: PV is back at 20 V and gives about 1.3 A (calculated), and BAT shows 1.9 to 2.1 A less than before:
    the charge current. A1 = 300 to 365 (calculated, for 11.4 V).
    - PV falls far under 17 V: check R117 and R119. Other current: R106. BAT rises above 11.6 V: PV off, the
      4.1 Ω is loose.
12. **The end of the charge.** Raise BAT slowly: its current climbs back between 12.06 and 12.47 V at J201,
    and then D7 = 0 and D6 = 1. **Stop at 12.5 V.** Lower BAT to 11.4 V: D6 = 0 again.
    - Still charging at 12.5 V: PV off. Never connect a pack. Check R110, R113 and R115.
13. **The charger's NTC.** Pull the plug out of J103: D6 = 1, and BAT's current goes back up. Plug it in: it
    charges again. Then PV down to 0 V: J102 falls from about 19.6 to 11.4 V and stays there.
    - Charging goes on without J103: check JP101. J102 at 0 V: check U102 and Q104.
14. **The highest input.** Switch off. Nothing on J102. Clip the oscilloscope to TP101, its ground to TP105
    with the shortest lead you have: a long one shows peaks that are not there. Start again as in step 11,
    stop lead on, limit 2 A, PV at 20 V: write the peak down. Then raise PV slowly to 28 V, **never
    higher,** and watch the peak on the way. One minute at 28 V: it charges on, and J102 reads 27.4 to 27.8
    V. Then switch off and take the oscilloscope off.
    - Peak at 36 V or more: PV down at once. That is the absolute limit of U101 at this point. Use no panel
      above the voltage where the peak was still under 33 V, my own limit.

## E-stop

15. **Start again as in step 11, PV at 20 V, charging.** Take the stop lead off J1: D2 = 0, the LED is red,
    D6 = 1, and BAT's current goes back up at once. **J102 stays live.** Put it back: green, and **charging
    starts again by itself.** That is the hardware: no sketch can hold it off.
    - Charging goes on: Q102, Q103 and R118. TP102 must be under 0.075 V in a stop.
16. **On a Loaf** with its e-stop wired and no other Slice in it. Switch off and empty J101 to J203, **J202
    before J201**. Seat the Slice with the Loaf off. Loaf on, then USB: D2 = 0 and red with the stop
    pressed, 1 and green when released. USB out **first**, then the Loaf off.

## At its limits

17. **Heat.** Back on the bench, everything off: J201 before J202, the 10 kΩ plugs in J103 and J203. Start
    as in step 11 and charge with 2 A for 30 minutes, or until nothing rises by more than 1 °C in 5 minutes.
    Stay beside it. Read D101, Q101, L101, R106 and U101. **PV off at 90 °C on any of them,** which is my
    limit. A thermocouple goes under insulating tape.
    - In both cases switch off, let the plate cool, and take the 4.1 Ω, the 47 Ω, the plugs and all leads
      off.

**If you have an electronic load** for 40 W, it can replace the 4.1 Ω, in constant current. Connect it with
everything off, plus to J102 + (step 10) or to BAT's plus (from step 11 on). In step 10 set 0 A before you
clear and after every trip, then go up slowly to 2.8 A. Across BAT set 2.8 A before PV comes up. From step
11 on its minus sits on BAT-: it must not be earthed.

**If F201 ever opens,** Q201 may be shorted: the protector then no longer cuts a discharge, although the
board seems to work. With a new fuse, repeat the last row of step 2 and steps 7 and 8 before a pack goes on.

**A board that passes this page is still not ready for** a lithium pack, a panel, more than 3 A, 28 V input
for longer, a short, a reversed connection, or running unattended. The I2C bus is not tested either. The
[bench tests](../README.md#bench-tests) come first.

## Results

| What | Expected | Read | Date |
| --- | --- | --- | --- |
| Board number, sketch, instruments | | | |
| 3: +5V comes, reads, goes | 7.1 to 8.1 V, 4.95 to 5.10 V, 6.1 to 7.4 V | | |
| 4: peak on +5V | under 5.5 V | | |
| 6: BAT+ without a battery, highest | under 12.6 V | | |
| 8: cell voltage at under- and over-voltage | 2.75 to 2.85 V, 4.22 to 4.28 V | | |
| 10: J201 to J102 at 2.8 A | under 0.15 V | | |
| 11: panel regulation, charge current | 17.4 to 18.8 V, 1.9 to 2.1 A | | |
| 12: end of charge at J201 | 12.06 to 12.47 V | | |
| 14: TP101's peak at 20 V / 28 V | under 36 V, better under 33 V | | |
| 17: D101, Q101, L101, R106, U101 | under 90 °C | | |
| 5, 7, 9, 13, 15 and 16: as written | yes | | |
