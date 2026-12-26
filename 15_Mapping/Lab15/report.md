# Lab 15 - Mapping with lidar, field 9 1

**Task.** The robot drives through a closed field shaped like the digits 9 and 1 in the TRIK 2D model. Encoders, gyro and lidar
are noisy. Find the robot path and the map of the walls.

**Answer in one table** (errors against the true pose of the simulator):

| Method | Sources | RMS error | Largest error | Loop-closure error |
|---|---|---|---|---|
| encoders | encoders | 59.4 cm | 125.3 cm | 125.3 cm, 43.7° |
| draft: encoders + gyro | encoders, gyro | 5.0 cm | 9.5 cm | 3.6 cm, 1.4° |
| **ICP + Kalman** | encoders, gyro, lidar | **1.8 cm** | 3.5 cm | 1.2 cm, 0.6° |
| **EKF SLAM** | encoders, gyro, lidar corners | **1.0 cm** | 2.8 cm | 0.8 cm, 0.3° |

![Draft map and map fixed with lidar](images/4_draft_vs_fixed.png)

*Left: draft map, scans placed with encoders + gyro. Right: the same scans after the lidar correction.*

## 1. Field

![Field plan](images/1_field_plan.png)

- Size 2.8 × 2.5 m, corridors 60 cm between wall centre lines, 14 numbered corners.
- The hole of the 9 is an island (corners 11-14).
- Frame: start pose = (0, 0, 0), x forward, y left.
- Route: up and down the 1, then the stem of the 9, around the island, back to the start with the same heading.

## 2. Program and noise

The program is the course file `Lidar_cipher.qrs` with small changes. The blocks and the pure-pursuit subprogram are the original ones.

| Change | Why |
|---|---|
| E3 = left wheel, E4 = right wheel, gyro sign flipped | y points to the left, as in the README |
| gyro = true rate · 1.01 + 0.3 °/s + noise 0.5 °/s | the 2D model has a perfect gyro |
| stand still for 3 s, use the mean gyro value as the bias | the bias would turn the whole map |
| new route, `K_pow` 200 → 400 | with wheel slip, 200 gave only half of the wanted speed |
| loop delay 1 → 40 ms | log 4 times smaller |

**All noise is inside the simulation.** Nothing is added in the notebook.

| Sensor | Source of the error |
|---|---|
| lidar | switch "realistic sensors" of the 2D model, about 1 cm |
| encoders | switches "realistic motors" and "realistic physics": the wheels slip |
| gyro | one line in the "Gyro angle" block (the switches do not change the gyro) |

## 3. Prediction: encoders + gyro

Encoders give the speed $v$, the gyro gives the turn rate $\omega$. During one step the robot drives on an arc:

$$x' = x + \frac{v}{\omega}\left(\sin(\theta+\omega\,dt)-\sin\theta\right),\quad
y' = y + \frac{v}{\omega}\left(\cos\theta-\cos(\theta+\omega\,dt)\right),\quad
\theta' = \theta+\omega\,dt$$

**Jacobian G.** Differentiate by $x$, $y$, $\theta$. $x$ and $y$ appear only as "+ x" and "+ y", so they give the identity.
Only the column of $\theta$ is left:

$$\frac{\partial x'}{\partial\theta} = \frac{v}{\omega}\left(\cos(\theta+\omega\,dt)-\cos\theta\right) = -(y'-y),\qquad
\frac{\partial y'}{\partial\theta} = \frac{v}{\omega}\left(\sin(\theta+\omega\,dt)-\sin\theta\right) = x'-x$$

$$G=\begin{pmatrix}1&0&-(y'-y)\\0&1&x'-x\\0&0&1\end{pmatrix},\qquad \bar\Sigma = G\,\Sigma\,G^T + R$$

Meaning: a heading error moves the next position sideways, and the longer the step, the more. Landmarks do not move, so their part of $G$ is
the identity.

**R** (per step of 40 ms): 1 mm, 1 mm, 0.03°. Over 2300 steps this gives $1\,\mathrm{mm}\cdot\sqrt{2300}\approx 5$ cm and 1.4°, which is
the drift of encoders + gyro in this run.

## 4. Merging the three sources: ICP + Kalman filter

| Source | Good at | Bad at | Role |
|---|---|---|---|
| encoders | distance of a short step | slip | predict |
| gyro | turning | drift | predict |
| lidar + ICP | absolute place on the map | noise, needs a first guess | correct |

1. **Predict** with encoders + gyro every 40 ms.
2. **ICP** every 0.2 s: pair each scan point with the nearest map point, find the best rotation and shift, repeat.
   The predicted pose is the first guess.
3. **Correct** with the ICP pose $z$. It is a full pose, so $H = I$:
   $K = \bar\Sigma(\bar\Sigma+Q)^{-1}$, $\;\mu = \bar\mu + K(z-\bar\mu)$, $\;\Sigma=(I-K)\bar\Sigma$.
4. Add the scan to the map after every 15 cm or 15°.

$Q$: 1 cm and 0.5°.

![One ICP step](images/3_icp_step.png)

*The worst moment of the draft. ICP puts the scan on the map. The remaining error is the error of the map itself at this place.*

## 5. Corners

A corner is the intersection of two neighbouring wall lines at 70-110°. Parameters: gap 8 cm + 0.07·d, split and merge tolerance 3 cm,
shortest wall 15 cm.

**Result:** 1088 corners in 461 scans, **2.4 per scan** (from 0 to 5).

One change to the README: the sign $s$ (island corner or inside corner) comes from the side to which the wall turns.
On a first run the README rule ("nearer than the middle of its two walls") gave 68 wrong signs of 1087, the turn rule gave 0.

![Corners in one scan](images/5_corners.png)

## 6. EKF SLAM

State: pose and all corners, $\mu=(x,y,\theta,\,m_{1x},m_{1y},s_1,\dots)$, size 45. A corner is measured as distance, bearing and sign.
With $\delta = m_j-(x,y)$ and $q=\delta_x^2+\delta_y^2$:

$$\hat z=\left(\sqrt q,\;\; \mathrm{atan2}(\delta_y,\delta_x)-\theta,\;\; s_j\right)$$

**Jacobian H.** Use $\partial\delta_x/\partial x=-1$, $\partial\delta_x/\partial m_x=+1$ (same for y), then the chain rule:

- distance: $\;\partial\sqrt q/\partial x = -\delta_x/\sqrt q$, $\;\partial\sqrt q/\partial y=-\delta_y/\sqrt q$, $\;\partial\sqrt q/\partial\theta=0$;
- bearing: $\;\partial\,\mathrm{atan2}/\partial\delta_x=-\delta_y/q$ and $\partial\,\mathrm{atan2}/\partial\delta_y=\delta_x/q$, so
  $\;\partial\hat\phi/\partial x=\delta_y/q$, $\;\partial\hat\phi/\partial y=-\delta_x/q$, $\;\partial\hat\phi/\partial\theta=-1$;
- corner columns: the same as the $x$, $y$ columns with the opposite sign;
- sign: depends only on $s_j$.

$$H=\frac1q\begin{pmatrix}-\sqrt q\,\delta_x&-\sqrt q\,\delta_y&0&\sqrt q\,\delta_x&\sqrt q\,\delta_y&0\\
\delta_y&-\delta_x&-q&-\delta_y&\delta_x&0\\0&0&0&0&0&q\end{pmatrix}$$

**Q**: 1 cm, 0.5°. While the robot stood still, the corners spread by 0.8 cm and 0.25-0.39°; the values are rounded up.

![EKF SLAM map](images/6_slam_map.png)

### Corner errors

| Corner | Plan x, y (cm) | Estimate x, y (cm) | Error (cm) | 95 % ellipse, half-axes (cm) | Plan inside |
|---|---|---|---|---|---|
| 1 | -88.2, -28.2 | -88.0, -27.8 | 0.5 | 1.0 × 0.9 | yes |
| 2 | 88.2, -28.2 | 88.1, -28.0 | 0.3 | 1.0 × 0.9 | yes |
| 3 | 88.2, 218.2 | 86.3, 217.8 | 2.0 | 2.5 × 1.0 | no |
| 4 | 31.8, 218.2 | 30.9, 217.2 | 1.3 | 2.5 × 1.1 | yes |
| 5 | 31.8, 28.2 | 30.8, 28.4 | 0.9 | 1.1 × 0.9 | yes |
| 6 | -31.8, 28.2 | -31.1, 28.0 | 0.7 | 1.1 × 0.9 | yes |
| 7 | -31.8, 218.2 | -32.4, 217.8 | 0.8 | 2.2 × 1.1 | yes |
| 8 | -188.2, 218.2 | -188.0, 218.6 | 0.5 | 2.6 × 1.1 | yes |
| 9 | -188.2, 61.7 | -187.7, 62.7 | 1.1 | 1.8 × 1.1 | yes |
| 10 | -88.2, 61.7 | -88.7, 61.4 | 0.6 | 1.3 × 1.0 | yes |
| 11 | -131.8, 118.2 | -130.9, 119.9 | 1.8 | 1.9 × 1.1 | no |
| 12 | -88.2, 118.2 | -88.5, 118.5 | 0.3 | 1.6 × 0.9 | yes |
| 13 | -88.2, 161.8 | -88.9, 161.8 | 0.7 | 2.0 × 1.1 | yes |
| 14 | -131.8, 161.8 | -131.8, 161.8 | 0.1 | 2.0 × 1.2 | yes |

Mean error 0.8 cm, largest 2.0 cm, 12 of 14 plan corners inside the ellipse. Corners far from the start have longer ellipses,
because the pose was less certain when they were seen.

## 7. Uncertainty over time

![Uncertainty](images/7_uncertainty.png)

- The uncertainty **grows** when the robot enters a new part of the field: into the 1 (10-23 s) and around the 9 (50-65 s).
- It **drops** when old corners come back into view (35 s, 80 s). An old corner was placed on the map when the pose was still good.
  Its position is known better than the robot's, so it corrects the pose.
- Through the covariance between pose and corners, one old corner also corrects the corners seen before it.
- At the U-turn (24 s) the true error reaches 2.8 cm, more than twice the estimated uncertainty: the constant `R` is too small for sharp turns.

## 8. Loop closure

The robot stops when its **own noisy estimate** says "I am back". In truth it stopped at (-7.7, 2.2) cm. A good method must find this offset.

| | End pose x, y (cm), heading | Error |
|---|---|---|
| encoders + gyro | -4.9, 0.0, 1.1° | 3.6 cm, 1.4° |
| ICP + Kalman | -6.6, 2.5, 1.9° | 1.2 cm, 0.6° |
| EKF SLAM | -7.2, 1.6, 2.2° | 0.8 cm, 0.3° |
| last scan matched directly to the first scan | -7.6, 2.2, 2.8° | - |
| **true** | **-7.7, 2.2, 2.5°** | |

The direct scan match confirms the offset without the simulator's true pose.

## 9. Effect of R and Q

| Setting | RMS error | Largest error | Mean corner error | Final uncertainty |
|---|---|---|---|---|
| baseline | 1.0 cm | 2.8 cm | 0.8 cm | 0.8 cm |
| R × 10 | 1.1 cm | 3.1 cm | 1.2 cm | 1.4 cm |
| R × 0.1 | 1.5 cm | 3.6 cm | 0.8 cm | 0.4 cm |
| Q × 10 | 1.5 cm | 3.6 cm | 0.8 cm | 1.3 cm |
| Q × 0.1 | 1.1 cm | 3.1 cm | 1.2 cm | 0.4 cm |

- **Only the ratio R/Q changes the path**: R × 10 and Q × 0.1 give the same errors, and so do R × 0.1 and Q × 10.
- Large R/Q: the filter trusts the lidar, the path is noisier. Small R/Q: it trusts the odometry and follows its drift.
- The absolute size changes only the reported uncertainty. R × 0.1 and Q × 0.1 claim 0.4 cm, which is too optimistic.

## 10. Without known correspondences

Here the name of a corner is the nearest plan corner to its odometry position. This works because the odometry error (up to 9.5 cm) is
smaller than half of the smallest distance between two corners (44 cm between the island corners).

If the names are wrong, the filter merges two different corners into one. It then becomes sure of a wrong pose, and later correct
measurements cannot repair it. **Test:** with names taken from the encoder-only path the RMS error jumps from 1.0 to **63.4 cm**, while the
filter reports an uncertainty of only 3.1 cm.

Without a plan the filter must choose the name itself (§10.3): compare a corner with all map corners by the Mahalanobis distance, take the
most likely one, and create a new corner if none fits.

## 11. Comparison and limits

![All methods](images/8_comparison.png)

- **EKF SLAM is more accurate here** because all corners stay correlated with the pose, so an old corner repairs the whole map.
  In ICP + Kalman the old map points stay where they were placed.
- **ICP + Kalman is simpler and more general:** it needs no corners and no plan, and it draws the full wall map.
- **Second run of the same program**, same settings: draft 4.6 cm, ICP + Kalman 1.6 cm, EKF SLAM 1.0 cm RMS. The result repeats.
  Its mean corner error was 1.5 cm and only 10 of 14 plan corners were inside the 95 % ellipses, so the ellipses are a little too small.
- Every run is random. All other numbers here belong to the saved log.
- Simulation only; the lab does not use the real robot.
