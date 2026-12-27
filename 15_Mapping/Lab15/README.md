# Lab 15 - Mapping with lidar (digits 9 1)

The robot drives through a field shaped like 9 and 1. The draft map from encoders + gyro is up to 9.5 cm wrong; the lidar fixes it.

| File | What it is |
|---|---|
| `report.pdf` (source: `report.md`) | the report: field, method, formulas, results |
| `lab15_91.qrs` | field and block program: **open this in TRIK Studio** |
| `Lab15_mapping.ipynb` | all calculations and plots (Colab: upload `lidar_91.txt` and `truth_91.csv`) |
| `lidar_91.txt` | log of the full run: for every step one line with 180 ranges (cm) and one with `encL, encR, gyro, time` |
| `truth_91.csv` | true pose from the simulator, used only to measure errors |
| `simulation_91.mp4` | video of one full run in TRIK Studio (3.5 min, original speed) |
| `make_program.py` | builds the `.qrs` from the course file `../Lidar_cipher.qrs`; the list `EDITS` shows every change |
| `run_sim.py` | runs the program without a window and saves `lidar_91.txt` and `truth_91.csv` |

## How it works

```
encoders + gyro --> predict the pose ----------------+
                                                      +--> pose and map
lidar --> ICP: match scan to map ----> correct pose --+      Part A
lidar --> wall corners --------------> EKF SLAM -----+       Part B
```

## Professor's points and where they are

| Point | Where |
|---|---|
| 1. noise directly in the TRIK simulation | block "Gyro angle" and the three "realistic" switches; report, section 2 |
| 2. position from lidar with ICP | notebook, section 4 |
| 3. merge with the Kalman filter, 3 sources | notebook, section 5; report, section 4 |
| 4. another SLAM method | EKF SLAM: notebook, sections 7-8 |
| 5. draft map and fixed map | notebook, section 6; first figure of the report |

## Run it in TRIK Studio

1. Open `lab15_91.qrs` and go to the 2D model.
2. **Before every run** put the robot back on the red cross: small white button with an arrow, above the Run button.
3. Press Run. The robot stands for 4 s, then drives one lap and stops near the start (93 s on the TRIK clock, longer on a slow computer).

Run does not move the robot back by itself. The program assumes that it starts on the cross and looks to the right, so from any
other place it follows the route in the wrong place and gets stuck at a wall.

Run a **copy** of the `.qrs` in another folder: a run writes its own `lidar_91.txt`, and every run is slightly different.
The report belongs to the log saved here.
