"""Synthetic test for the change detector in bin/zona-vigia.

grim and `zona shot` are faked, so it runs anywhere (no Wayland needed):
    python3 tests/test_vigia.py
"""
import io
import os
import runpy
import subprocess
import sys
import tempfile
import time

import numpy as np
from PIL import Image

VIGIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bin", "zona-vigia")


def frame(v, caret=False):
    a = np.zeros((50, 100), np.uint8)
    a[10:40, 10:90] = v
    if caret:
        a[5:8, 5] = 255  # 3 px blinking text cursor
    b = io.BytesIO()
    Image.fromarray(a).convert("RGB").save(b, "PPM")
    return b.getvalue()


def run(seq):
    """Feed `seq` as successive grim samples; return sample indexes that triggered a shot."""
    state = tempfile.mkdtemp()
    geom = os.path.join(state, "geom")
    with open(geom, "w") as f:
        f.write("0,0 200x100\n")
    shots, i = [], [0]

    class R:
        returncode = 0
        stdout = b""

    def fake_run(cmd, **_):
        r = R()
        if cmd[0] == "grim":
            if i[0] >= len(seq):
                os.remove(geom)  # ends the loop, like `zona off`
                r.stdout = seq[-1]
            else:
                r.stdout = seq[i[0]]
                i[0] += 1
        else:
            shots.append(i[0] - 1)
        return r

    real_run, real_sleep = subprocess.run, time.sleep
    subprocess.run, time.sleep = fake_run, lambda _s: None
    sys.argv = ["zona-vigia", state, "zona"]
    try:
        runpy.run_path(VIGIA, run_name="__main__")
    finally:
        subprocess.run, time.sleep = real_run, real_sleep
    return shots


def test_caret_blink_is_ignored():
    assert run([frame(50)] * 3 + [frame(50, True), frame(50)] * 3) == []


def test_one_shot_per_change_after_it_settles():
    seq = (
        [frame(50)] * 3
        + [frame(120), frame(160)]  # transition: must not be captured
        + [frame(200)] * 4          # new slide, stable
        + [frame(10)] * 3           # another slide
    )
    assert run(seq) == [6, 10]  # 2nd identical sample of each slide


if __name__ == "__main__":
    test_caret_blink_is_ignored()
    test_one_shot_per_change_after_it_settles()
    print("ok")
