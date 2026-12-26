# Lab 15 - Mapping with lidar (digits 9 1)

The robot drives through a field shaped like 9 and 1. The draft map from encoders + gyro is up to 9.5 cm wrong; the lidar fixes it.

| File | What it is |
|---|---|
| `report.pdf` (source: `report.md`) | the report: field, method, formulas, results |
| `lab15_91.qrs` | field and block program: **open this in TRIK Studio** |
| `Lab15_mapping.ipynb` | all calculations and plots (Colab: upload `lidar_91.txt` and `truth_91.csv`) |
| `lidar_91.txt` | log of the full run: for every step one line with 180 ranges (cm) and one with `encL, encR, gyro, time` |
| `truth_91.csv` | true pose from the simulator, used only to measure errors |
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

## Record the video

1. Open `lab15_91.qrs` in TRIK Studio, go to the 2D model, start the screen recording.
2. Press Run. The robot stands for 4 s, then drives for about 90 s and stops near the start.

Record from a **copy** of the `.qrs` in another folder: a run writes its own `lidar_91.txt`, and every run is slightly different.
The report belongs to the log saved here.
