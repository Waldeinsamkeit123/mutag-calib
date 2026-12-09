"""Print cumulative event and jet counts from a PocketCoffea output."""
import argparse

from coffea.util import load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="the .coffea accumulator")
    parser.add_argument("dataset", nargs="?", help="e.g. dataC_2024, default: all")
    args = parser.parse_args()
    cutflows = load(args.output)["selection_cutflow"]
    for name in ([args.dataset] if args.dataset else sorted(cutflows)):
        print(f"\n{name}\n{'selection':<26} {'events':>12} {'AK8 jets':>12}")
        for step, counts in cutflows[name].items():
            print(f"{step:<26} {counts['events']:>12,} {counts['jets']:>12,}")


if __name__ == "__main__":
    main()
