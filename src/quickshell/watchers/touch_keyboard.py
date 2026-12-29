#!/usr/bin/env python3
# Tells the on-screen keyboard what it cannot see itself: the user tapping the
# screen (finger or pen) and the focused window or workspace changing.
# Signals: RTMIN+1 tap, RTMIN+2 double tap, RTMIN+3 window changed.
# Needs the user in the `input` group, like tabletmode.sh.

import array, fcntl, os, re, select, socket, struct, subprocess, time

EVENT = struct.Struct("llHHi")
EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
BTN_TOUCH = 0x14a
ABS_X, ABS_Y, ABS_MT_X, ABS_MT_Y, ABS_MT_ID = 0x00, 0x01, 0x35, 0x36, 0x39

TAP_MAX_S, TAP_MAX_MM = 0.35, 5
DOUBLE_S, DOUBLE_MM = 0.4, 20
# A tap is reported late, so the app has moved its text focus by then.
SETTLE_S = 0.25


def signal_keyboard(n):
    # Only our patched build: the stock one would be killed by these signals.
    subprocess.run(["pkill", f"-RTMIN+{n}", "-f", r"^[^ ]*wvkbd-mobintl .*--tap-only"])


def resolution(fd, axis):
    info = array.array("i", [0] * 6)  # struct input_absinfo
    fcntl.ioctl(fd, 0x80184540 + axis, info)  # EVIOCGABS
    return info[5] or 100  # units per mm


class Screen:
    def __init__(self, path, pen):
        self.fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        self.pen = pen
        self.x_axis, self.y_axis = (ABS_X, ABS_Y) if pen else (ABS_MT_X, ABS_MT_Y)
        self.res = (resolution(self.fd, self.x_axis), resolution(self.fd, self.y_axis))
        self.pos = [0, 0]
        self.fingers = 0
        self.down = None  # (time, position or None until the first frame)
        self.multi = False

    def read(self):
        """Returns the position (mm) of each tap completed."""
        data = os.read(self.fd, EVENT.size * 64)
        for _, _, kind, code, value in EVENT.iter_unpack(data):
            if kind == EV_ABS and code == self.x_axis:
                self.pos[0] = value / self.res[0]
            elif kind == EV_ABS and code == self.y_axis:
                self.pos[1] = value / self.res[1]
            elif kind == EV_ABS and code == ABS_MT_ID and not self.pen:
                self.fingers += -1 if value == -1 else 1
            elif kind == EV_KEY and code == BTN_TOUCH and self.pen:
                self.fingers = value
            elif kind == EV_SYN and code == 0:
                tap = self.frame()
                if tap:
                    yield tap

    def frame(self):
        now = time.monotonic()
        if self.fingers > 0:
            if self.down is None:
                self.down = (now, tuple(self.pos))
                self.multi = False
            self.multi |= self.fingers > 1
            if distance(self.down[1], self.pos) > TAP_MAX_MM:
                self.multi = True  # a drag, not a tap
        elif self.down is not None:
            start, where = self.down
            self.down = None
            if not self.multi and now - start <= TAP_MAX_S:
                return where


def distance(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def screens():
    found = []
    with open("/proc/bus/input/devices") as f:
        for block in f.read().split("\n\n"):
            name = re.search(r'Name="(.*?)"', block)
            event = re.search(r"Handlers=.*?(event\d+)", block)
            prop = re.search(r"PROP=(\w+)", block)
            # INPUT_PROP_DIRECT: a screen, not a touchpad.
            if not (name and event and prop and int(prop[1], 16) & 2):
                continue
            label = name[1].lower()
            if "finger" in label or "touchscreen" in label or label.endswith("pen"):
                found.append(Screen("/dev/input/" + event[1], label.endswith("pen")))
    return found


def hyprland_events():
    s = socket.socket(socket.AF_UNIX)
    s.connect("{}/hypr/{}/.socket2.sock".format(
        os.environ["XDG_RUNTIME_DIR"], os.environ["HYPRLAND_INSTANCE_SIGNATURE"]))
    return s


def main():
    devices = {s.fd: s for s in screens()}
    events = hyprland_events()
    buffer, focus = b"", {}
    pending = None  # (deadline, double)
    last = (0, (0, 0))
    while True:
        timeout = max(0, pending[0] - time.monotonic()) if pending else None
        ready, _, _ = select.select([events, *devices], [], [], timeout)
        for r in ready:
            if r is events:
                chunk = events.recv(4096)
                if not chunk:
                    return
                *lines, buffer = (buffer + chunk).split(b"\n")
                for line in lines:
                    name, _, value = line.partition(b">>")
                    # activewindow(v1) also fires on title changes: not used.
                    if name in (b"activewindowv2", b"workspacev2", b"activespecialv2"):
                        if focus.get(name) != value:
                            focus[name] = value
                            signal_keyboard(3)
            else:
                for where in devices[r].read():
                    now = time.monotonic()
                    double = now - last[0] <= DOUBLE_S and distance(where, last[1]) <= DOUBLE_MM
                    last = (now, where)
                    pending = (now + SETTLE_S, double)
        if pending and time.monotonic() >= pending[0]:
            signal_keyboard(2 if pending[1] else 1)
            pending = None


if __name__ == "__main__":
    main()
