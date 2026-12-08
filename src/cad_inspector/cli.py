from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .dataset import load_cases
from .detection import analyze_photo
from .report import render_contact_sheet, render_panel


def _load_recipes(path: str) -> dict[tuple[str, str], dict]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    recipes = {}
    for recipe in raw["views"]:
        key = (recipe["case"], recipe["photo"])
        if key in recipes:
            raise ValueError(f"Duplicate recipe for {key}")
        recipes[key] = recipe
    return recipes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare expected CAD parts with calibrated real-photo regions.")
    parser.add_argument("--archive", required=True, help="Input dataset ZIP archive")
    parser.add_argument("--recipe", default="config/sample_views.json", help="JSON calibration and ROI recipe")
    parser.add_argument("--output-dir", default="outputs", help="Directory for annotated results")
    parser.add_argument("--max-bytes", type=int, default=1_000_000, help="Maximum combined screenshot size")
    args = parser.parse_args(argv)

    try:
        cases = load_cases(args.archive)
        recipes = _load_recipes(args.recipe)
        output = Path(args.output_dir)
        output.mkdir(parents=True, exist_ok=True)
        panels = []
        result_rows = []
        used = set()
        for key, recipe in recipes.items():
            case_id, photo_name = key
            if case_id not in cases:
                raise ValueError(f"Recipe references unknown case: {case_id}")
            case = cases[case_id]
            if photo_name not in case.photos:
                raise ValueError(f"Photo {photo_name!r} not found in case {case_id}")
            used.add(key)
            findings = analyze_photo(case, photo_name, recipe)
            panels.append(render_panel(case, photo_name, findings, width=400))
            result_rows.append({
                "case": case_id,
                "photo": photo_name,
                "warnings": case.warnings,
                "mapped_part_count": len(case.labels),
                "inspected_part_count": len(findings),
                "unassessed_parts": [
                    name for stencil, name in case.labels.items()
                    if stencil not in {finding.stencil for finding in findings}
                ],
                "findings": [
                    {"stencil": f.stencil, "part": f.name, "status": f.status,
                     "contrast_std": f.evidence, "reason": f.reason}
                    for f in findings
                ],
            })
        unmatched = sorted(set(recipes) - used)
        if unmatched:
            raise ValueError(f"Unused recipes: {unmatched}")
        if not panels:
            raise ValueError("No view recipes were configured.")
        image_path = output / "cad-inspection-summary.jpg"
        size = render_contact_sheet(panels, str(image_path), args.max_bytes)
        (output / "cad-inspection-report.json").write_text(
            json.dumps(result_rows, indent=2), encoding="utf-8"
        )
        print(f"Wrote {image_path} ({size:,} bytes)")
        print(f"Wrote {output / 'cad-inspection-report.json'}")
        for case in cases.values():
            for warning in case.warnings:
                print(f"WARNING [{case.case_id}]: {warning}", file=sys.stderr)
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
