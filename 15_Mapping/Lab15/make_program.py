"""Lab 15: build lab15_91.qrs from the professor's Lidar_cipher.qrs.

    python make_program.py

The block diagram stays the professor's. This script does only two things:
  1. replaces a few lines inside existing blocks  -> EDITS
  2. replaces the field with the digits 9 and 1   -> CORNERS, ISLAND, SWITCHES

Coordinates: metres, start pose = (0, 0), x = forward (right on the screen), y = left (up on the screen).
"""
import html
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "Lidar_cipher.qrs"
OUT = HERE / "lab15_91.qrs"

# ---------------------------------------------------------------- 1. the program
# (block type, old text, new text); every old text must occur exactly once
EDITS = [
    # A. frame of the README: y to the LEFT, so E3 = left wheel, E4 = right wheel
    ("Function", "theta_l = encoder4;\ntheta_r = encoder3;", "theta_l = encoder3;\ntheta_r = encoder4;"),
    ("TrikV6EnginesForward", "control_r", "go * control_L"),       # motor M3
    ("TrikV6EnginesForward", "control_l", "go * control_r"),       # motor M4
    ("TrikV6EnginesForward", "go * control_L", "go * control_l"),

    # B. gyro: noise is added here, inside the simulation; the first 3 s give the bias
    ("Function", "gyro = gyroscope[2] ;",
     "-- the 2D model has a perfect gyro, so its errors are added here\n"
     "noise = (random(1001) + random(1001) + random(1001) - 1500) / 500; -- normal, std = 1\n"
     "gyro = -1.01 * gyroscope[2] + 300 + 500 * noise; -- 1 % scale, 0.3 deg/s bias, 0.5 deg/s noise"),
    ("Function", "t = time(); -- reading internal time",
     "t = time(); -- reading internal time\n\n"
     "go = max(0, sgn(t - t_start - 4000)); -- 0 = stand still (1 s timer + 3 s in the log), 1 = drive\n"
     "gyro_sum = gyro_sum + (1 - go) * gyro;\n"
     "n = n + (1 - go);\n"
     "bias = gyro_sum / n; -- mean gyro while standing"),
    ("Function", "gyro_inc = gyro /1000", "gyro_inc = go * (gyro - bias) /1000"),
    ("Function", "gyro_inc = 0.0;", "gyro_inc = 0.0;\nt_start = time();\ngyro_sum = 0;\nn = 0;"),

    # C. route: up and down the 1, then the 9 around its island, back to the start pose
    ("Function", "X_ref = {0.0, 0.6, 0.6, 2.1, 2.1, 1.3};\nY_ref = {0.0, 0.0, 1.3, 1.3, 0.0, 0.0};",
     "X_ref = {0, 0.67, 0.67, 0.53, 0.53, -0.6, -0.6, -1.6, -1.6, -0.6, -0.6, 0};\n"
     "Y_ref = {0, 0   , 1.8 , 1.8 , 0   , 0   , 1.9 , 1.9 , 0.9 , 0.9 , 0   , 0};"),
    ("Function", "last_seg = 4; ", "last_seg = 10;"),

    ("Function", "K_pow = 200.0; ", "K_pow = 400.0; "),            # calibrated: 200 gives only 0.06 m/s with slip

    # D. one loop pass = 40 ms (was 10 ms): the log is 4 times smaller
    ("Timer", "1", "40"),

    # E. name of the log
    ("TrikRemoveFile", "lidar_cipher_.txt", "lidar_91.txt"),
    ("TrikWriteToFile", "lidar_cipher_.txt", "lidar_91.txt"),
]
KEY = {"Function": "Body", "TrikV6EnginesForward": "Power", "Timer": "Delay",
       "TrikRemoveFile": "File", "TrikWriteToFile": "File"}

# ---------------------------------------------------------------- 2. the field
CORNERS = [(-0.9, -0.3), (0.9, -0.3), (0.9, 2.2), (0.3, 2.2), (0.3, 0.3),          # 1..5   bottom, digit 1
           (-0.3, 0.3), (-0.3, 2.2), (-1.9, 2.2), (-1.9, 0.6), (-0.9, 0.6)]        # 6..10  digit 9
ISLAND = [(-1.3, 1.2), (-0.9, 1.2), (-0.9, 1.6), (-1.3, 1.6)]                      # 11..14 hole of the 9
SWITCHES = ["realisticSensors", "realisticMotors", "realisticPhysics"]             # lidar noise, motor noise, slip


def edit_blocks(files):
    for block, old, new in EDITS:
        hits = 0
        for name in files:
            if f"/logical/RobotsMetamodel/RobotsDiagram/{block}/" not in name or name.endswith("/"):
                continue
            xml = files[name].decode("utf-8")
            m = re.search(rf'key="{KEY[block]}" value="([^"]*)"', xml)
            text = html.unescape(m.group(1))
            found = text == old if block != "Function" else text.count(old) == 1
            if found:
                hits += 1
                text = html.escape(text.replace(old, new)).replace("\n", "&#xa;")
                files[name] = (xml[:m.start(1)] + text + xml[m.end(1):]).encode("utf-8")
        assert hits == 1, (hits, block, old)


def edit_world(files):
    xml = files["worldModel.xml"].decode("utf-8")
    sample = re.search(r"<wall [^>]*/>", xml).group(0)
    walls, k = [], 0
    for loop in (CORNERS, ISLAND):
        for (x1, y1), (x2, y2) in zip(loop, loop[1:] + loop[:1]):
            k += 1                                       # the 2D model has y pointing down
            w = re.sub(r'begin="[^"]*" end="[^"]*"', f'begin="{x1:g}:{-y1:g}" end="{x2:g}:{-y2:g}"', sample)
            walls.append(re.sub(r"\{[^}]*\}", "{00000000-0000-4000-8000-%012d}" % k, w))
    xml = re.sub(r"<walls>.*?</walls>", lambda m: "<walls>" + "".join(walls) + "</walls>", xml, flags=re.S)
    # the wheel axle stands on (0, 0): the robot box is 17.5 x 17.5 cm, its axle is 3.5 cm from the back
    xml = re.sub(r'<robot direction="[^"]*" position="[^"]*">', '<robot direction="0" position="-0.035:-0.0875">', xml)
    xml = re.sub(r"<startPosition [^>]*/>",
                 '<startPosition direction="0" id="{00000000-0000-4000-8000-000000000099}" x="0.0525" y="0"/>', xml)
    for s in SWITCHES:
        xml = xml.replace(f'{s}="false"', f'{s}="true"')
    files["worldModel.xml"] = xml.encode("utf-8")


def main():
    with zipfile.ZipFile(TEMPLATE) as z:
        infos = z.infolist()
        files = {i.filename: z.read(i.filename) for i in infos}
    edit_blocks(files)
    edit_world(files)
    # the template also carries an old Python program that is not this diagram: remove it
    meta = files["metaInfo.xml"].decode("utf-8")
    files["metaInfo.xml"] = re.sub(r'\s*<info key="activeCode\w*" type="\w+" value="[^"]*"/>', "", meta).encode("utf-8")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for i in infos:
            z.writestr(i, files[i.filename])
    print("built", OUT.name, "with", len(EDITS), "edits")


if __name__ == "__main__":
    main()
