from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .dataset import CaseData


@dataclass
class Finding:
    stencil: int
    name: str
    status: str
    evidence: float | None
    reason: str
    center: tuple[float, float] | None
    radius: tuple[float, float] | None


def analyze_photo(case: CaseData, photo_name: str, recipe: dict) -> list[Finding]:
    photo = case.photos[photo_name]
    small = cv2.resize(photo, (640, 480), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    findings: list[Finding] = []
    for target in recipe["parts"]:
        stencil = int(target["stencil"])
        name = case.labels.get(stencil, f"Unknown stencil {stencil}")
        x = float(target["center"][0]) * 640
        y = float(target["center"][1]) * 480
        rx = float(target.get("radius", 0.0125)) * 640
        ry = float(target.get("radius", 0.0125)) * 640
        status, evidence, reason = "UNCERTAIN", None, "No reliable image evidence."

        if stencil not in case.labels:
            reason = "Stencil is not listed in the JSON mapping."
        elif not np.any(case.mask_ids == stencil):
            reason = "Mapped stencil has no pixels in the CAD mask."
        else:
            left, top = int(round(x - rx)), int(round(y - ry))
            right, bottom = int(round(x + rx)), int(round(y + ry))
            if left < 0 or top < 0 or right > 640 or bottom > 480:
                reason = "Configured inspection region falls outside the photo."
            else:
                patch = gray[top:bottom, left:right]
                evidence = float(patch.std())
                missing_max = float(recipe["thresholds"]["missing_max_std"])
                present_min = float(recipe["thresholds"]["present_min_std"])
                if evidence <= missing_max:
                    status, reason = "MISSING", "Low local contrast in the calibrated part region."
                elif evidence >= present_min:
                    status, reason = "PRESENT", "Local contrast is consistent with the calibrated part region."
                else:
                    reason = "Local contrast is between the present and missing thresholds."

        findings.append(Finding(stencil, name, status, evidence, reason, (x / 640, y / 480), (rx / 640, ry / 480)))
    return findings


def account_for_all_parts(case: CaseData, inspected: list[Finding]) -> list[Finding]:
    """Return one result per mapped part without inventing evidence for uncalibrated regions."""
    by_stencil = {finding.stencil: finding for finding in inspected}
    findings: list[Finding] = []
    for stencil, name in case.labels.items():
        if stencil in by_stencil:
            findings.append(by_stencil[stencil])
        elif not np.any(case.mask_ids == stencil):
            findings.append(Finding(
                stencil, name, "UNCERTAIN", None,
                "Listed in the JSON mapping, but this stencil has no pixels in the CAD mask.",
                None, None,
            ))
        else:
            findings.append(Finding(
                stencil, name, "UNCERTAIN", None,
                "No calibrated photo region for this part in this view; a new view or reviewed ROI is required.",
                None, None,
            ))
    return findings
