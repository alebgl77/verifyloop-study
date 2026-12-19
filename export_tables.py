"""Write or check the four manuscript tables as CSV files, directly from observations."""
import argparse
import csv
import io
from pathlib import Path

from tables import controlled, historical


def manuscript_tables():
    experiments = controlled()
    history = historical()
    faults = experiments["table1"]
    yield "table-1.csv", [
        ("Mutation types", "Judge rejects", "Judge accepts", "Total"),
        ("Project rejects", faults["both"], faults["first_only"], faults["project"]),
        ("Project accepts", faults["second_only"], faults["neither"], faults["project_misses"]),
        ("Total", faults["judge"], faults["judge_misses"], faults["types"]),
    ]

    trials = [("Condition", "Direct passes", "Hook passes", "Hook blocks", "Trials")]
    for key, label in (("existing", "Mutant, existing suite"),
                       ("added", "Mutant, witness added"),
                       ("control", "Original, witness added")):
        row = experiments["table2"][key]
        trials.append((label, row["direct_pass"], row["hook_pass"], row["hook_block"], row["trials"]))
    yield "table-2.csv", trials

    projects = [("Project", "Selected", "Anchored", "Eligible", "Positive", "Expected")]
    rows = {**history["table3"], "All projects": history["initial"]}
    for name, row in rows.items():
        label = "CPython (textwrap)" if name == "cpython" else name
        positive = row["positive"] if row["eligible"] else ""
        expected = f'{row["expected"]:.2f}' if row["eligible"] else ""
        projects.append((label, row["selected"], row["anchored"], row["eligible"], positive, expected))
    yield "table-3.csv", projects

    def overlap(label, n, counts):
        cells = tuple(counts[k] for k in ("both", "first_only", "second_only", "neither"))
        if sum(cells) != n:
            raise ValueError(f"{label} cell counts do not sum to {n}")
        return (label, n, *cells)

    comparisons = [("Comparison", "Units", "Both", "First only", "Second only", "Neither"),
                   overlap("Fault types", faults["types"], faults)]
    for key, label in (("v4", "V4, anchor required"), ("v4_later", "V4, later distinction"),
                       ("v5", "V5, anchor required")):
        row = history["table4"][key]
        comparisons.append(overlap(label, row["eligible"], row["overlap"]))
    yield "table-4.csv", comparisons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare CSVs without rewriting them")
    args = parser.parse_args()
    for name, rows in manuscript_tables():
        out = io.StringIO(newline="")
        csv.writer(out, lineterminator="\n").writerows(rows)
        data = out.getvalue().encode("utf-8")
        path = Path(name)
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f"{path} differs from the recomputed table")
            print(f"{path} OK")
        else:
            path.write_bytes(data)


if __name__ == "__main__":
    main()
