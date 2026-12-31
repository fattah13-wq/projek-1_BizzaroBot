#!/usr/bin/env python3
"""Tampilkan komplain dan penilaian yang tersimpan di SQLite secara lokal.

Script ini hanya untuk admin/developer. Hasil dicetak ke terminal dan tidak
dikirim ke Telegram atau layanan publik. Pemakaian:

    python3 scripts/inspect_records.py --complaints
    python3 scripts/inspect_records.py --ratings --limit 20
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from src.database import get_complaints, get_ratings  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=PROJECT_DIR / "Data" / "umkm.db",
                        help="Lokasi database SQLite (default: Data/umkm.db).")
    parser.add_argument("--complaints", action="store_true", help="Tampilkan komplain terbaru.")
    parser.add_argument("--ratings", action="store_true", help="Tampilkan penilaian terbaru.")
    parser.add_argument("--limit", type=int, default=50, help="Jumlah baris (1-1000, default 50).")
    args = parser.parse_args()

    if not args.complaints and not args.ratings:
        parser.error("Pilih --complaints dan/atau --ratings.")
    if not args.db.is_file():
        print(f"Database tidak ditemukan: {args.db}", file=sys.stderr)
        return 1

    output: dict[str, list[dict]] = {}
    if args.complaints:
        output["complaints"] = get_complaints(limit=args.limit, db_path=args.db)
    if args.ratings:
        output["ratings"] = get_ratings(limit=args.limit, db_path=args.db)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
