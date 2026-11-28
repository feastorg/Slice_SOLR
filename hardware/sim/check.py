#!/usr/bin/env python3
"""Simulate the SOLR charger DC set-point bench and check it against expect.toml.

Exports the bench's SPICE netlist with kicad-cli, appends each analysis from the .wbk
workbook (a measure's `tab` picks the workbook tab), measures in an ngspice .control block,
and compares each measure with its expected value and rtol, and with its `min` / `max`
limits (a measure with none of these is only printed). Each [[threshold]] is arithmetic:
sense / R(ref), with R(ref) read from the real schematic. Also checks that every ref listed
in `mirrors` has the same value in the bench as in the real schematic. Exits 1 on any failure.

Usage: python3 hardware/sim/check.py   (needs kicad-cli and ngspice on PATH)
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

SIM = Path(__file__).resolve().parent
REPO = SIM.parents[1]
BUILD = REPO / "build"
BENCH = SIM / "solr_dc.kicad_sch"
REAL = REPO / "hardware" / "BREAD_Slice.kicad_sch"

SUFFIX = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}


def export(sch: Path, fmt: str, out: Path) -> Path:
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", fmt, "-o", str(out), str(sch)], check=True)
    return out


def values(xml: Path) -> dict[str, str]:
    return {c.get("ref"): c.findtext("value") for c in ET.parse(xml).getroot().iter("comp")}


def number(text: str) -> float | None:
    m = re.match(r"([-+]?[0-9.]+(?:e[-+]?\d+)?)(meg|[tgkmunpf])?", text.strip(), re.IGNORECASE)
    if not m:
        return None
    # KiCad values use M for mega ("1M"); SPICE uses meg, and m for milli.
    suffix = "meg" if m.group(2) == "M" else (m.group(2) or "").lower()
    return float(m.group(1)) * SUFFIX.get(suffix, 1.0)


def check_mirrors(refs: list[str], cir: str, bench: dict[str, str], real: dict[str, str]) -> list[str]:
    # The value each R/C is simulated with, from its SPICE line: "R5 a b 36k".
    simulated = {f[0]: f[3] for f in (line.split() for line in cir.splitlines()) if len(f) >= 4 and f[0][:1] in "RC"}
    failures = []
    for entry in refs:
        b, _, r = entry.partition("=")
        r = r or b
        if b not in bench or r not in real:
            failures.append(f"mirror {entry}: missing from {'bench' if b not in bench else 'real schematic'}")
            continue
        ok = bench[b] == real[r]
        if ok and b in simulated:
            ok = number(simulated[b]) == number(real[r])
        print(f"mirror {entry}: bench {bench[b]!r} (simulated {simulated.get(b, '-')}) real {real[r]!r} {'ok' if ok else 'FAIL'}")
        if not ok:
            failures.append(f"mirror {entry}: bench {bench[b]!r}/{simulated.get(b)} != real {real[r]!r}")
    return failures


def judge(name: str, value: float, m: dict) -> list[str]:
    """Compare a value with `expect` / `rtol` and with `min` / `max`; print one line."""
    parts, failures = [], []
    if "expect" in m:
        expect, rtol = m["expect"], m["rtol"]
        ok = abs(value - expect) <= rtol * abs(expect)
        parts.append(f"expect {expect:.4g} ± {rtol * 100:g}% {'ok' if ok else 'FAIL'}")
        if not ok:
            failures.append(f"{name} = {value:.4g}, expected {expect:.4g} ± {rtol * 100:g}%")
    if "max" in m or "min" in m:
        lo, hi = m.get("min", float("-inf")), m.get("max", float("inf"))
        ok = lo <= value <= hi
        parts.append(f"limit {lo:.4g} .. {hi:.4g} {'ok' if ok else 'FAIL'}")
        if not ok:
            failures.append(f"{name} = {value:.4g}, outside {lo:.4g} .. {hi:.4g}")
    print(f"{name} = {value:.4g} ({'; '.join(parts) or 'informational'})")
    return failures


def write_deck(netlist: str, commands: list[str], control: list[str], name: str) -> Path:
    deck = "\n".join([netlist, *commands, ".control", "run", *control, ".endc", ".end", ""])
    path = BUILD / f"{name}.cir"
    path.write_text(deck, encoding="utf-8")
    return path


def ngspice(path: Path) -> str:
    # KiCad's default LT_PSPICE compatibility mode, as the .kicad_pro sets it.
    proc = subprocess.run(["ngspice", "-D", "ngbehavior=ltpsa", "-b", str(path)], cwd=BUILD, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ngspice exited {proc.returncode}:\n{proc.stdout}{proc.stderr}")
    return proc.stdout


def main() -> int:
    missing = [t for t in ("kicad-cli", "ngspice") if shutil.which(t) is None]
    if missing:
        print(f"error: not found on PATH: {', '.join(missing)}", file=sys.stderr)
        return 1
    BUILD.mkdir(exist_ok=True)
    spec = tomllib.loads((SIM / "expect.toml").read_text(encoding="utf-8"))
    tabs = json.loads(BENCH.with_suffix(".wbk").read_text(encoding="utf-8"))["tabs"]

    cir = export(BENCH, "spice", BUILD / "solr_dc.cir").read_text(encoding="utf-8")
    netlist = "\n".join(line for line in cir.splitlines() if line.strip().lower() != ".end")
    bench = values(export(BENCH, "kicadxml", BUILD / "solr_dc.xml"))
    real = values(export(REAL, "kicadxml", BUILD / "real.xml"))
    failures = check_mirrors(spec.get("mirrors", []), cir, bench, real)

    by_tab: dict[int, list[dict]] = {}
    for m in spec.get("measure", []):
        by_tab.setdefault(m.get("tab", 0), []).append(m)
    for index, measures in sorted(by_tab.items()):
        tab = tabs[index]
        commands = [c for c in tab["commands"] if not c.lower().startswith(".kicad")]
        # meas in the control block, after run: a .meas dot-line makes ngspice build
        # its save list from the expression.
        control = [f"meas {m['analysis']} {m['name']} {m['meas']}" for m in measures]
        output = ngspice(write_deck(netlist, commands, control, f"solr_dc_tab{index}"))
        for m in measures:
            found = re.search(rf"^\s*{re.escape(m['name'])}\s*=\s*([-+0-9.eE]+)", output, re.MULTILINE | re.IGNORECASE)
            if not found:
                failures.append(f"{m['name']}: ngspice printed no value")
                continue
            failures += judge(m["name"], float(found.group(1)), m)

    for t in spec.get("threshold", []):
        r = number(real.get(t["ref"], ""))
        if not r:
            failures.append(f"{t['name']}: no value for {t['ref']} in the real schematic")
            continue
        print(f"{t['name']}: {t['sense'] * 1e3:g} mV / {t['ref']} {real[t['ref']]!r}", end=" -> ")
        failures += judge(t["name"], t["sense"] / r, t)

    for f in failures:
        print(f"error: {f}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
