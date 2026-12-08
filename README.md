# CAD Part Inspection Sample

This Python sample addresses both assignment statements as a scoped proof of concept:

1. It checks selected visible fasteners in the supplied CAD/photo cases and highlights the corresponding CAD mask regions and real-photo inspection regions as **present**, **missing**, or **uncertain**.
2. It describes a future inspection architecture for location and dimension checks, including the geometry and camera-calibration inputs that are missing from this sample package.

## Dataset and limits

The input ZIP is read directly and is not copied into this repository. For every supplied photo, the report contains one status entry for every JSON-mapped part (32 per case). Five visible fasteners have calibrated regions in each of the four Case 1 photos, and four visible bolts have calibrated regions in the Case 2 photo. Those regions are classified as **present**, **missing**, or **uncertain** by a small, explainable local-contrast baseline. Other parts are explicitly **uncertain**, with a reason such as no calibrated photo region or no pixels for that stencil in the CAD mask. This provides complete per-part accounting, but it does not claim that every part's real-world presence was determined. The detector does not generalize to uncalibrated camera views.

The CAD renders and real photos differ enough that feature-based registration produced only five RANSAC inliers per image pair. The sample therefore uses manually calibrated ROIs rather than claiming an automatic alignment it cannot support. A new view needs its own reviewed recipe. Parts hidden from a photo, outside the calibrated ROIs, or not represented by pixels in the supplied mask are reported as uncertain, not absent.

Problem Statement 2's dimension inspection needs native 3D CAD geometry or known 3D landmarks, calibrated camera intrinsics, a physical scale reference, and per-feature tolerances. The archive contains none of these, so this project documents that extended architecture instead of reporting invented dimensions.

## Setup

Python 3.10 or newer is required. From this project directory, create a virtual environment and install the dependencies:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

The setup script creates `.venv` and installs the listed dependencies. The included runner uses that virtual environment when it exists, and loads the package directly from `src` without an editable install. Python 3.11, NumPy, OpenCV, and Pillow were already available in the working environment.

## Run

Use the included PowerShell runner, passing the path to the ZIP you downloaded from the assignment:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1 `
  -ArchivePath "D:\AI_sample_CAD-20261208T182932Z-1-001.zip"
```

The command writes into the project's `outputs` folder:

- `cad-inspection-summary.jpg`: one combined comparison screenshot under the requested 1 MB limit.
- `cad-inspection-report.json`: one per-photo status for every mapped part, local-contrast evidence where a calibrated ROI exists, reasons, uncertainty counts, and dataset warnings.

## Open and run in Visual Studio Code

1. Open `ai-cad-part-inspector.code-workspace` in VS Code.
2. Run `Terminal > Run Task > Set up inspection environment` once.
3. Run `Terminal > Run Task > Run CAD inspection`; enter the ZIP path when prompted.
4. Open `outputs/cad-inspection-summary.jpg` to review or upload the screenshot.

The Run and Debug panel also includes **Inspect supplied CAD archive** (F5), which prompts for the ZIP path and runs the same inspection command under the debugger. The workspace recommends the Microsoft Python and Python Debugger extensions.

A copy of the sample combined screenshot is committed at `example_outputs/cad-inspection-summary.jpg` for quick review. Use your local `outputs/cad-inspection-summary.jpg` as the single image to upload.

The Case 2 JSON key names a different BMP filename than the actual archive file. The loader uses the only BMP in that case and records a warning. Missing stencil pixels and borderline local-contrast values are preserved as uncertainty.

## Output colors

- Green: local photo evidence is consistent with a part being present.
- Red: local photo evidence is below the calibrated missing threshold.
- Amber: the evidence is ambiguous or metadata is incomplete.

The CAD mask view colors calibrated component regions with their result status. Amber CAD regions do not have a calibrated photo ROI in that view and remain uncertain in the JSON report.

## Problem Statement 2 architecture

1. Ingest the CAD solids/assembly tree, per-part IDs, revision, real image(s), camera metadata, and inspection recipe.
2. Render expected part masks from the CAD model for a selected inspection view, retaining units and feature tolerances.
3. Calibrate cameras and quality-check acquired images for blur, exposure, and distortion.
4. Estimate assembly pose from known landmarks and camera intrinsics; use planar registration only for a planar view.
5. Segment or detect individual real parts, associate them with CAD part IDs, and account for visibility and occlusion.
6. Compare observed and expected part presence, location, orientation, and dimensions in calibrated coordinates.
7. Apply versioned tolerances and confidence thresholds, then emit pass/fail/uncertain with an annotated, traceable report.
8. Capture reviewer corrections and additional lighting/camera/material cases to validate and improve the detector.
