#!/usr/bin/env python3
"""Estimate a hard short at VSYS OUT: what U201's gate drive and the battery FETs see until SCD acts.

My own model, for comparing parts, not a proof: it is not TI's, and nothing here has been measured.

- Pack 12.2 V behind 55 mohm of cells, leads and fuse, and 1 to 5 uH of lead, half in each lead. F201 never opens.
- FET fitted to TI's CSD18512Q5B sheet (SLPS624A): Figs. 3 and 7 (channel), 5 (capacitances), 9 (body diode),
  1 (ZthJC, 0.9 C/W), BVDSS at its 40 V minimum. Junction rises are over the case.
- U201 from SLUSCU0L: gate output VDD less 0.75 V (typ) or 1.5 V (worst, VFETON), DSG 18 ohm on and 16 ohm off,
  CHG 2 kohm on and 500 ohm off, SCD delay 0.53 / 0.96 / 1.45 ms.
- U102 is off (its anode is under 2.2 V to PACK-), so Q104 carries the short in its body diode.
- C205 is what is left at about 12 V bias: 0.85 / 0.6 uF of the 1 uF part, 4 / 2 uF of the 10 uF part (typ / worst).
  Those are assumptions: I have no maker's bias curve. "worst" also takes the FET's highest threshold.
- "low C": gate capacitances 25 % down. "stiff": 25 mohm of pack, leads and fuse, about 285 A.
- The first two sets of parts are what the board had before: C205, R209, R211.

Usage: python3 hardware/sim/hard_short.py            (needs ngspice on PATH)
       python3 hardware/sim/hard_short.py --deck     (write build/hard_short.cir and stop)
       python3 hardware/sim/hard_short.py --log      (tabulate build/hard_short.log from an earlier run)
"""

import re
import subprocess
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parents[2] / "build"
TF = 20e-6  # time of the short
TAIL = 0.3e-3

TYP = {"drop": 0.75, "dvt": 0, "tscd": 0.96e-3}
WORST = {"drop": 1.5, "dvt": 0.6, "tscd": 1.45e-3}
PARTS = [  # name, C205 left at 12 V (typ, worst), R209, R211
    ("1u 4.53k 1k", 0.85e-6, 0.6e-6, 4530, 1000),
    ("10u 4.53k 1k", 4e-6, 2e-6, 4530, 1000),
    ("10u 10k 10k", 4e-6, 2e-6, 10000, 10000),
]
CASES = [
    (f"{name} {corner} {lead * 1e6:.0f} uH", {"c205": c, "r209": r209, "r211": r211, "ltot": lead, "kc": 1, "rsrc": 0.0275} | base | extra)
    for name, typ, worst, r209, r211 in PARTS
    for corner, c, base, extra in (("typ", typ, TYP, {}), ("worst", worst, WORST, {}), ("low C", worst, WORST, {"kc": 0.75}), ("stiff", worst, WORST, {"rsrc": 0.0125}))
    for lead in (1e-6, 3e-6, 5e-6)
]

MODEL = '''SOLR hard short
.param kc=1 rsrc=27.5m c205=0.85u tscd=0.96m ltot=3u drop=1.5 dvt=0 r209=4.53k bv=40 r211=1k tf=20u vpk=12.2
* pack, leads, fuse: 2 x rsrc and ltot, half in each lead
Vpack pp pm {vpk}
R1 pp a1 {rsrc}
L1 a1 vbat {ltot/2}
L2 0 a2 {ltot/2}
R2 a2 pm {rsrc}
Rsh sns 0 5m
* U201 supply
R205 vbat vdd 1k
C205 vdd 0 {c205}
Icc vdd 0 15u
* U201 drivers: DSG 18 ohm on, 16 off; CHG 2k on, 500 off. Off at tf+tscd or below 3.25 V.
Bon on 0 V = (time<{tf}) ? 1 : ((time<{tf+tscd}) && (V(vdd)>3.25) ? 1 : 0)
Btg tg 0 V = min(max(V(vdd)-{drop},0),12)
Bdsg dsgo 0 I = V(on)>0.5 ? (V(dsgo)-V(tg))/18 : V(dsgo)/16
Bchg chgo 0 I = V(on)>0.5 ? (V(chgo)-V(tg))/2k : V(chgo)/500
Cdp dsgo 0 20p
Ccp chgo 0 20p
R209 dsgo dsg {r209}
R210 dsg sns 1meg
R211 chgo chg {r211}
R212 chg pk 3.3meg
XQ201 d dsg sns tj1 FET
XQ202 d chg pk tj2 FET
* Q104: U102 off, body diode only
XQ104 vsys vbat vbat tj4 FET
Rcu vsys f1 3m
C107 vbat gx 8u
Rc7 gx pk 5m
C101 vsys gy 15u
Rc1 gy pk 5m
Bsh f1 pk I = time>{tf} ? (V(f1)-V(pk))/2m : (V(f1)-V(pk))/1meg
.subckt FET dx g s tj
Rd dx d 1m
Btc tc 0 V = min(max(V(tj),-50),300)
Bov ov 0 V = 0.05*(max((V(g,s)-({2.49+dvt}-0.0055*V(tc)))/0.05,0)+ln(1+exp(-abs((V(g,s)-({2.49+dvt}-0.0055*V(tc)))/0.05))))
Bch d s I = 231*V(ov)*V(ov)*tanh(2*V(d,s)/(V(ov)+1e-3))/(1+0.005*V(tc))
Db s d DB
.model DB D(IS=2.6e-10 N=1.1 RS=0.8m BV={bv} IBV=10m CJO=600p)
Cgs g s {5.2n*kc}
Cgd d g Q = '{kc}*(0.25n*V(d,g) - 1n*(max(-(V(d,g)-0.3)/0.5,0)+ln(1+exp(-abs((V(d,g)-0.3)/0.5)))))'
Bp 0 p1 I = V(dx,s)*I(Vm)
Vm mm 0 0
Bi 0 mm I = (V(dx,d)/1m)
* ZthJC: 0.9 C/W x Fig. 1 (Foster fit)
R1 p1 p2 13.05m
C1 p1 p2 {1e-5/13.05m}
R2 p2 p3 15.0m
C2 p2 p3 {1e-4/15.0m}
R3 p3 p4 142m
C3 p3 p4 {1e-3/142m}
R4 p4 p5 439m
C4 p4 p5 {5e-3/439m}
R5 p5 0 326m
C5 p5 0 {2e-2/326m}
Et tj 0 p1 0 1
.ends
.nodeset v(vbat)={vpk} v(vdd)={vpk} v(vsys)={vpk} v(f1)={vpk} v(dsg)=10.7 v(chg)=10.7
.options method=gear reltol=2e-3 abstol=1u vntol=100u itl4=100 gmin=1e-9
.save v(vdd) v(dsg) v(chg) v(sns) v(pk) v(d) v(tj1) v(tj2) v(tj4) v(vbat) v(vsys) v(pm) i(L1)
'''

COLUMNS = ["VDD", "VGS Q201", "VGS Q202", "VDS Q201", "I off", "VDSmax", "VGSmin Q202", "dT Q201 a", "dT Q201 b", "dT Q104", "E mJ", "pack- max"]


def deck() -> str:
    lines = [".control", "set numdgt=5"]
    for i, (_, case) in enumerate(CASES):
        off = TF + case["tscd"]
        at = f"{off - 1e-6:.7g}"
        lines += [f"alterparam {k}={v}" for k, v in case.items()]
        lines += [
            "reset", f"tran 0.5u {off + TAIL:.7g} 0 1u",
            "let vgs1=v(dsg)-v(sns)", "let vgs2=v(chg)-v(pk)", "let vds1=v(d)-v(sns)", "let p1=vds1*i(L1)",
            f"meas tran a find v(vdd) at={at}", f"meas tran b find vgs1 at={at}", f"meas tran c find vgs2 at={at}",
            f"meas tran dd find vds1 at={at}", f"meas tran e find i(L1) at={at}", "meas tran f max vds1",
            "meas tran g min vgs2", f"meas tran h find v(tj1) at={at}", "meas tran ii max v(tj1)", "meas tran j max v(tj4)",
            f"meas tran k integ p1 from={off:.7g} to={off + TAIL * 0.95:.7g}", "meas tran l max v(pm)",
            f"echo CASE {i} $&a $&b $&c $&dd $&e $&f $&g $&h $&ii $&j $&k $&l", "destroy all",
        ]
    return MODEL + "\n".join(lines + ["quit", ".endc", ".end", ""])


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    BUILD.mkdir(exist_ok=True)
    log = BUILD / "hard_short.log"
    if mode != "--log":
        (BUILD / "hard_short.cir").write_text(deck(), encoding="utf-8")
        if mode == "--deck":
            return 0
        subprocess.run(["ngspice", "-b", "-o", log.name, "hard_short.cir"], cwd=BUILD, check=True, stdout=subprocess.DEVNULL)
    rows = re.findall(r"^CASE (\d+) (.*)$", log.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
    print(f"{'C205 R209 R211, corner, lead':28}" + "".join(f"{c:>12}" for c in COLUMNS))
    for i, values in rows:
        v = [float(x) for x in values.split()]
        v[10] *= 1e3
        print(f"{CASES[int(i)][0]:28}" + "".join(f"{x:12.2f}" for x in v))
    if len(rows) != len(CASES):
        print(f"error: {len(rows)} of {len(CASES)} cases in {log}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
