#!/usr/bin/env python3
"""Deterministic Core-owned synthetic fixture for activation CI, NOT real domain data."""
from __future__ import annotations

import argparse
from pathlib import Path

from fasttrack4_benchmark import synthetic
from fasttrack4_engine import canonical


def fixture(records: int, variant: str) -> list[dict]:
    if not 1 <= records <= 10000:
        raise ValueError("UNSAFE_FIXTURE_SIZE")
    if variant not in ("baseline","one-italian-change","reverted"):
        raise ValueError("INVALID_FIXTURE_VARIANT")
    rows=synthetic(records)
    if variant == "one-italian-change":
        rows[-1]["locales"]["it"] += " Updated source-localized fixture."
    return rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--records",type=int,default=40)
    parser.add_argument("--variant",choices=("baseline","one-italian-change","reverted"),
                        required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_bytes(canonical(fixture(args.records,args.variant))+b"\n")
    print("FASTTRACK43_SYNTHETIC_SOURCE",args.records,args.variant)


if __name__=="__main__":
    main()
