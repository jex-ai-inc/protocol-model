#!/usr/bin/env python3
"""Run the Jex protocol models and report each claim and witness."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
VERSIONS = {"tamarin-prover": "1.12.0", "maude": "3.5.1"}
CLAIM_RESULT = re.compile(
    r"^\s+([A-Za-z0-9_]+) \((all-traces|exists-trace)\): (.+)$", re.MULTILINE
)


def check_versions():
    maude = subprocess.run(
        ["maude", "--version"], check=True, capture_output=True, text=True
    )
    actual_maude = maude.stdout.strip()
    if actual_maude != VERSIONS["maude"]:
        raise ValueError(f"Expected Maude {VERSIONS['maude']}, found {actual_maude}.")

    tamarin = subprocess.run(
        ["tamarin-prover", "--version"], check=True, capture_output=True, text=True
    )
    match = re.search(r"^tamarin-prover ([^,\s]+)", tamarin.stdout, re.MULTILINE)
    actual_tamarin = match[1] if match else "unknown"
    if actual_tamarin != VERSIONS["tamarin-prover"]:
        raise ValueError(
            f"Expected Tamarin {VERSIONS['tamarin-prover']}, found {actual_tamarin}."
        )


def claim_status(kind, result):
    outcome = result.split(maxsplit=1)[0]
    if outcome == "verified":
        return "witnessed" if kind == "exists-trace" else "proved"
    if outcome == "falsified":
        return "refuted"
    return "unresolved"


def run_model(model, evidence_dir, derivation_seconds):
    relative_model = model.relative_to(ROOT).as_posix()
    model_digest = hashlib.sha256(model.read_bytes()).hexdigest()
    command = [
        "tamarin-prover", "--prove", "--quit-on-warning",
        f"--derivcheck-timeout={derivation_seconds}",
    ]
    if evidence_dir:
        command.append(f"--output-json={evidence_dir / (model.stem + '.traces.json')}")
    command.append(relative_model)

    print(f"Checking {relative_model}", file=sys.stderr, flush=True)
    run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if evidence_dir:
        (evidence_dir / (model.stem + ".log")).write_text(
            run.stderr + run.stdout, encoding="utf-8"
        )

    entry = {
        "model": relative_model,
        "sha256": model_digest,
        "claims": [],
    }
    if hashlib.sha256(model.read_bytes()).hexdigest() != model_digest:
        entry["error"] = "Model changed during the proof run."
        return entry

    summary = run.stdout.partition("summary of summaries:")[2]
    if run.returncode != 0 or not summary:
        print(run.stderr + run.stdout, file=sys.stderr)
        entry["error"] = f"Tamarin gave no usable summary (exit {run.returncode})."
        return entry

    for name, kind, result in CLAIM_RESULT.findall(summary):
        entry["claims"].append(
            {"name": name, "kind": kind, "status": claim_status(kind, result)}
        )
    if not entry["claims"]:
        entry["error"] = "Tamarin gave no claim results."
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--evidence-dir", type=Path, help="Save prover logs and symbolic traces here."
    )
    # Tamarin's five-second default can expire on emulated Linux.
    parser.add_argument(
        "--derivation-seconds", type=int, default=60,
        help="Time per theory for Tamarin's message derivation check (default 60 seconds).",
    )
    args = parser.parse_args()
    if args.derivation_seconds < 1:
        parser.error("--derivation-seconds must be positive.")
    evidence_dir = args.evidence_dir.resolve() if args.evidence_dir else None

    try:
        check_versions()
        if evidence_dir:
            evidence_dir.mkdir(parents=True, exist_ok=True)
        models = sorted((ROOT / "models").glob("*.spthy"))
        if not models:
            raise ValueError("No Tamarin models found in models/.")
        results = [run_model(model, evidence_dir, args.derivation_seconds) for model in models]
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            print(error.stderr, file=sys.stderr)
        return 1

    totals = dict.fromkeys(("proved", "witnessed", "refuted", "unresolved"), 0)
    for entry in results:
        for claim in entry["claims"]:
            totals[claim["status"]] += 1
    print(json.dumps({"tools": VERSIONS, "totals": totals, "models": results}, indent=2))
    failed = any("error" in entry for entry in results)
    return int(failed or totals["refuted"] > 0 or totals["unresolved"] > 0)


if __name__ == "__main__":
    sys.exit(main())
