#!/usr/bin/env python3
"""zona_grab.py STATE_DIR png|ppm  — escribe la imagen de la zona en stdout.

Dos modos:
  - ventana: si al elegir la zona había una sola ventana debajo (STATE/win),
    se captura ESA ventana con `grim -T` y se recorta la zona. Funciona aunque
    la ventana esté en un escritorio que no se ve (sway la sigue renderizando
    para la captura).
  - pantalla: si no hay ventana registrada, ya no existe o la zona se sale de
    ella, se captura la región de la pantalla con `grim -g`, solo si el
    escritorio de la zona está a la vista.
Sale con 3 si la zona no se puede capturar ahora (pantalla y otro escritorio).

También se usa como módulo desde zona-vigia (grab()) y desde zona (window_at()).
"""
import io
import json
import os
import re
import subprocess
import sys

from PIL import Image

NOT_CAPTURABLE = 3


def _read(state, name):
    try:
        with open(os.path.join(state, name)) as f:
            return f.read().strip()
    except OSError:
        return ""


def parse_geom(g):
    m = re.fullmatch(r"(-?\d+),(-?\d+) (\d+)x(\d+)", g.strip())
    return tuple(map(int, m.groups())) if m else None


def _swaymsg(kind):
    r = subprocess.run(["swaymsg", "-t", kind], capture_output=True)
    return json.loads(r.stdout)


def _windows(node, ws=None):
    """(nodo, escritorio) de cada ventana del árbol de sway."""
    if node.get("type") == "workspace":
        ws = node.get("name")
    if node.get("pid") and node.get("foreign_toplevel_identifier"):
        yield node, ws
    for c in node.get("floating_nodes", []) + node.get("nodes", []):
        yield from _windows(c, ws)


def _content_rect(n):
    r, wr = n["rect"], n["window_rect"]
    return r["x"] + wr["x"], r["y"] + wr["y"], wr["width"], wr["height"]


def _inside(zone, rect):
    x, y, w, h = zone
    rx, ry, rw, rh = rect
    return rx <= x and ry <= y and x + w <= rx + rw and y + h <= ry + rh


def window_at(geom, ws):
    """Identificador de la ventana visible que contiene toda la zona, o ''.

    Las flotantes van primero porque están por encima de las de mosaico.
    """
    zone = parse_geom(geom)
    tree = _swaymsg("get_tree")
    wins = [(n, w) for n, w in _windows(tree) if w == ws and n.get("visible")]
    wins.sort(key=lambda nw: nw[0].get("type") != "floating_con")
    for n, _ in wins:
        if _inside(zone, _content_rect(n)):
            return n["foreign_toplevel_identifier"]
    return ""


def _grab_window(win, zone):
    try:
        node = next((n for n, _ in _windows(_swaymsg("get_tree"))
                     if n["foreign_toplevel_identifier"] == win), None)
    except (ValueError, KeyError):
        return None
    if node is None:
        return None
    rect = _content_rect(node)
    if not _inside(zone, rect):
        return None
    r = subprocess.run(["grim", "-T", win, "-t", "ppm", "-"], capture_output=True)
    if r.returncode != 0:
        return None
    img = Image.open(io.BytesIO(r.stdout))
    s = img.width / rect[2] if rect[2] else 1  # escala del búfer (HiDPI)
    x, y, w, h = zone
    left, top = round((x - rect[0]) * s), round((y - rect[1]) * s)
    return img.crop((left, top, left + round(w * s), top + round(h * s)))


def _ws_visible(ws):
    if not ws:
        return True
    try:
        return any(w["name"] == ws and w["visible"] for w in _swaymsg("get_workspaces"))
    except (ValueError, TypeError, KeyError):
        return True


def grab(state):
    """Imagen PIL de la zona, o None si ahora no se puede capturar."""
    zone = parse_geom(_read(state, "geom"))
    if zone is None:
        return None
    win = _read(state, "win")
    if win:
        img = _grab_window(win, zone)
        if img is not None:
            return img
    if not _ws_visible(_read(state, "ws")):
        return None
    x, y, w, h = zone
    r = subprocess.run(["grim", "-t", "ppm", "-g", f"{x},{y} {w}x{h}", "-"],
                       capture_output=True)
    if r.returncode != 0:
        return None
    return Image.open(io.BytesIO(r.stdout))


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--window-at":
        # zona_grab.py --window-at "X,Y WxH" WS
        print(window_at(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""))
        return 0
    state, fmt = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "png")
    img = grab(state)
    if img is None:
        return NOT_CAPTURABLE
    img.save(sys.stdout.buffer, "PNG" if fmt == "png" else "PPM")
    return 0


if __name__ == "__main__":
    sys.exit(main())
