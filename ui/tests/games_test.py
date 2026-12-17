#!/usr/bin/env python3
"""Host render coverage for the built-in Flappy Bird and Space Invaders screens."""
from pathlib import Path
import os, subprocess, tempfile

app = Path(__file__).resolve().parents[1]
subprocess.run(["make", "-s", "-C", str(app), "CROSS=", "host-render", "-j2"], check=True)
exe = app / "tests/host_build/host-render"
# The production themes span dark/light palettes; exercise the built-in games in each family.
themes = [10, 11, 12, 9, 13, 8, 15]
with tempfile.TemporaryDirectory(prefix="diskos-games-") as td:
    tmp = Path(td)
    conf = app / "tests/host_build/diskos.conf"
    for preset in themes:
        for variant in (0, 1):
            for page in ("flappy-land", "flappy-play", "flappy-pause", "flappy-over",
                         "invaders-land", "invaders-play", "invaders-pause", "invaders-over"):
                out = tmp / f"{preset}-{variant}-{page}.ppm"
                env = {**os.environ, "REVIEW_GAMES": "1", "AUDIT_VERTICAL": "1", "ASSERT_NO_VERTICAL": "1"}
                conf.unlink(missing_ok=True)
                subprocess.run([str(exe), str(preset), str(variant), page, "0", str(out)],
                               env=env, check=True, timeout=20, stdout=subprocess.DEVNULL)
                assert out.stat().st_size == 360 * 360 * 3 + len(b"P6\n360 360\n255\n")
    for preset in (10, 11):
        for variant in (0, 1):
            for page in ("flappy-test", "invaders-test"):
                conf.unlink(missing_ok=True)
                r = subprocess.run([str(exe), str(preset), str(variant), page, "0", "/dev/null"],
                                   env={**os.environ, "REVIEW_GAMES": "1"}, capture_output=True, text=True, timeout=20)
                assert r.returncode == 0, r.stdout + r.stderr
                assert r.stdout.startswith("PASS:")
print(f"PASS: {len(themes)*2*8} game render scenes across themes/light-dark and 4 real-pointer interaction runs")
