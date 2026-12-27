#!/usr/bin/env python3
"""Estimate a hard short at VSYS OUT, and what the gate resistors chosen for it cost elsewhere.

My own model, for comparing parts, not a proof: it is not TI's, and nothing here has been measured.

- Pack 12.2 V behind 55 mohm of cells, leads and fuse, and 1 to 5 uH of lead, half in each lead. F201 never
  opens, except in the runs fuse and vbat.
- FET fitted to TI's CSD18512Q5B sheet (SLPS624A): Figs. 3 and 7 (channel), 5 (capacitances), 9 (body diode),
  1 (ZthJC, 0.9 C/W), BVDSS at its 40 V minimum. Junction rises are over the case.
- U201 from SLUSCU0L: gate output VDD less 0.75 V (typ) or 1.5 V (worst, VFETON), DSG 18 ohm on and 16 ohm off,
  CHG 2 kohm on and 500 ohm off, SCD delay 0.53 / 0.96 / 1.45 ms.
- U102 is off (its anode is under 2.2 V to PACK-), so Q104 carries the short in its body diode.
- C205 is what is left at about 12 V bias: 0.85 / 0.6 uF of the 1 uF part, 4 / 2 uF of the 10 uF part (typ / worst).
  Those are assumptions: I have no maker's bias curve. "worst" also takes the FET's highest threshold.
- "low C": gate capacitances 25 % down. "stiff": 25 mohm of pack, leads and fuse, 276 A at turn-off.
- The first two sets of parts are what the board had before: C205, R209, R211.
- U201 is assumed to work with its VC0 pin outside its limits: "pack- min" and "max" show how far the pack's
  negative terminal moves against U201's VSS. "over SOA" is Q201's time above TI's 100 us curve (Fig. 10).

Four runs: short (above), turnon (into VSYS capacitance and a 5 A load), trip (OCD1 to SCD currents), panel (28 V
behind a shorted Q101, 4.9 A, Q202 opening; "over 10 ms" is Q202's time above TI's 10 ms curve).

Two more ask who opens first, F201 or U201: fuse (the short at VSYS OUT) and vbat (the same short right behind F201).
F201 is an I2t counter that starts with the short: it melts at the maker's typical value, 122 A2s for the 10 A MINI
(Littelfuse 297 series, revised 2024-09-27) and 26.46 A2s for the 10 A NANO2 451 the board had before. After that it
holds 30 V of arc until the current is gone. The arc voltage is my assumption, and no tolerance is given for the I2t.

Usage: python3 hardware/sim/hard_short.py            (needs ngspice on PATH)
       python3 hardware/sim/hard_short.py --deck     (write build/hard_short_*.cir and stop)
       python3 hardware/sim/hard_short.py --log      (tabulate build/hard_short_*.log from an earlier run)
"""

import re
import subprocess
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parents[2] / "build"
TF = 20e-6  # time of the short, or of turn-on

TYP = {"drop": 0.75, "dvt": 0, "tscd": 0.96e-3}
WORST = {"drop": 1.5, "dvt": 0.6, "tscd": 1.45e-3}
PARTS = [  # name, C205 left at 12 V (typ, worst), R209, R211
    ("1u 4.53k 1k", 0.85e-6, 0.6e-6, 4530, 1000),
    ("10u 4.53k 1k", 4e-6, 2e-6, 4530, 1000),
    ("10u 10k 10k", 4e-6, 2e-6, 10000, 10000),
]
SHORT = [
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
* Q201's current over TI's 100 us safe-area curve (Fig. 10: 400 A to 5 V, 290 A at 7 V, 14.5 A at 40 V)
Bsoa soa 0 V = i(L1)/min(400, min(400*pow(5/max(V(d,sns),0.1),0.956), 290*pow(7/max(V(d,sns),0.1),1.719)))
Bover over 0 V = V(soa)>1 ? 1 : 0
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
.save v(vdd) v(dsg) v(chg) v(sns) v(pk) v(d) v(tj1) v(tj2) v(tj4) v(vbat) v(vsys) v(pm) i(L1) v(soa) v(over)
'''

SHORT_LOAD = "Bsh f1 pk I = time>{tf} ? (V(f1)-V(pk))/2m : (V(f1)-V(pk))/1meg"
DRIVE = "V = (time<{tf}) ? 1 : ((time<{tf+tscd}) && (V(vdd)>3.25) ? 1 : 0)"
RESISTORS = (("4.53k 1k", 4530, 1000), ("10k 10k", 10000, 10000))
BASE = {"c205": 4e-6, "ltot": 3e-6, "kc": 1, "rsrc": 0.0275, "vpk": 12.2}
for text in (SHORT_LOAD, DRIVE):
    assert MODEL.count(text) == 1

Q201 = ["let vds=v(d)-v(sns)", "let vgs1=v(dsg)-v(sns)", "let vgs2=v(chg)-v(pk)", "let p=vds*i(L1)"]


def short(case: dict) -> tuple[list[str], list[tuple[str, str]]]:
    off = TF + case["tscd"]
    at = f"at={off - 1e-6:.7g}"
    return [f"tran 0.2u {off + 0.3e-3:.7g} 0 0.5u", *Q201], [
        ("VDD", f"find v(vdd) {at}"), ("VGS Q201", f"find vgs1 {at}"), ("VDS Q201", f"find vds {at}"), ("I off", f"find i(L1) {at}"),
        ("VDSmax", "max vds"), ("VGSmin Q202", "min vgs2"), ("dT before", f"find v(tj1) {at}"), ("dT Q201", "max v(tj1)"),
        ("dT Q104", "max v(tj4)"), ("E J", f"integ p from={off:.7g} to={off + 0.28e-3:.7g}"),
        ("over SOA", f"integ v(over) from={off:.7g} to={off + 0.28e-3:.7g}"), ("times SOA", f"max v(soa) from={off:.7g} to={off + 0.28e-3:.7g}"),
        ("pack- min", f"min v(pm) from={TF + 0.2e-3:.7g} to={off:.7g}"), ("pack- max", "max v(pm)"),
    ]


def fuse(case: dict) -> tuple[list[str], list[tuple[str, str]]]:
    analysis, measures = short(case)
    end = TF + case["tscd"] + 0.28e-3
    keep = ("VDSmax", "dT Q201", "dT Q104", "times SOA")
    return analysis, [
        ("I max", "max i(L1)"), ("F201 whole ms", f"integ v(whole) from={TF:.7g} to={end:.7g}"), ("I2t", "max v(i2)"),
        *[m for m in measures if m[0] in keep], ("dT Q202", "max v(tj2)"),
    ]


def turnon(case: dict) -> tuple[list[str], list[tuple[str, str]]]:
    return ["tran 0.5u 3m 0 1u", *Q201], [
        ("I max", "max i(L1)"), ("over 18.9 A", f"integ v(trip) from={TF:.7g} to=2.9m"), ("dT Q201", "max v(tj1)"),
        ("dT Q202", "max v(tj2)"), ("over SOA", f"integ v(over) from={TF:.7g} to=2.9m"), ("times SOA", "max v(soa)"),
    ]


def trip(case: dict) -> tuple[list[str], list[tuple[str, str]]]:
    return ["tran 0.2u 1m 0 0.5u", *Q201], [
        ("I", "find i(L1) at=0.19m"), ("VGS Q201", "find vgs1 at=0.19m"), ("VGS Q202", "find vgs2 at=0.19m"), ("VDSmax", "max vds"),
        ("dT Q201", "max v(tj1)"), ("below 1 A at", "when i(L1)=1 fall=last"), ("times SOA", "max v(soa)"),
    ]


def panel(case: dict) -> tuple[list[str], list[tuple[str, str]]]:
    return ["tran 1u 30m 0 5u", "let vds2=v(d)-v(pk)"], [
        ("I", "find i(L1) at=0.9m"), ("VDSmax Q202", "max vds2"), ("dT Q202", "max v(tj2)"), ("below 0.1 A at", "when i(L1)=-0.1 rise=last"),
        ("over 10 ms", "integ v(over2) from=1m to=29m"), ("times 10 ms", "max v(soa2)"),
    ]


def gates(corner: dict, **extra) -> list[tuple[str, dict]]:
    return [(name, BASE | {"r209": a, "r211": b} | corner | extra) for name, a, b in RESISTORS]


FUSES = [
    (f"{name} {2e3 * r:.0f} mohm {t:g} ms", {"c205": 2e-6, "r209": 10000, "r211": 10000, "ltot": 3e-6, "kc": 1, "rsrc": r, "drop": 1.5, "dvt": 0.6, "tscd": t * 1e-3, "melt": melt})
    for r in (0.0275, 0.0125) for t in (0.53, 0.96, 1.45) for name, melt in (("NANO2", 26.46), ("MINI", 122))
]
FUSE = [
    ("R1 pp a1 {rsrc}", "R1 pp a0 {rsrc}\n* F201: I2t in A2s, 1 V each, reset by the start of the short; whole = 1 ms/ms until it melts\n"
     "Bi2 0 i2 I = time>{tf} ? i(L1)*i(L1) : 0\nCi2 i2 0 1\nRi2 i2 0 1e9\n"
     "Bf a0 a1 V = 30*min(max(V(i2)/{melt}-1,0)*50,1)*tanh(i(L1))\nBw whole 0 V = V(i2)<{melt} ? 1000 : 0\n.save v(i2) v(whole)"),
    (".param ", ".param melt=122 "),
]

RUNS = {  # name: (cases, analysis, edits to the model)
    "short": (SHORT, short, []),
    "fuse": (FUSES, fuse, FUSE),
    "vbat": (FUSES, fuse, [*FUSE, (SHORT_LOAD, SHORT_LOAD.replace("f1", "vbat"))]),
    "turnon": (
        [(f"{n} +{c * 1e6:.0f} uF {'5 A' if r < 10 else 'no load'}", k)
         for c, r in ((1e-9, 1e6), (1e-9, 2.4), (1000e-6, 2.4), (2200e-6, 2.4), (4700e-6, 2.4))
         for n, k in gates({"drop": 1.5, "dvt": 0.6}, ltot=1e-6, cext=c, rload=r)],
        turnon,
        [(DRIVE, "V = time>{tf} ? 1 : 0"), (SHORT_LOAD, "Rld f1 pk {rload}\nCxt f1 xx {cext}\nRxt xx pk 20m\nBtrip trip 0 V = i(L1)>18.9 ? 1 : 0\n.save v(trip)"),
         ("v(vsys)={vpk} v(f1)={vpk} v(dsg)=10.7 v(chg)=10.7", "v(vsys)=12 v(f1)=12 v(pk)=12 v(dsg)=0 v(chg)=0"),
         (".param ", ".param cext=1n rload=1e6 ")],
    ),
    "trip": (
        [(f"{n} {i:g} A {v:g} V pack", k) for v, i in ((12.2, 8.5), (12.2, 14.6), (12.2, 29.3), (9.0, 8.5))
         for n, k in gates({"drop": 1.5, "dvt": 0}, vpk=v, rload=(v - 0.7) / i - 0.065)],
        trip,
        [(DRIVE, "V = time<0.2m ? 1 : 0"), (SHORT_LOAD, "Lld f1 yy 3u\nRld yy pk {rload}"), (".param ", ".param rload=1 ")],
    ),
    "panel": (
        [(f"{n} VGS(th) {dvt:+.1f}", k) for dvt in (0, -0.3, 0.6) for n, k in gates({"drop": 0.75, "dvt": dvt})],
        panel,
        [(DRIVE, "V = time<1m ? 1 : 0"), ("V(chgo)/500", "max(V(chgo),0)/500+min(V(chgo)+30,0)/500"),
         (SHORT_LOAD, "Bpv pk vbat I = max(min(4.9,(28-(V(vbat)-V(pk)))/0.5),0)\n"
          "* TI's 10 ms curve: 240 A at 0.85 V, 1.15 A at 40 V\nBso2 soa2 0 V = -i(L1)/(240*pow(0.85/max(V(d,pk),0.85),1.387))\nBov2 over2 0 V = V(soa2)>1 ? 1 : 0\n.save v(soa2) v(over2)")],
    ),
}


def deck(name: str) -> str:
    cases, analysis, edits = RUNS[name]
    model = MODEL
    for old, new in edits:
        assert model.count(old) == 1, old
        model = model.replace(old, new)
    lines = [".control", "set numdgt=5"]
    for i, (_, case) in enumerate(cases):
        setup, measures = analysis(case)
        lines += [f"alterparam {k}={v}" for k, v in case.items()] + ["reset", *setup]
        lines += [f"meas tran m{j} {expr}" for j, (_, expr) in enumerate(measures)]
        lines += [f"echo CASE {i} " + " ".join(f"$&m{j}" for j in range(len(measures))), "destroy all"]
    return model + "\n".join(lines + ["quit", ".endc", ".end", ""])


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    BUILD.mkdir(exist_ok=True)
    bad = 0
    for name, (cases, analysis, _) in RUNS.items():
        log = BUILD / f"hard_short_{name}.log"
        if mode != "--log":
            (BUILD / f"hard_short_{name}.cir").write_text(deck(name), encoding="utf-8")
            if mode == "--deck":
                continue
            subprocess.run(["ngspice", "-b", "-o", log.name, f"hard_short_{name}.cir"], cwd=BUILD, check=True, stdout=subprocess.DEVNULL)
        text = log.read_text(encoding="utf-8", errors="replace")
        rows = re.findall(r"^CASE (\d+) (.*)$", text, re.MULTILINE)
        print(f"\n{name:28}" + "".join(f"{label:>15}" for label, _ in analysis(cases[0][1])[1]))
        for i, values in rows:
            print(f"{cases[int(i)][0]:28}" + "".join(f"{float(x):15.4g}" for x in values.split()))
        if len(rows) != len(cases) or "failed!" in text:
            print(f"error: {name}: {len(rows)} of {len(cases)} cases, or a failed measure, in {log}", file=sys.stderr)
            bad = 1
    return bad


if __name__ == "__main__":
    sys.exit(main())
