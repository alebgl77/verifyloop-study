"""Recompute manuscript measurements from the archived observations.

Run python3 tables.py from the repository root. No network, external programs,
paper text, or precomputed totals are used. The output is one JSON object.
"""
from collections import Counter
import hashlib
import json
from math import comb
from pathlib import Path


def read(stem):
    return json.loads(Path(stem.replace("/", "-") + ".json").read_text(encoding="utf-8"))


def overlap(pairs):
    counts = Counter(pairs)
    return dict(both=counts[True, True], first_only=counts[True, False],
                second_only=counts[False, True], neither=counts[False, False])


def coverage(types):
    n = len(types)
    hits = {key: sum(not r[key] for r in types)
            for key in ("smoke", "acceptance", "project", "judge")}
    cells = overlap((not r["project"], not r["judge"]) for r in types)
    union = n - cells["neither"]
    return dict(types=n, **hits, **cells, union=union,
                agreement=cells["both"] + cells["neither"],
                project_pct=round(100 * hits["project"] / n, 1),
                union_pct=round(100 * union / n, 1),
                project_misses=n - hits["project"], judge_misses=n - hits["judge"],
                expected_if_independent=(n - hits["project"]) * (n - hits["judge"]) / n)


def gates(rows):
    return dict(trials=len(rows), direct_pass=sum(r["npm"] for r in rows),
                hook_pass=sum(r["gate"] == "PASS" for r in rows),
                hook_block=sum(r["gate"] == "BLOCK" for r in rows),
                agreement=sum((r["gate"] == "PASS") == r["npm"] for r in rows))


def controlled():
    probes = read("controlled/probes")
    replay = read("controlled/replay")
    follow = read("controlled/followup")
    by_id = {}
    checks = ("task", "project", "judge", "smoke", "acceptance")
    for r in probes:
        first = by_id.setdefault(r["id"], r)
        assert all(r[k] == first[k] for k in checks)
        assert r["before"] == r["expected"] != r["after"]
    errors = {r["id"] for r in probes if r.get("rangeErrors")}
    original = [r for r in replay if r["variant"] == "original"]
    tasks = sorted({r["task"] for r in probes})
    pairs = {(r["id"], r["agent"]): r["gate"] for r in follow if r["condition"] == "existing"}
    changed = sum(pairs[r["id"], r["agent"]] != r["gate"]
                  for r in follow if r["condition"] == "added")
    controls = {(r["agent"], by_id[r["id"]]["task"])
                for r in follow if r["condition"] == "control"}
    examples = {k: {field: r[field] for field in ("args", "expected", "after")}
                for k, r in by_id.items() if r["project"] or r["judge"]}
    return dict(rounded_clock=int(by_id['Q3']['args'][1] // 1),
                tasks=len(tasks), implementations=len({r["agent"] for r in probes}),
                applications=len(probes), types_by_task=Counter(r["task"] for r in by_id.values()),
                original=len(original), seeded=len(replay) - len(original), replay=gates(replay),
                table1=coverage(by_id.values()), examples=examples,
                appendix_a={k: {f: r[f] for f in checks} for k, r in by_id.items()},
                drop_exceptions=coverage([r for k, r in by_id.items() if k not in errors]),
                omit_task={t: coverage([r for r in by_id.values() if r["task"] != t]) for t in tasks},
                followup=gates(follow), changed_decisions=changed, unique_controls=len(controls),
                table2={x: gates([r for r in follow if r["condition"] == x])
                        for x in sorted({r["condition"] for r in follow})})


def measure(case, repo, commit, extra=False):
    key, b, a = ("key", "b", "a") if extra else ("id", "parent", "fixed")
    parent, fix, later = [{r[key]: r for r in case["rows"] if r["stage"] == stage}
                          for stage in ("parent", "fix", "snapshot")]
    assert len(parent) + len(fix) + len(later) == len(case["rows"])
    assert all(r[a] == "P" for r in fix.values())

    def changed(k, r):
        if extra:
            return k not in parent or parent[k]["want"] != r["want"]
        return r["added"]

    anchors = {k for k, r in fix.items() if r[b] != "P" and changed(k, r)}
    compatible = {k for k, r in later.items() if r[a] == "P"}
    hits = {k for k in compatible if later[k][b] != "P"}
    novel = compatible - fix.keys()
    unseen_hits = hits & novel
    n, d, m = len(compatible), len(hits), len(novel)
    q = 1 - comb(n - d, m) / comb(n, m)
    row = dict(repo=repo, sha=commit[:7], anchors=len(anchors), compatible=n, hits=d,
               retained_anchors=len(hits & anchors), seen_hits=len(hits & fix.keys()),
               new_calls=m, new_hits=len(unseen_hits), q=q, q_rounded=round(q, 3),
               output_hits=sum(later[k][b] == "F" for k in unseen_hits))
    if not extra:
        row["strict_hits"] = sum(later[k]["primary"] for k in unseen_hits)
    if commit.startswith("ef8df19"):
        row["anchor_lines"] = sorted(fix[k]["line"] for k in anchors)
    return row


def summary(rows, rule="anchors"):
    eligible = [r for r in rows if r[rule] and r["new_calls"]]
    positive = [r for r in eligible if r["new_hits"]]
    return dict(selected=len(rows), repositories=len({r["repo"] for r in rows}),
                anchored=sum(bool(r["anchors"]) for r in rows),
                retained=sum(bool(r["retained_anchors"]) for r in rows),
                empty=sum(bool(r[rule]) and not r["new_calls"] for r in rows),
                eligible=len(eligible), positive=len(positive), negative=len(eligible)-len(positive),
                owners=len({r["repo"].split("/")[0] for r in eligible}),
                positive_projects=len({r["repo"] for r in positive}),
                positive_by_owner=Counter(r["repo"].split("/")[0] for r in positive),
                expected=round(sum(r["q"] for r in eligible), 2),
                new_calls=sum(r["new_calls"] for r in eligible),
                new_hits=sum(r["new_hits"] for r in eligible),
                output_positive=sum(bool(r["output_hits"]) for r in eligible),
                overlap=overlap((bool(r["seen_hits"]), bool(r["new_hits"])) for r in eligible))


def duration_examples(case):
    # Check the displayed literals against the archived input and oracle hashes.
    def digest(value):
        return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()

    examples = []
    for stage, text in [("fix", "-5"), ("snapshot", "-1.5h"), ("snapshot", "-10.5h")]:
        hours = text.endswith("h")
        number = float(text.removesuffix("h"))
        expected = int(number * 3600000) if hours else int(number)
        row, = [r for r in case["rows"] if r["stage"] == stage
                and r["key"] == digest(["ms", [text]])]
        assert row["want"] == digest([expected, False])
        examples.append(dict(input=text, number=number, expected=expected,
                             line=row["line"], parent=row["b"], fixed=row["a"]))
    return examples


def historical():
    js4, js5 = read("external/results"), read("external/results-v5")
    py = read("external/pyresults")
    repos = {z["repo"].split("/")[1]: z["repo"]
             for source in ("external/manifest", "external/python") for z in read(source)}

    def panel(cases):
        return [measure(c, repos[c["name"]], c["sha"]) for c in cases + py]

    def outcomes(cases):
        return {(c["sha"], r["stage"], r["id"]): (r["parent"], r["fixed"])
                for c in cases for r in c["rows"]}

    old, new = outcomes(js4), outcomes(js5)
    assert old.items() <= new.items()
    extension = read("extension/observations")
    extra = []
    for c, m in zip(extension, read("extension/manifest"), strict=True):
        assert c["repo"] == m["repo"]
        extra.append(measure(c, c["repo"], m["fix"], True))
    base, revised = panel(js4), panel(js5)
    v4, v5 = base + extra, revised + extra
    table3 = {name: summary([r for r in revised if r["repo"] == repo])
              for name, repo in repos.items()}
    active = [r for r in revised if r["anchors"] and r["new_calls"]]
    owners = sorted({r["repo"].split("/")[0] for r in v5})
    order = ("decamelize", "camelcase", "pretty-bytes", "normalize-url",
             "inflection", "cpython", "humanize")
    return dict(extractor_tests=len(read("extractor-tests")),
                project_rows=[table3[name] for name in order],
                initial_js=len(js5), initial_python=len(py), rows_v4=len(old), rows_v5=len(new),
                added_records=len(new)-len(old), changed_fixes=len({k[0] for k in new.keys()-old.keys()}),
                strict_positive=sum(bool(r["strict_hits"]) for r in active),
                table3=table3, initial=summary(revised), extension=summary(extra),
                appendix_b=extra, appendix_c=revised, v4_initial=base,
                duration_examples=duration_examples(next(c for c in extension if c["repo"] == "vercel/ms")),
                table4=dict(v4=summary(v4), v4_later=summary(v4, "hits"), v5=summary(v5)),
                omit_owner={owner: summary([r for r in v5 if r["repo"].split("/")[0] != owner])
                            for owner in owners})


if __name__ == "__main__":
    print(json.dumps({"controlled": controlled(), "historical": historical()},
                     indent=2, sort_keys=True, allow_nan=False))
