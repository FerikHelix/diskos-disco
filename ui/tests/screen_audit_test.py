#!/usr/bin/env python3
"""Round-safe-area and UI-state render matrix.

Runs the production LVGL host renderer across themes, appearances, font sizes,
mirrored Disco and long/empty/error/disabled states.  The C audit classifies
bezel-intersecting rows inside masked vertical lists as ROUND_MASKED (documented
in docs/SCREEN_AUDIT.md); anything else outside the 360 px circle is a failure.
"""
import concurrent.futures
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

app = Path(__file__).resolve().parents[1]
subprocess.run(["make", "-s", "-C", str(app), "CROSS=", "host-render", "-j2"], check=True)
build_renderer = app / "tests/host_build/host-render"
fixture = app.parent / "docs/disco/modes.png"
assert fixture.exists(), fixture

THEMES = [6, 8, 9, 10, 11, 12, 13, 14, 15]
PAGES = [
    "home", "library", "queue", "settings", "modes", "info", "weather",
    "bt", "wifi", "saver", "quick", "eq", "bands", "stats", "shortcuts",
    "search", "zdate", "display", "network", "system",
]

def base_env(renderer, art):
    env = os.environ.copy()
    env.pop("DISKOS_ART_RACE_EXPECT_MISSING", None)
    env["AUDIT_ROUND"] = "1"
    env["ASSERT_NO_VERTICAL"] = "1"
    env["ZNP_PATH"] = str(art)
    return env

with tempfile.TemporaryDirectory(prefix="diskos-screen-audit-") as temp:
    tmp = Path(temp)
    renderer = tmp / "host-render"
    shutil.copy2(build_renderer, renderer)
    art = tmp / "cover.png"
    shutil.copyfile(fixture, art)

    cases = []
    def add(name, preset, variant, page, **extra):
        cases.append((name, preset, variant, page, {k: str(v) for k, v in extra.items()}))

    # Core screen x theme x appearance matrix.
    for theme in THEMES:
        for variant in (0, 1):
            for page in PAGES:
                add("core", theme, variant, "preview-" + page)

    # Small/large font-size matrix on the most typography-heavy screens.
    font_pages = ["home", "library", "queue", "settings", "modes", "info",
                  "weather", "bt", "quick", "stats", "shortcuts", "network", "eq"]
    for theme in [8, 10, 11, 12, 13, 14, 15]:
        for size in (0, 2):
            for page in font_pages:
                add("font", theme, 0, "preview-" + page, FONTSZ=size)

    # Mirrored Disco side and navigation layout.
    for variant in (0, 1):
        for page in ["home", "library", "queue", "settings", "modes", "info",
                     "weather", "bt", "wifi", "quick", "eq", "bands", "stats",
                     "shortcuts", "system", "network", "display"]:
            add("mirror", 10, variant, "preview-" + page, DISCO_SIDE=1)

    # Long Latin metadata and long lists.
    for theme in THEMES:
        for page in ["home", "library", "queue", "info"]:
            add("long", theme, 0, "preview-long-" + page)
        add("longqueue", theme, 0, "preview-queue", QUEUE_LONG=1)
        add("missingart", theme, 0, "preview-home", PREVIEW_MISSING_ART=1,
            ZNP_PATH=str(tmp / "missing-cover.png"))

    # CJK layout/fallback scenes.
    for theme in (11, 15):
        for size in (0, 1, 2):
            add("cjk", theme, 0, "cjk-font", FONTSZ=size)

    # Empty, disabled, loading and error states.
    for theme in [8, 9, 10, 11, 12, 13, 14, 15]:
        add("emptyqueue", theme, 0, "preview-queue", QUEUE_EMPTY=1, NOTRACK=1)
        add("bt-off", theme, 0, "preview-bt", BT_PREVIEW_OFF=1)
        add("bt-scan", theme, 0, "preview-bt", BT_PREVIEW_SCAN=1)
        add("notrack", theme, 0, "preview-home", NOTRACK=1)
    for theme in [8, 9, 10, 11, 12, 14, 15]:
        for variant in (0, 1):
            add("disabledqueue", theme, variant, "preview-queue", QUEUE_EMPTY=1,
                NOTRACK=1, REVIEW_QUEUE_DISABLED=1)
    for theme in [8, 10, 11, 12, 13, 14]:
        add("empty-stats", theme, 0, "preview-stats", STATS_EMPTY=1)
        add("weather-loading", theme, 0, "preview-weather", WX_EMPTY=1)
        add("weather-error", theme, 0, "preview-weather", WX_FAIL=1)
        add("weather-long", theme, 0, "preview-weather",
            WX_LOCATION="Llanfairpwllgwyngyll and a very long city name")

    # Search behaviour on the shared keyboard and Zune's pivot prompt.
    for theme in [8, 9, 10, 11, 12, 13, 14, 15]:
        add("search-go", theme, 0, "search-A-go")
        add("search-empty", theme, 0, "search--go")

    env = base_env(renderer, art)
    failures = []
    masked = 0

    def run_case(case):
        name, preset, variant, scene, extra = case
        out = tmp / f"{name}-{preset}-{variant}-{scene}-{len(extra)}.ppm"
        # unique output paths even for repeated tuples
        out = tmp / f"run-{abs(hash((name, preset, variant, scene, tuple(sorted(extra.items())), id(case))))}.ppm"
        e = env.copy()
        e.update(extra)
        r = subprocess.run([str(renderer), str(preset), str(variant), scene, "0", str(out)],
                           env=e, capture_output=True, text=True, timeout=45)
        text = r.stdout + "\n" + r.stderr
        return name, preset, variant, scene, extra, r.returncode, text

    workers = max(2, min(8, os.cpu_count() or 4))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for name, preset, variant, scene, extra, rc, text in pool.map(run_case, cases):
            if rc != 0 or "ROUND_VIOLATION" in text or "VERTICAL " in text or "Assertion" in text:
                detail = [ln for ln in text.splitlines()
                          if "ROUND_VIOLATION" in ln or "VERTICAL " in ln or "Assertion" in ln]
                failures.append((name, preset, variant, scene, extra, rc,
                                 "\n".join(detail[:4]) or text[-400:]))
            masked += text.count("ROUND_MASKED")

    if failures:
        for f in failures[:40]:
            print("FAIL", f)
        raise SystemExit(f"{len(failures)} audit failures out of {len(cases)} cases")

    print(f"PASS: screen audit matrix: {len(cases)} renders across {len(THEMES)} themes, "
          f"theme appearances, font sizes, mirrored Disco, long/CJK metadata and UI states "
          f"({masked} documented masked-list rows)")
