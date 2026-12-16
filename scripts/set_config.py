"""Set runtime configuration (until the admin UI exists in Phase 7). Run from services/api.

  python ../../scripts/set_config.py price --minor <paise> --currency INR --unit image|case
  python ../../scripts/set_config.py response-time --text "<wording approved by the owner>"

The price is NOT hard-coded anywhere; it must be approved by the project owner before use."""
import argparse
import sys

sys.path.insert(0, ".")

from sqlalchemy.orm import Session  # noqa: E402

from app.db.session import get_engine  # noqa: E402
from app.services import config as cfg  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("price")
    p.add_argument("--minor", type=int, required=True, help="amount in the smallest unit (e.g. paise)")
    p.add_argument("--currency", default="INR")
    p.add_argument("--unit", choices=["image", "case"], required=True)
    r = sub.add_parser("response-time")
    r.add_argument("--text", required=True)
    a = ap.parse_args()
    with Session(get_engine()) as db:
        if a.cmd == "price":
            cfg.set_value(db, cfg.PRICE_KEY, {"amount_minor": a.minor, "currency": a.currency.upper(), "unit": a.unit},
                          "Paid specialist opinion price")
        else:
            cfg.set_value(db, cfg.RESPONSE_TIME_KEY, a.text, "Expected specialist response time text")
        db.commit()
    print("Saved.")


if __name__ == "__main__":
    main()
