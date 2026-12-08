# CAD Part Inspection Sample — Design

## Goal

Build a reproducible Python sample that compares the supplied rendered assembly and per-part mask with real photographs, reports visible expected parts as present, missing, or uncertain, and creates an annotated output image. Also document how the prototype could be extended to inspect location and dimensions.

## Requirements from the assignment

- Problem Statement 1: identify parts expected from the CAD image that are visible in, or missing from, a real image; highlight the findings.
- Problem Statement 2: describe a high-level architecture for validating part location and dimensions.
- Submission form: provide an output screenshot as one file, no larger than 1 MB.
- Keep the sample runnable against the supplied ZIP without committing the large source images.

## Dataset findings

- The archive has two cases, each with a rendered foreground image, one or more real photographs, a BMP part mask, and a JSON name-to-stencil mapping.
- Case 1 is a front view with four real-image variants; Case 2 is a rear view with a single real photograph.
- Both JSON maps list 32 part entries. Mask pixel values do not cover every listed stencil value, and Case 2's JSON bitmap key differs from the actual BMP filename. The loader must make filename resolution explicit and report incomplete or ambiguous label evidence.
- The data provides raster renders and masks, but no native 3D CAD geometry, camera intrinsics, calibration targets, or physical dimension reference. Absolute dimensions and fully hidden parts cannot be verified from this package alone.

## Approaches considered

1. **Train an object detector/segmenter.** Rejected for the first sample: two cases and a handful of photos are insufficient to train and measure reliable part-level performance.
2. **Compare aligned CAD render and real photo with conventional vision.** Recommended for the fixed-view sample: use the labeled mask to derive expected regions, register corresponding assembly views, inspect local evidence, and return a conservative present/missing/uncertain status. This gives an explainable baseline without a training phase.

## Proposed design

### Input and validation

- Read the ZIP without modifying it.
- Discover case folders and pair foreground image, real photos, mask, and JSON mapping.
- Resolve a JSON mapping key to a mask by exact filename first; if it differs, use a unique, explainable fallback and record the mismatch.
- Decode the mask's stencil channel only after checking channel distributions and mapping consistency. Preserve per-stencil regions and component counts.
- Treat a listed stencil with no mask pixels, an unreadable file, or a low-confidence photo match as uncertain; never silently infer absence from incomplete metadata.

### Problem Statement 1: working sample

- Start with explicit view recipes for this archive. Recipes contain normalized image-space ROIs for the visible fasteners in each supplied view. The CAD mask and JSON mapping provide part IDs and names; recipes define where those parts are expected in each known real-photo view.
- An initial SIFT feature-matching probe between the CAD renders and physical photos produced only 5 RANSAC inliers per pair. That evidence is too weak to use automatic CAD-to-photo registration safely for this dataset. Do not silently project CAD locations through a low-confidence transform.
- Inspect each configured ROI using local edge and intensity-variation evidence. Classify each part as present, missing, or uncertain using view-specific thresholds; missing mask values, unmapped labels, or out-of-view regions remain uncertain.
- Emit one report entry for every JSON-mapped part in every supplied photo. Only calibrated ROIs can receive a photo-based present/missing decision; other mapped parts remain explicitly uncertain with a reason.
- Keep ROI recipes and detection thresholds replaceable. A future capture workflow can add per-camera calibration and a segmentation/detection model once more labeled views are available.
- Generate per-photo overlays and a compact combined contact sheet with the result and legend.
- Compress the combined screenshot to a single PNG or JPEG at or below 1 MB and record its final size.

### Problem Statement 2: high-level architecture

1. **Asset ingestion:** CAD solids and assembly tree, per-part IDs, revision, inspection recipe, real image(s), camera calibration and metadata.
2. **View planning and rendering:** render expected silhouettes/instance masks from camera pose or selected inspection view; attach units and tolerances to each part/feature.
3. **Image acquisition and calibration:** calibrated, controlled camera; distortion correction; exposure/quality checks.
4. **Registration and pose:** estimate assembly pose from landmarks or geometric features; use robust planar registration only for planar views, or calibrated 3D pose estimation when CAD landmarks and camera intrinsics are available.
5. **Part localization:** detect/segment instances using CAD-generated synthetic examples plus labeled real images; associate detections with expected part IDs.
6. **Presence and pose comparison:** match expected and observed instances; flag missing/extra parts; compare projected location, orientation, and dimensions after scale/pose recovery.
7. **Decision and evidence:** apply configurable tolerances and confidence thresholds; emit pass/fail/uncertain, per-part measurements, overlay, and traceable report.
8. **Continuous improvement:** capture reviewer corrections and new camera/material/lighting cases; version models and inspection recipes.

## Limits and risks

- The sample uses view-specific configured ROIs and thresholds; it does not claim to generalize to new camera positions. A new view needs a calibrated inspection recipe before automatic decisions are trustworthy.
- Homography assumes a planar or near-planar observed surface. The assembly is 3D, so a single homography cannot correctly project all faces.
- Repeated small fasteners, reflections, occlusion, lighting changes, and texture differences between render and photo can create false matches. The small dataset is not enough to claim production accuracy.
- Reliable dimension checks require the native CAD geometry (or known 3D landmarks), camera calibration, a physical scale reference, and tolerances; those inputs are absent.

## Acceptance

- A command-line Python sample can open the supplied archive, produce per-image annotated results from calibrated view recipes, handle the Case 2 mapping-key mismatch, and label ambiguous evidence as uncertain.
- Every mapped part has an explicit status and evidence reason in the JSON report; the image summarizes the status counts and highlights only calibrated photo regions.
- A combined screenshot is delivered as one file at or below 1 MB.
- Architecture notes distinguish what the current sample can demonstrate from the additional geometry, calibration, and training data needed for real dimensional inspection.
- The code and documentation are committed in Git; source sample images are excluded from commits.

## Research references

- [OpenCV Features2D and Homography tutorial](https://docs.opencv.org/4.x/d7/dff/tutorial_feature_homography.html): feature matches and `findHomography` can map corresponding points for a known view. The sample's own CAD-to-photo probe did not produce enough inliers to trust that mapping.
- [OpenCV solvePnP pose estimation](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html): a calibrated 3D extension can estimate pose from corresponding 3D object points, 2D image points, and camera intrinsics/distortion.
- [Ultralytics instance segmentation](https://docs.ultralytics.com/tasks/segment): instance segmentation outputs a separate mask per object and is a plausible later detector when labeled real examples are available.
