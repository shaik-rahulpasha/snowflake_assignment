import argparse
import json
from datetime import date
from .pipeline import run_pipeline


def main():
    parser = argparse.ArgumentParser(description="Run SkyPoints batch ETL")
    parser.add_argument("--members", required=True)
    parser.add_argument("--redemptions", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--as-of", default=date.today().isoformat())
    parser.add_argument("--fail-on-rejects", action="store_true")
    args = parser.parse_args()
    result = run_pipeline(args.members, args.redemptions, args.output, date.fromisoformat(args.as_of))
    print(json.dumps(result, indent=2))
    if args.fail_on_rejects and (result["rejected_members"] or result["rejected_redemptions"]):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
