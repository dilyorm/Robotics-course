"""Lab 15: run lab15_91.qrs in the TRIK 2D model without a window (about 2 minutes).

    python run_sim.py

Writes  lidar_91.txt : the log written by the block program (this is what the robot knows)
        truth_91.csv : the true pose t, x, y, theta from the simulator (used only to measure errors)

The same log appears when lab15_91.qrs is started in TRIK Studio by hand; only truth_91.csv needs this script.
"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parents[1] / "trik-studio-skill" / "trik-studio" / "scripts" / "sim.py"
PX = 0.0035                                    # one pixel of the 2D model in metres

work = Path(tempfile.mkdtemp(prefix="lab15_"))
subprocess.run([sys.executable, SIM, "run", HERE / "lab15_91.qrs", "--mode", "diagram",
                "--timeout", "240", "--workdir", work], check=True)
shutil.copy(work / "lidar_91.txt", HERE)

rows = ["t,x,y,theta"]
for p in json.loads((work / "traj.json").read_text(encoding="utf-8")):
    if "rotation" in p and p["timestamp"] % 40 == 30:                 # the moments of the log
        a = math.radians(p["rotation"])
        # p = corner of the 50 px robot box; the axle is 15 px behind the box centre; y points down
        x, y = p["x"] + 25 - 15 * math.cos(a), p["y"] + 25 - 15 * math.sin(a)
        rows.append(f"{p['timestamp'] / 1000:.2f},{x * PX:.4f},{-y * PX:.4f},{-a:.5f}")
(HERE / "truth_91.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
print("saved lidar_91.txt and truth_91.csv")
