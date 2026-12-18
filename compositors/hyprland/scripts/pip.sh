#!/usr/bin/env bash
# Moves or resizes the floating video window (picture in picture) from the
# keyboard, so it never gets a click (a click on it is play/pause).
#   pip.sh left|right|up|down   move by 80 px (stays on screen)
#   pip.sh bigger|smaller       resize by 15 %, kept in 16:9
set -u
read -r addr x y w h mx my mw mh < <(python3 - <<'PY'
import json, subprocess
cl = json.loads(subprocess.run(["hyprctl", "clients", "-j"], capture_output=True, text=True).stdout)
mons = {m["id"]: m for m in json.loads(subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True, text=True).stdout)}
for c in cl:
    t = c.get("title", "").lower()
    if c.get("floating") and ("picture in picture" in t or "picture-in-picture" in t or t.startswith("incrustation")):
        m = mons.get(c["monitor"]) or next(iter(mons.values()))
        s = m["scale"] or 1
        print(c["address"], *c["at"], *c["size"], m["x"], m["y"], int(m["width"] / s), int(m["height"] / s))
        break
PY
)
[ -n "${mh:-}" ] || exit 0
step=80
case "${1:-}" in
    left)  x=$((x - step)) ;;
    right) x=$((x + step)) ;;
    up)    y=$((y - step)) ;;
    down)  y=$((y + step)) ;;
    bigger|smaller)
        if [ "$1" = bigger ]; then w=$((w * 115 / 100)); else w=$((w * 100 / 115)); fi
        [ "$w" -lt 240 ] && w=240
        [ "$w" -gt $((mw * 9 / 10)) ] && w=$((mw * 9 / 10))
        h=$((w * 9 / 16))
        hyprctl dispatch "hl.dsp.window.resize({ x = $w, y = $h, exact = true, window = \"address:$addr\" })" >/dev/null ;;
    *) echo "usage: pip.sh left|right|up|down|bigger|smaller" >&2; exit 2 ;;
esac
# Keep it on screen.
[ "$x" -lt "$mx" ] && x=$mx
[ "$y" -lt "$my" ] && y=$my
[ $((x + w)) -gt $((mx + mw)) ] && x=$((mx + mw - w))
[ $((y + h)) -gt $((my + mh)) ] && y=$((my + mh - h))
hyprctl dispatch "hl.dsp.window.move({ x = $x, y = $y, exact = true, window = \"address:$addr\" })" >/dev/null
