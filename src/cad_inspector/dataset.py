from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import json
from pathlib import PurePosixPath
import zipfile

import cv2
import numpy as np


@dataclass
class CaseData:
    case_id: str
    foreground: np.ndarray
    mask_ids: np.ndarray
    labels: dict[int, str]
    photos: dict[str, np.ndarray]
    warnings: list[str]


def _decode_image(data: bytes, name: str) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError(f"Could not decode image: {name}")
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    if image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    return image


def _mask_channel(mask: np.ndarray) -> np.ndarray:
    channel_counts = [len(np.unique(mask[:, :, i])) for i in range(mask.shape[2])]
    selected = int(np.argmax(channel_counts))
    return mask[:, :, selected]


def load_cases(archive_path: str) -> dict[str, CaseData]:
    cases: dict[str, CaseData] = {}
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        json_files = [n for n in names if PurePosixPath(n).name == "0000.json"]
        for json_path in json_files:
            folder = str(PurePosixPath(json_path).parent).replace(".", "")
            prefix = f"{folder}/" if folder else ""
            case_id = folder
            json_data = json.loads(archive.read(json_path))
            if len(json_data) != 1:
                raise ValueError(f"Expected one mask mapping in {json_path}")
            declared_mask = next(iter(json_data))
            entries = next(iter(json_data.values()))
            labels = {int(item["StencilValue"]): str(item["Name"]) for item in entries}

            folder_files = [n for n in names if n.startswith(prefix) and "/" not in n[len(prefix):]]
            mask_matches = [n for n in folder_files if PurePosixPath(n).suffix.lower() == ".bmp"]
            exact = [n for n in mask_matches if PurePosixPath(n).name == PurePosixPath(declared_mask).name]
            warnings: list[str] = []
            if exact:
                mask_path = exact[0]
            elif len(mask_matches) == 1:
                mask_path = mask_matches[0]
                warnings.append(
                    f"Mapping key {declared_mask!r} does not match {PurePosixPath(mask_path).name!r}; "
                    "using the only BMP in this case."
                )
            else:
                raise ValueError(f"Cannot uniquely resolve mask in {folder or '.'}")

            fg_paths = [n for n in folder_files if PurePosixPath(n).name == "FG_00.png"]
            if len(fg_paths) != 1:
                raise ValueError(f"Expected one FG_00.png in {folder or '.'}")
            photo_paths = [
                n for n in folder_files
                if PurePosixPath(n).name.startswith("BG_")
                and PurePosixPath(n).suffix.lower() == ".png"
            ]
            mask = _decode_image(archive.read(mask_path), mask_path)
            mask_ids = _mask_channel(mask)
            foreground = _decode_image(archive.read(fg_paths[0]), fg_paths[0])
            if foreground.shape[:2] != mask_ids.shape[:2]:
                warnings.append("CAD image and mask dimensions differ.")

            present_ids = set(int(v) for v in np.unique(mask_ids))
            missing = sorted(set(labels) - present_ids)
            if missing:
                warnings.append(
                    "Mapped stencil values have no pixels in this mask: "
                    + ", ".join(map(str, missing))
                )
            photos = {
                PurePosixPath(path).name: _decode_image(archive.read(path), path)
                for path in photo_paths
            }
            cases[case_id] = CaseData(case_id, foreground, mask_ids, labels, photos, warnings)
    if not cases:
        raise ValueError("No case folders with 0000.json mappings were found in the archive.")
    return cases
