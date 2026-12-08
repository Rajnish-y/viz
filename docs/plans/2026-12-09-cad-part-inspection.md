# Implementation Plan: CAD Part Inspection Sample

## Overview

Create a small Python CLI that reads the supplied CAD/photo/mask archive, validates label metadata, compares aligned views conservatively, and writes annotated image evidence. Keep source images outside Git and use a separate output location for the required submission screenshot.

## Requirements

- Support both archive cases and their listed real-image variants using documented view-specific recipes.
- Handle filename-key mismatch and missing stencil pixels visibly.
- Highlight present, missing, and uncertain expected parts.
- Produce a combined one-file screenshot no larger than 1 MB.
- Include Problem Statement 2 architecture with requirements for a later calibrated 3D solution.
- Record meaningful Git commits.

## Architecture Changes

- `src/cad_inspector/`: archive loading, mask/mapping validation, image registration, part evidence classification, report rendering, and CLI.
- `docs/specs/2026-12-09-cad-part-inspection-design.md`: approved design and limitations.
- `docs/plans/2026-12-09-cad-part-inspection.md`: this execution plan.
- `README.md`, `pyproject.toml`: setup, invocation, dependencies, and output documentation.
- User-facing output: `outputs/cad-inspection-summary.jpg`, separate from the Git project.

## Implementation Steps

### Phase 1: Data reader and validation

1. **Define package and CLI** (File: `pyproject.toml`, `src/cad_inspector/cli.py`)
   - Action: establish a Python package and an archive/output-directory command.
   - Why: make the sample repeatable without hard-coded user paths.
   - Dependencies: None
   - Risk: Low
2. **Parse archive cases and metadata** (File: `src/cad_inspector/dataset.py`)
   - Action: discover paired images, masks, and mappings; normalize the Case 2 filename mismatch; retain warnings and unmapped stencil evidence.
   - Why: correct label-to-mask association is required before class decisions.
   - Dependencies: Step 1
   - Risk: Medium

### Phase 2: Per-image comparison

3. **Load view recipes** (File: `src/cad_inspector/recipes.py`, `config/sample_views.json`)
   - Action: validate per-photo normalized ROIs, expected stencil IDs, and thresholds. Record that the initial automatic feature registration yielded only 5 RANSAC inliers per image pair.
   - Why: these supplied views need explicit calibration to support conservative decisions.
   - Dependencies: Step 2
   - Risk: Medium
4. **Classify part evidence** (File: `src/cad_inspector/detection.py`)
   - Action: evaluate edge and intensity-variation evidence in configured photo-space ROIs and return present/missing/uncertain with reason and confidence; favor uncertain over unsupported claims.
   - Why: this fulfills the working sample while limiting unreliable conclusions.
   - Dependencies: Step 3
   - Risk: High
5. **Render annotated outputs** (File: `src/cad_inspector/report.py`)
   - Action: draw status overlays and summaries for each photo, then create and compress a single combined screenshot under 1 MB.
   - Why: provide interpretable evidence and satisfy the submission form.
   - Dependencies: Step 4
   - Risk: Medium

### Phase 3: Deliverable and documentation

6. **Document usage and architecture** (File: `README.md`)
   - Action: explain setup, CLI, output, limitations, and the extended calibrated 3D architecture.
   - Why: ensure the sample and both problem statements are understandable to reviewers.
   - Dependencies: Step 5
   - Risk: Low
7. **Run the supplied archive and save the screenshot** (File: `outputs/cad-inspection-summary.jpg`)
   - Action: execute the documented CLI on the supplied archive and inspect the generated evidence and file size.
   - Why: produce the required submission artifact and a working example.
   - Dependencies: Steps 1–6
   - Risk: Medium
8. **Review and commit** (File: repository)
   - Action: inspect the diff, ensure no source dataset is committed, and create commits for the design, implementation, and deliverable.
   - Why: provide reviewable history as requested.
   - Dependencies: Steps 1–7
   - Risk: Low

## Validation Strategy

- No separate test suite is planned. Verify the sample by running the actual supplied archive through the documented CLI, inspect the rendered output images, and confirm the combined image is at or below 1 MB.
- Inspect Git status and commit contents to ensure the original images are not included.

## Success Criteria

- [x] The CLI processes both cases and all supplied real-image variants.
- [x] Mapping mismatches and absent mask values are surfaced as warnings/uncertainty.
- [x] Per-photo result overlays and a combined screenshot are generated.
- [x] The final screenshot is one file at or below 1 MB (361,997 bytes on the supplied archive).
- [x] The architecture describes calibrated pose and geometry needs for location/dimension inspection.
- [x] Git history contains the approved design and implementation commits; the output screenshot is kept in the user-facing outputs folder.
