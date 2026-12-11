# Roadmap — Autonomous Driving Stack in CARLA

Camera + radar (+ GNSS/IMU). Lidar is prepared but switched off.
About 26 weeks of work; leave buffer around exam periods.

| Phase | Weeks | Where |
|---|---|---|
| 0 — Scaffolding | 1–2 | rig |
| 1 — Vertical slice | 3 | rig |
| Side track — Backprop in C++ | 3–5 | laptop |
| 2 — Camera perception | 4–13 | code on laptop, training on rig |
| 3 — Radar processing | 5–8 | laptop, on recorded logs |
| 4 — Ego state estimation | 9–11 | laptop |
| 5 — Tracking and fusion | 12–16 | both |
| 6 — Planning and control | 15–20 | laptop (2D sim), then rig |
| 7 — Integration and evaluation | 21–26 | rig |

## Principles

- **Ground truth first.** Build each module on CARLA's ground truth (true ego pose, true actor positions), then swap in your own estimates. When something breaks, you know which module did it.
- **Test and measure before moving on.** Each module gets a unit test and a logged metric.
- **Write as you go.** Write each section of the paper when you finish the task it describes.
- **Keep runs reproducible.** Fixed seeds, configuration in files, results in version control.
- **Fit noise on real data, test in CARLA.** CARLA's sensors are noise-free unless told otherwise. Fit each noise model on a real dataset, read CARLA's exact values and add the fitted noise in our own code, so ground truth stays clean and we know exactly which noise a result was tested against. Then check the result on held-out real data. See [Real data](#real-data-kitti-and-nuscenes).

## Writing conventions

- State the result, then derive it. Exception: when the point is *why* the result has its form (quintic trajectories, cross-entropy from maximum likelihood), pose the question, derive, then box the answer.
- Try each derivation on paper before reading someone else's.
- End every derivation with a sanity check: limits, units or a special case.

---

## Phase 0 — Scaffolding (weeks 1–2)

- [ ] Install CARLA 1.0 on the rig and run it with `-RenderOffScreen -quality-level=Low`. If it runs out of video memory (12 GB on the 5070), fall back to 0.9.16, which needs a separate Python ≤ 3.12 environment. Keep all `carla` calls inside `src/sim/` so switching versions touches one package
- [ ] Download KITTI raw (a few drives, with OXTS) and nuScenes mini; both are licensed for non-commercial use only
- [ ] Frame conversions: CARLA's left-handed frame ↔ right-handed (flip y, negate yaw), KITTI and nuScenes calibration ↔ our frames. One function each, with tests (round trip, a known point, determinant of the rotation is +1)
- [ ] Install a PyTorch build with CUDA 12.8+; confirm `torch.cuda.get_device_capability()` returns `(12, 0)`
- [X] Repo: one package per stage under `src/` (`sim`, `sensors`, `perception`, `radar`, `estimation`, `tracking`, `planning`, `control`, `evaluation`) plus `paper/`
- [X] `Measurement` type and `SensorModel` interface (`h`, `jacobian`, `noise`), with tests, before any sensor code
- [ ] Rig config: camera, radar, GNSS, IMU with mounting transforms; lidar listed but disabled
- [ ] Logger in synchronous mode with a fixed time step (0.05 s / 20 Hz to start). Per tick:
  - [ ] RGB, semantic and depth images
  - [ ] Radar detections, GNSS, IMU
  - [ ] True ego state
  - [ ] True state and bounding box of every actor (needed for tracking evaluation in Phase 5)
- [ ] Overlay check: true 3D boxes of nearby cars projected into the camera image
- [ ] Overlay check: radar detections projected into the camera image
- [ ] Determine CARLA's radar velocity sign convention empirically
- [ ] **Write:** Ch. 2 — frames, transform inverse, pinhole model, measurement interface, change of handedness
- [ ] **Milestone:** both overlays line up; an hour of logged driving replays cleanly

## Phase 1 — Vertical slice (week 3)

- [ ] Route via CARLA's `GlobalRoutePlanner` (placeholder until Phase 6)
- [ ] Pure pursuit with fixed lookahead
- [ ] P-controller on speed
- [ ] Radar brake rule: brake if a dynamic return in the corridor ahead is closer than a threshold
- [ ] Eval harness v0: collision sensor, lane-invasion sensor, route completion
- [ ] One results file per run, tagged with seed and config
- [ ] **Write:** bicycle model and pure pursuit derivations (Ch. 8)
- [ ] **Milestone:** completes a fixed route without traffic; baseline numbers recorded

## Side track — Backprop in C++ (weeks 3–5, laptop)

Doing this just before Phase 2 keeps the conv backward derivation fresh for Ch. 3.

- [ ] Tensor type
- [ ] Dense layer, forward and backward
- [ ] Conv layer, forward and backward
- [ ] SGD
- [ ] Gradient checking with central differences
- [ ] Train on MNIST
- [ ] Train on CIFAR-10
- [ ] **Write:** Appendix A

## Phase 2 — Camera perception (weeks 4–13)

### 2a. Data (week 4)
- [ ] Collect ~10k frames across several weather presets and at least two towns
- [ ] Hold out one whole town as the test set
- [ ] Map CARLA semantic tags to 8–10 classes

### 2b. Segmentation (weeks 5–8)
- [ ] Model, loss, training loop, mIoU metric
- [ ] Overfit a single batch on CPU
- [ ] Train on the rig in BF16
- [ ] Class-imbalance ablation: plain cross-entropy vs. weighted vs. focal
- [ ] Optional: train on Cityscapes and compare with published numbers
- [ ] **Decision point (week 9):** if segmentation is far from usable, run the pretrained-backbone ablation now to find out whether the problem is the architecture or the data

### 2c. Lanes (weeks 8–9)
- [ ] IPM homography
- [ ] RANSAC polynomial fit in bird's-eye view

### 2d. Detection (weeks 9–12)
- [ ] CenterNet-style head on the shared encoder: heatmap, size, offset
- [ ] Peak decoding
- [ ] mAP metric
- [ ] Scale the dataset to ~50k frames if detection is data-starved

### 2e. Detections as measurements (weeks 12–13)
- [ ] Bearing from box centre
- [ ] Ground-plane range from box bottom edge
- [ ] Fit R_cam as a function of range from validation residuals
- [ ] Optional: run the detector on KITTI or nuScenes images and refit R_cam there, to measure how much worse it gets on real images

- [ ] **Write:** Ch. 3, one section at a time as each part lands
- [ ] **Milestone:** model runs in the loop fast enough for the control rate; R_cam fitted from data, not guessed

## Phase 3 — Radar processing (weeks 5–8, in parallel, laptop on logs)

- [ ] Parse detections and transform to the vehicle frame
- [ ] Filter ground and out-of-range returns
- [ ] Fit σ_r, σ_φ, σ_ṙ on nuScenes radar: residuals of detections against the annotated boxes they fall in
- [ ] Add that noise to CARLA's radar detections in our own code
- [ ] Match CARLA's radar to the real unit where it can be: horizontal field of view, range, points per second
- [ ] Static/dynamic separation using ground-truth ego velocity
- [ ] Doppler ego velocity by least squares
- [ ] Wrap the ego-velocity estimate in RANSAC
- [ ] Compare against ground truth; plot the condition number
- [ ] Run the same estimator on nuScenes against the CAN-bus ego speed
- [ ] Switch static/dynamic separation to your own ego-velocity estimate
- [ ] DBSCAN clustering on (x, y, λṙ)
- [ ] Cluster precision/recall against the logged actors
- [ ] **Write:** Ch. 4 and the radar noise section of Ch. 2
- [ ] **Milestone:** ego-velocity error small and stable; clusters reliably find the vehicles ahead

## Phase 4 — Ego state estimation (weeks 9–11, laptop)

- [ ] Fit IMU white noise and bias on stationary stretches of KITTI raw (Allan variance)
- [ ] GNSS noise: KITTI's OXTS is RTK-grade (centimetres), so take consumer-GNSS σ from a datasheet and say so in Ch. 2
- [ ] 2D bicycle-model simulator with synthetic GNSS/IMU noise from the fitted values (reused in Phase 6)
- [ ] Linear KF on a toy problem
- [ ] EKF with the bicycle model
- [ ] Check the hand-derived Jacobian against finite differences
- [ ] Tune Q and R until NIS sits inside its χ² bounds
- [ ] Doppler velocity update
- [ ] Run on CARLA logs
- [ ] GNSS dropout test
- [ ] Run on KITTI raw drives with degraded OXTS as the GNSS input and the original OXTS as ground truth
- [ ] **Write:** Ch. 5
- [ ] **Milestone:** EKF beats raw GNSS; NIS consistent; Doppler measurably improves velocity

## Phase 5 — Tracking and fusion (weeks 12–16)

- [ ] Synthetic measurements generated from ground-truth actors plus noise
- [ ] Single target: radar measurement model
- [ ] Single target: camera measurement model
- [ ] Single target: fused; check the covariance shrinks as the fusion proposition predicts
- [ ] Gating
- [ ] Hungarian assignment (scipy's `linear_sum_assignment` to start)
- [ ] M-of-N track management
- [ ] Class belief per track
- [ ] Switch to real measurements from Phases 2 and 3
- [ ] HOTA/MOTA evaluation with TrackEval
- [ ] **Write:** Ch. 6
- [ ] **Milestone:** fused lead-vehicle range error beats both sensors alone; track IDs survive a cut-in

## Phase 6 — Planning and control (weeks 15–20)

### Controllers (2D simulator first)
- [ ] Stanley
- [ ] PID with anti-windup
- [ ] Time-gap following
- [ ] MPC (cvxpy or OSQP to start)

### Planning
- [ ] Own A* on the road graph, replacing `GlobalRoutePlanner`
- [ ] Behaviour state machine with hysteresis
- [ ] Frenet conversion
- [ ] Quintic/quartic trajectory generation
- [ ] Sampling and cost function
- [ ] Collision checks against predicted tracks

- [ ] Port to CARLA
- [ ] **Write:** Ch. 7 and 8
- [ ] **Milestone:** handles a hard-braking lead vehicle and a cut-in without collision

## Phase 7 — Integration and evaluation (weeks 21–26)

- [ ] Swap in every real module
- [ ] Measure latency per stage
- [ ] Fallback stop
- [ ] Script scenarios (ScenarioRunner or own scripts)
- [ ] Fix seeds and decide the number of repetitions
- [ ] Sensor ablation: camera only, radar only, camera + radar
- [ ] Other ablations: no EKF, EKF without Doppler, pretrained backbone, reduced resolution, pure pursuit vs. Stanley vs. MPC
- [ ] Real-data check: report the ego filter on KITTI and the radar pipeline on nuScenes next to the CARLA numbers
- [ ] Noise ablation: noise-free CARLA vs. CARLA with the fitted noise, to show how optimistic noise-free results are
- [ ] Optional: move the runtime loop to C++
- [ ] **Write:** Ch. 9, 10 and 11
- [ ] **Write:** Ch. 1 and the abstract (last)
- [ ] **Milestone:** ablation table filled from real runs

---

## Real data: KITTI and nuScenes

Real datasets supply the noise; CARLA supplies exact ground truth and scenarios we control. The loop:

1. Fit a noise model on real data.
2. Add that noise to CARLA's exact readings in our own code (not with CARLA's noise parameters).
3. Develop and test the algorithm in CARLA.
4. Re-check on held-out real data.

What each dataset is used for:

| | KITTI raw | nuScenes | Waymo Open |
|---|---|---|---|
| Camera | yes, with 3D boxes | 6 cameras, with 3D boxes | 5 cameras |
| Radar | none | 5 units (Continental ARS 408), 2D, with Doppler | none |
| IMU / GNSS | OXTS RT3003, raw at 100 Hz (RTK-grade) | none raw; CAN-bus add-on has ego speed and yaw rate | poses only |
| Used for | IMU noise and bias, ego filter on real drives, R_cam | radar noise, Doppler ego velocity, R_cam | not needed for now |

Things to get right:

- **Match the sensors.** Set CARLA's camera resolution and field of view from the dataset's calibration, and its radar's field of view and range from the real unit.
- **Frames.** CARLA is left-handed (x forward, y right, z up) with rotations in degrees; KITTI and nuScenes are right-handed. A change of handedness is not a rigid transform (Ch. 2), so convert once, at the boundary, and test it.
- **Timing.** Synchronous mode with `fixed_delta_seconds` matching the dataset's rate where results are compared directly.
- **nuScenes radar is already processed.** It gives filtered 2D detections with ego-motion-compensated velocity; CARLA gives raw range, azimuth, elevation and radial velocity. Compare like with like.
- **Learned camera models transfer badly** between CARLA and real images. Geometric and statistical models (noise, filters, calibration) transfer well.

## Optional — Adding lidar

- [ ] Enable lidar in the rig config
- [ ] Processing step that emits measurements through the common interface
- [ ] `SensorModel` for lidar (`h`, `jacobian`, `noise`)
- [ ] Add lidar rows to the ablation
- [ ] Flip `\withlidarfalse` to `\withlidartrue` in `paper/main.tex`
- [ ] **Write:** Ch. 4b and the lidar sections in Ch. 2, 5, 6 and 10