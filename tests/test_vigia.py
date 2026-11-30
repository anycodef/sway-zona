"""Synthetic test for the change detector in bin/zona-vigia.

grim and `zona shot` are faked, so it runs anywhere (no Wayland needed):
    python3 tests/test_vigia.py
"""
import io
import json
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


def big(digit=None, cursor=False):
    """A large, mostly static monitoring panel (300x700) where only a digit changes."""
    a = np.zeros((300, 700), np.uint8)
    a[20:30, 20:680] = 180                      # static text rows
    if digit is not None:
        a[100:108, 300:300 + 5 * (digit + 1)] = 200  # a "digit": 40-80 px
    if cursor:
        a[250:270, 50:60] = 255                 # 10x20 block cursor
    b = io.BytesIO()
    Image.fromarray(a).convert("RGB").save(b, "PPM")
    return b.getvalue()


def run(seq, visible=None, resize_at=None, window=False):
    """Feed `seq` as successive grim samples; return sample indexes that triggered a shot.

    `visible`, if given, is one bool per loop iteration: whether the zone's
    workspace ("2") is on screen. Hidden iterations consume no sample.
    `window`: the zone was selected over a window ("W", 100x50 at 0,0), so it
    is captured with `grim -T` whether its workspace is visible or not.
    """
    state = tempfile.mkdtemp()
    geom = os.path.join(state, "geom")
    with open(geom, "w") as f:
        f.write("0,0 100x50\n" if window else "0,0 200x100\n")
    if window:
        with open(os.path.join(state, "win"), "w") as f:
            f.write("W\n")
    if visible is not None:
        with open(os.path.join(state, "ws"), "w") as f:
            f.write("2\n")
    shots, i, it = [], [0], [0]

    class R:
        returncode = 0
        stdout = b""

    def fake_run(cmd, **_):
        r = R()
        if cmd[:3] == ["swaymsg", "-t", "get_tree"]:
            r.stdout = json.dumps({"type": "root", "nodes": [{"type": "workspace", "name": "2", "nodes": [{
                "pid": 1, "foreign_toplevel_identifier": "W", "visible": False,
                "rect": {"x": 0, "y": 0, "width": 100, "height": 50},
                "window_rect": {"x": 0, "y": 0, "width": 100, "height": 50}}]}]}).encode()
            return r
        if cmd[0] == "swaymsg":
            vis = visible[it[0]] if it[0] < len(visible) else True
            it[0] += 1
            r.stdout = json.dumps([{"name": "2", "visible": vis}]).encode()
            if it[0] > len(visible) + len(seq):
                os.remove(geom)
            return r
        if cmd[0] == "grim":
            if i[0] >= len(seq):
                os.remove(geom)  # ends the loop, like `zona off`
                r.stdout = seq[-1]
            else:
                r.stdout = seq[i[0]]
                i[0] += 1
                if resize_at is not None and i[0] == resize_at:
                    with open(geom, "w") as f:  # what zona-marco writes on release
                        f.write("0,0 300x150\n")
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


def test_first_sample_is_captured():
    # The zone's "line" must never be empty: Mod+Alt+V right after activating works.
    assert run([frame(50)] * 3) == [0]


def test_caret_blink_is_ignored():
    assert run([frame(50)] * 3 + [frame(50, True), frame(50)] * 3) == [0]


def test_one_shot_per_change_after_it_settles():
    seq = (
        [frame(50)] * 3
        + [frame(120), frame(160)]  # transition: must not be captured
        + [frame(200)] * 4          # new slide, stable
        + [frame(10)] * 3           # another slide
    )
    assert run(seq) == [0, 6, 10]  # start + 2nd identical sample of each slide


def test_nothing_captured_while_on_another_workspace():
    # 3 samples on ws 2, then 5 iterations away (screen there shows something
    # else, but it must not even be sampled), then back: the zone changed
    # meanwhile, so it is captured once it is seen stable.
    seq = [frame(50)] * 3 + [frame(200)] * 3
    vis = [True] * 3 + [False] * 5 + [True] * 3
    assert run(seq, vis) == [0, 4]


def test_resizing_the_zone_captures_it_again():
    # Dragging a corner is an intent to capture: the new size is captured
    # right away, even though the content itself did not change.
    assert run([frame(50)] * 6, resize_at=3) == [0, 3]


def test_single_digit_change_in_large_zone_is_captured():
    # A number refreshing on a monitoring screen is a tiny fraction of the zone.
    seq = [big(0)] * 3 + [big(1)] * 3 + [big(2)] * 3
    assert run(seq) == [0, 4, 7]


def test_blinking_block_cursor_is_captured_at_most_once():
    seq = [big(0)] * 2 + [big(0, cursor=True)] * 2 + [big(0)] * 2 + [big(0, cursor=True)] * 2 + [big(0)] * 2
    assert run(seq) == [0, 3]
    # ...but a real change after the blinking is still captured
    assert run(seq + [big(5)] * 2) == [0, 3, 11]


def test_window_zone_is_watched_from_another_workspace():
    # Zone over a single window: its workspace is never visible, yet changes
    # are captured because the window itself is grabbed (grim -T).
    seq = [frame(50)] * 3 + [frame(200)] * 3
    assert run(seq, visible=[False] * 20, window=True) == [0, 4]


if __name__ == "__main__":
    test_first_sample_is_captured()
    test_caret_blink_is_ignored()
    test_one_shot_per_change_after_it_settles()
    test_nothing_captured_while_on_another_workspace()
    test_resizing_the_zone_captures_it_again()
    test_single_digit_change_in_large_zone_is_captured()
    test_blinking_block_cursor_is_captured_at_most_once()
    test_window_zone_is_watched_from_another_workspace()
    print("ok")
