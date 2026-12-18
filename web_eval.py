"""Score manually captured live chat responses using SaintBench's original rubric."""
import argparse
import hashlib
import json
from pathlib import Path
import saintbench as sb


def evaluate(capture, data, digest):
    if capture["protocol"] != "grok_web":
        raise ValueError("Expected grok_web capture")
    selected = capture["selected_ids"]
    responses = capture["responses"]
    if not selected or len(set(selected)) != len(selected):
        raise ValueError("Planned item IDs must be nonempty and unique")
    if [r["id"] for r in responses] != selected:
        raise ValueError("Capture must contain every planned item once, in planned order")
    by_id = {i["id"]: i for i in data["items"]}
    rows = []
    for entry in responses:
        item = by_id[entry["id"]]
        if entry["mode"] != capture["mode"]:
            raise ValueError("Model mode differs from capture")
        row = {"id": item["id"], "category": item["category"],
               "insufficient": item["gold"]["insufficient"], "expected": item["gold"],
               "raw_output": entry["raw"], "captured_at": entry["captured_at"],
               "provider_model": capture["exact_model_id"], "latency_ms": None}
        try:
            parsed = sb.parse(entry["raw"])
            row.update(status="ok", response=parsed, metrics=sb.score(item, parsed))
        except (ValueError, TypeError, KeyError) as exc:
            row.update(status="error", error=type(exc).__name__ + ": " + str(exc))
        rows.append(row)
    return {
        "dataset": data["dataset"], "version": data["version"], "dataset_sha256": digest,
        "utc_timestamp": max(r["captured_at"] for r in rows),
        "provider": "grok-web", "requested_model": "Grok web — " + capture["mode"] + " (exact model ID not exposed)",
        "fixture": False, "seed": None,
        "protocol": {"surface": "grok.com web UI", "selection": capture["selection"],
                     "selected_ids": selected, "context": capture["context"],
                     "system_sha256": hashlib.sha256(sb.SYSTEM.encode()).hexdigest(),
                     "tool_use": "not requested; internal web UI behavior not independently verifiable",
                     "source_access": "prompt instructed model to use supplied evidence only",
                     "retries": 0, "latency_measured": False},
        "audit_notes": capture.get("audit_notes", []),
        "summary": sb.summarize(rows),
        "by_category": {cat: sb.summarize([r for r in rows if r["category"] == cat])
                        for cat in sorted({r["category"] for r in rows})},
        "items": rows}


def report(result):
    protocol = result["protocol"]
    notes = result.get("audit_notes", [])
    lines = [
        sb.markdown(result), "## Web pilot protocol and limitations", "",
        "This is a live, manually captured Grok web evaluation, not an API or fixture run.",
        "", f"**Selection:** {protocol['selection']}", "", f"**Context:** {protocol['context']}",
        "", "The first completed responses are preserved in the capture file. "
        "The backend model/version and internal tool use were not exposed. "
        "No API key, token usage or API latency was measured.", "",
    ]
    if notes:
        lines += ["### Citation-set audit", "", *notes, ""]
    lines += [
        "This small public sample is not a held-out test and can be contaminated "
        "by prior exposure. The answer key was publicly accessible, and the UI cannot verify "
        "backend model/version, tool use or absence of personalization. It is not a comparative "
        "claim about any other model. Future work should use independent gold review, hidden "
        "items and versioned API runs.", ""
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data, digest = sb.read_dataset()
    result = evaluate(json.loads(args.capture.read_text()), data, digest)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    (args.out / "report.md").write_text(report(result))
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
