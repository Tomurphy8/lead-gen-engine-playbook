#!/usr/bin/env python3
"""Coverage check for a list build: rows per source, domains only one source found, overlap between sources,
exclusion hits, and the gap to your market file.

  python3 coverage_check.py --in raw/apollo.csv:apollo --in raw/registers.csv:registers \
      --tam data/market.csv --exclude data/exclude_domains.txt --expect apollo,registers,ats,events

Each input CSV needs a `domain` column (a `website` column works too). Exit code 0 when every expected layer has a
file; 1 when one is missing, so a build script can stop.
"""
import argparse
import csv
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import domain_of  # noqa: E402


def domains_in(path):
    out = set()
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d = domain_of(r.get("domain") or r.get("website") or r.get("url") or "")
            if d:
                out.add(d)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--in", dest="inputs", action="append", default=[], help="path.csv:source_name")
    p.add_argument("--tam", help="CSV of the whole market (companies you would sell to), with a domain column")
    p.add_argument("--exclude", help="text file of excluded domains, one a line")
    p.add_argument("--expect", default="", help="comma list of layer names that must be present")
    a = p.parse_args()

    layers = {}
    for spec in a.inputs:
        path, _, name = spec.rpartition(":")
        if not os.path.exists(path):
            print(f"missing file for layer {name}: {path}")
            continue
        layers[name] = domains_in(path)

    union = set().union(*layers.values()) if layers else set()
    print(f"layers: {len(layers)}; unique domains: {len(union)}")
    for name, ds in sorted(layers.items(), key=lambda x: -len(x[1])):
        only = ds - set().union(*(v for k, v in layers.items() if k != name))
        print(f"  {name:<14} {len(ds):>6} domains, {len(only):>6} found by this layer only")

    if len(layers) > 1:
        print("overlap (shared domains):")
        for x, y in itertools.combinations(sorted(layers), 2):
            print(f"  {x} & {y}: {len(layers[x] & layers[y])}")

    if a.exclude and os.path.exists(a.exclude):
        with open(a.exclude, encoding="utf-8") as f:
            ex = {domain_of(ln) for ln in f if ln.strip() and not ln.startswith("#")}
        print(f"exclusion hits: {len(union & ex)} (remove these before any paid step)")

    if a.tam and os.path.exists(a.tam):
        tam = domains_in(a.tam)
        print(f"market file: {len(tam)} domains; covered: {len(tam & union)} ({100 * len(tam & union) / max(1, len(tam)):.0f}%); "
              f"gap: {len(tam - union)}; outside the market file: {len(union - tam)}")

    missing = [x for x in a.expect.split(",") if x and x not in layers]
    if missing:
        print(f"expected layers with no file: {', '.join(missing)} (write 'not applicable: <reason>' or run them)")
        sys.exit(1)


if __name__ == "__main__":
    main()
