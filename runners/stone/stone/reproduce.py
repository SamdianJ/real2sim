"""Re-integrate a C10 episode, classify contacts, and optionally check the XML.

No archived body states are used. Phase and carton labels are annotations.
For the three failure counterfactuals, modify only the indicated wrist samples.
"""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from .balance import verify
from .config import ROOT, Task
from .interventions import alternatives
from .paper_gym import AVAILABLE, OUT, episode
from .rollout import Controls, replay, run, write_json

EVIDENCE = ROOT.parents[2] / "evidence" / "stone"


def check(test, message):
    if not test:
        raise ValueError(message)


def commands(mode, treatment=None):
    """Load the public actions, reconstruct any edit, then check its full digest."""
    _, meta, actions, _ = episode(mode)
    base = json.loads((OUT / mode / "result.json").read_text())
    check(
        base["trajectory_sha256"] == meta.get("source_sha256", meta.get("source")),
        "trajectory reference",
    )
    with np.load(OUT / mode / "labels.npz", allow_pickle=False) as labels:
        phases, boxes = labels["phase"], labels["index"]
    expected = base
    if treatment:
        if mode == "paced":
            raise ValueError(
                "Matched controls use the original success, tip, bridge or drop baseline"
            )
        comparisons = json.loads((EVIDENCE / f"{mode}-controls.json").read_text())
        check(
            comparisons["trajectory_sha256"] == base["trajectory_sha256"],
            "intervention baseline",
        )
        options = comparisons["alternatives"]
        if treatment not in options:
            raise ValueError(f"choose one of {list(options)}")
        expected = options[treatment]
        annotated = dict(
            action=np.vstack((np.zeros_like(actions[0]), actions)),
            phase=np.concatenate((["start"], phases)),
            index=np.r_[-1, boxes],
        )
        actions = dict(alternatives(mode, annotated))[treatment]
        with np.load(EVIDENCE / f"{mode}-controls.npz", allow_pickle=False) as archive:
            check(
                np.array_equal(actions, archive[treatment]),
                "intervention differs from stored actions",
            )
        check(
            sha256(actions.tobytes()).hexdigest() == expected["sha256"],
            "intervention action hash",
        )
    return (
        Controls(actions, phases, boxes, tuple(base["draw_command_m_s"])),
        base,
        expected,
    )


def reproduce(mode, out, treatment=None, balance=False, dt_ms=None, hold_s=0.0):
    ctrl, base, expected = commands(mode, treatment)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    result = run(
        Task.gusset(),
        scenario=base["scenario"],
        seed=base["seed"],
        controls=ctrl,
        out=out,
    )
    events = expected["event" if treatment else "mechanism_events"]
    checks = {
        "initial_pose": result["initial_qpos_sha256"] == base["initial_qpos_sha256"],
        "model": result["model"]["fingerprint"] == base["model"]["fingerprint"],
        "episode_length": result["steps"] == expected["steps"],
        "contact_events": result["mechanism_events"] == events,
        "final_info": result["info"] == expected["info"],
        "no_external_force": not result["audit"]["external_force_detected"],
    }
    if not treatment:
        checks["outcome"] = result["outcome"] == base["outcome"]
        checks["archived_trajectory_bytes"] = (
            result["trajectory_sha256"] == base["trajectory_sha256"]
        )
    status = {
        "mode": mode,
        "treatment": treatment,
        "steps": result["steps"],
        "events": result["mechanism_events"],
        "info": result["info"],
        "checks": checks,
    }
    if balance:
        independent = verify(out)
        checks["xml_momentum"] = independent["passed"]
    if dt_ms is not None or hold_s:
        row = replay(
            out, dt=None if dt_ms is None else dt_ms / 1000.0, extra_s=hold_s, save=True
        )
        status["sensitivity"] = {
            k: row[k]
            for k in (
                "dt",
                "same_mechanism",
                "info",
                "extra_drift_mm",
                "retained_success",
            )
        }
    write_json(out / "comparison.json", status)
    print(json.dumps(status, indent=2, allow_nan=False), flush=True)
    # An invalid control can reproduce its archived failure of the integrity
    # gate. Report that condition separately from matching the archived run.
    check(all(checks.values()), "reference differs, inspect comparison.json")
    if not result["info"]["integrity"]:
        raise ValueError(
            "integrity rejected this control. Never use it as a physical failure."
        )
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=AVAILABLE)
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="New output directory, outside the frozen records",
    )
    parser.add_argument(
        "--treatment", help="e.g. without_xy, vertical_pick or pitch_0pct"
    )
    parser.add_argument(
        "--balance",
        action="store_true",
        help="Re-integrate the MJCF independently and audit impulses",
    )
    parser.add_argument(
        "--dt-ms",
        type=float,
        choices=(0.25, 0.3125, 0.4, 0.5, 0.625, 0.8, 1.0),
        help="Additional sensitivity run, after the nominal check",
    )
    parser.add_argument(
        "--hold-s", type=float, default=0.0, help="Extra dwell for a success reference"
    )
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(ROOT.resolve()):
        parser.error("use a fresh output directory outside the stone package")
    if (
        not np.isfinite(args.hold_s)
        or args.hold_s < 0
        or (args.hold_s and (args.treatment or args.mode not in ("success", "paced")))
    ):
        parser.error("extra dwell requires an unmodified success reference")
    reproduce(**vars(args))


if __name__ == "__main__":
    main()
