#!/usr/bin/env python3
"""Host-only performance measurements for the runtime-performance change.

Build first with `make -C ui CROSS= host-render` (and diskos-artdec comes from the
same host build). Every number here is a host measurement and directionally only:
real-Disc frame pacing, memory and latency must be recorded separately.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path

app = Path(__file__).resolve().parents[1]
renderer = app / "tests/host_build/host-render"
artdec = app / "tests/host_build/diskos-artdec"


def png(width, height, rgb):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xffffffff)
    raw = (b"\0" + bytes(rgb) * width) * height
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def gradient_png(width=1024, height=1024):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xffffffff)
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            row += bytes(((x * 7 + y * 3) & 255, (x * 3 + y * 5) & 255, (x + y * 7) & 255))
        rows.append(bytes(row))
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(b"".join(rows), 1)) + chunk(b"IEND", b""))


def median(values):
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def run(cmd, env=None, timeout=120):
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"command failed ({proc.returncode}): {' '.join(map(str, cmd))}\n{proc.stdout}\n{proc.stderr}")
    return proc


def parse_perf_lines(text):
    metrics = {}
    for line in text.splitlines():
        if not line.startswith(("PERF", "SETTLED", "NULL_MENU")):
            continue
        parts = line.split()
        if len(parts) == 2 and parts[0] == "NULL_MENU_STYLES":
            metrics["menu_style_events"] = int(parts[1])
            continue
        if len(parts) == 2 and parts[0] == "NULL_MENU_COLORS":
            metrics["menu_color_writes"] = int(parts[1])
            continue
        if len(parts) < 3:
            continue
        if parts[0] == "PERF" and parts[1] == "full":
            metrics["full_ms_frame"] = float(parts[2])
        elif parts[0] == "PERF" and parts[1] == "idle":
            metrics["idle_ms_s"] = float(parts[2])
        elif parts[0] == "PERF" and parts[1] == "startup":
            metrics["startup_" + parts[2] + "_ms"] = float(parts[3])
        elif parts[0] == "PERF" and parts[1] == "scroll":
            if parts[2] == "theme":
                mode = int(parts[3].split("=", 1)[1])
                metrics.setdefault("row_ms_frame", {})[str(mode)] = float(parts[5].split("=", 1)[1])
            elif parts[2] == "zune":
                scene = int(parts[3].split("=", 1)[1])
                metrics.setdefault("row_ms_frame", {})[str(scene)] = float(parts[5].split("=", 1)[1])
        elif parts[0] == "PERF" and parts[1] == "entry":
            target = parts[2]
            values = {}
            for field in parts[3:]:
                key, _, value = field.partition("=")
                if key in ("first", "avg"):
                    values[key + "_ms"] = float(value)
            metrics.setdefault("targets", {})[target] = values
        elif parts[0] == "SETTLED":
            scene = int(parts[1])
            entry = metrics.setdefault("settled", {})
            entry[str(scene)] = {
                "styles": int(parts[2].split("=", 1)[1]),
                "us": int(parts[3].split("=", 1)[1]),
            }
    return metrics


def host_render(tmp, preset, variant, page, art, extra=None, timeout=90):
    out = tmp / "out.ppm"
    env = {**os.environ, "ZNP_PATH": str(art), "CFG_INT": "disco_hints=2", **(extra or {})}
    (app / "tests/host_build/diskos.conf").unlink(missing_ok=True)
    start = time.monotonic()
    proc = run([str(renderer), str(preset), str(variant), page, "0", str(out)], env=env, timeout=timeout)
    wall_ms = (time.monotonic() - start) * 1000.0
    return parse_perf_lines(proc.stdout + "\n" + proc.stderr), wall_ms, proc


def measure_startup(tmp, art):
    results = {}
    for preset in (10, 11, 13):
        walls, phases = [], {}
        for _ in range(3):
            metrics, wall_ms, _ = host_render(tmp, preset, 0, "preview-home", art,
                                              {"PERF_STARTUP": "1", "PERF": "1"})
            walls.append(wall_ms)
            for key, value in metrics.items():
                if key.startswith("startup_") and key.endswith("_ms"):
                    phases.setdefault(key, []).append(value)
        entry = {"wall_ms": round(median(walls), 2)}
        for key, values in phases.items():
            entry[key] = round(median(values), 2)
        results[str(preset)] = entry
    return results


def measure_screen_entry(tmp, art):
    results = {}
    for preset in (10, 11, 13):
        runs = []
        for _ in range(3):
            metrics, _, _ = host_render(tmp, preset, 0, "preview-home", art, {"PERF_ENTRY": "1"})
            runs.append(metrics.get("targets", {}))
        entry = {}
        for target in sorted({k for r in runs for k in r}):
            values = [r[target] for r in runs if target in r]
            entry[target] = {
                "first_ms": round(median([v["first_ms"] for v in values]), 2),
                "avg_ms": round(median([v["avg_ms"] for v in values]), 2),
            }
        results[str(preset)] = entry
    return results


def measure_theme_rendering_one(tmp, preset, variant, page, art):
    metrics, _, proc = host_render(tmp, preset, variant, page, art, {"PERF": "1", "DISKOS_PERF": "1"})
    entry = {
        "full_ms_frame": metrics.get("full_ms_frame"),
        "idle_ms_s": metrics.get("idle_ms_s"),
    }
    apply_costs = [int(line.split("cost=", 1)[1].split("ms", 1)[0])
                   for line in proc.stderr.splitlines() if "artwork-apply cost=" in line]
    if apply_costs:
        entry["artwork_apply_ms"] = median(apply_costs)
    return entry


def measure_theme_rendering(tmp, art):
    results = {}
    cases = [(p, v, "preview-home") for p in (6, 8, 9, 10, 11, 12, 13) for v in (0, 1)]
    cases += [(p, v, "preview-" + page) for p in (10, 11, 13) for v in (0, 1)
              for page in ("np", "quick", "settings")]
    for preset, variant, page in cases:
        results[f"{preset}/v{variant}/{page}"] = measure_theme_rendering_one(tmp, preset, variant, page, art)
    return results


def measure_scroll(tmp, art):
    results = {}
    presets = [(10, "disco", {"REVIEW_THEME_SCROLL": "1"}),
               (11, "null", {"REVIEW_THEME_SCROLL": "1"}),
               (12, "squash", {"REVIEW_THEME_SCROLL": "1"}),
               (13, "zune", {"REVIEW_ZUNE_SCROLL_PERF": "1"})]
    for preset, name, env in presets:
        runs = []
        for _ in range(3):
            metrics, _, _ = host_render(tmp, preset, 0, "preview-home", art, {**env, "PERF": "1"})
            runs.append(metrics)
        entry = {}
        modes = sorted({m for r in runs for m in r.get("row_ms_frame", {})})
        if modes:
            entry["row_ms_frame"] = {
                mode: round(median([r["row_ms_frame"][mode] for r in runs if mode in r.get("row_ms_frame", {})]), 3)
                for mode in modes
            }
        if "settled" in runs[0]:
            entry["settled"] = {}
            for scene in sorted(runs[0]["settled"]):
                entry["settled"][scene] = {
                    "styles": runs[0]["settled"][scene]["styles"],
                    "us": median([r["settled"][scene]["us"] for r in runs if scene in r.get("settled", {})]),
                }
        if "menu_style_events" in runs[0]:
            entry["menu_style_events"] = median(r["menu_style_events"] for r in runs if "menu_style_events" in r)
            entry["menu_color_writes"] = median(r["menu_color_writes"] for r in runs if "menu_color_writes" in r)
        results[name] = entry
    return results


def measure_artwork_decode(tmp, decode_png):
    results = {}
    for mode in ("art", "art-sharp", "poster", "saver", "roulette"):
        times = []
        for i in range(5):
            if mode in ("art", "art-sharp"):
                outdir = tmp / f"{mode}-out-{i}"
                outdir.mkdir()
                cmd = [str(artdec), mode, str(decode_png), str(outdir)]
                if mode == "art-sharp":
                    cmd.append(str(tmp / f"art-sharp-{i}.bgra"))
            else:
                cmd = [str(artdec), mode, str(decode_png), str(tmp / f"{mode}-{i}.bin")]
            start = time.monotonic()
            run(cmd, timeout=60)
            times.append((time.monotonic() - start) * 1000.0)
        results[mode + "_ms"] = round(median(times), 2)
    return results


def measure_artwork_cache(tmp):
    sd = tmp / "sd"
    sd.mkdir()
    root = tmp / "artcache-bench"
    root.mkdir()
    source = root / "bench.c"
    source.write_text(r'''
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include <sys/stat.h>
#include "artcache.h"
int sd_io_begin(void){return 1;}
void sd_io_end(void){}
int sd_write_begin(void){return 1;}
void sd_write_end(void){}
static long long us(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000000LL+t.tv_nsec/1000;}
static void put32(unsigned char *p, uint32_t v){p[0]=v; p[1]=v>>8; p[2]=v>>16; p[3]=v>>24;}
static void write_bmp(const char *path, int n){
    uint32_t stride = ((uint32_t)n * 3 + 3) & ~3u, dsz = stride * (uint32_t)n, total = 54 + dsz;
    FILE *f = fopen(path, "wb");
    unsigned char h[54] = {0};
    h[0] = 'B'; h[1] = 'M'; put32(h + 2, total); put32(h + 10, 54); put32(h + 14, 40);
    put32(h + 18, (uint32_t)n); put32(h + 22, (uint32_t)n); h[26] = 1; h[28] = 24;
    put32(h + 34, dsz);
    fwrite(h, 1, sizeof h, f);
    unsigned char row[4096] = {0};
    for(int y = 0; y < n; y++) fwrite(row, 1, stride, f);
    fclose(f);
}
int main(int argc, char **argv){
    if(argc != 2) return 2;
    const char *dir = argv[1];
    char track[512], sharp[512], cover[512], thumb[512], bg[512], out1[512], out2[512], out3[512];
    snprintf(track, sizeof track, "%s/album/track.flac", dir);
    snprintf(sharp, sizeof sharp, "%s/sharp.bgra", dir);
    snprintf(cover, sizeof cover, "%s/c.bmp", dir);
    snprintf(thumb, sizeof thumb, "%s/t.bmp", dir);
    snprintf(bg, sizeof bg, "%s/b.bmp", dir);
    char subdir[512];
    snprintf(subdir, sizeof subdir, "%s/album", dir);
    mkdir(subdir, 0777);
    FILE *tf = fopen(track, "wb"); fputs("identity", tf); fclose(tf);
    FILE *sf = fopen(sharp, "wb"); static unsigned char sharpbuf[364 * 364 * 4]; fwrite(sharpbuf, 1, sizeof sharpbuf, sf); fclose(sf);
    write_bmp(cover, 148); write_bmp(thumb, 42); write_bmp(bg, 360);
    char fp[24];
    if(artcache_key(track, fp, sizeof fp) != 0) return 3;
    artcache_put_sharp_if(track, fp, sharp);
    snprintf(out1, sizeof out1, "%s/out-sharp.bgra", dir);
    long long t0 = us();
    for(int i = 0; i < 50; i++) if(artcache_get_sharp(track, out1) != 0) return 4;
    long long t1 = us();
    artcache_put(track, cover, thumb, bg);
    char co[512], to[512], bo[512];
    snprintf(co, sizeof co, "%s/out-c.bmp", dir);
    snprintf(to, sizeof to, "%s/out-t.bmp", dir);
    snprintf(bo, sizeof bo, "%s/out-b.bmp", dir);
    long long t2 = us();
    for(int i = 0; i < 50; i++) if(artcache_get(track, co, to, bo) != 0) return 5;
    long long t3 = us();
    printf("sharp_hit_us=%lld\nthree_hit_us=%lld\n", (t1 - t0) / 50, (t3 - t2) / 50);
    return 0;
}
''')
    exe = root / "bench"
    cc = os.environ.get("CC", "cc")
    run([cc, "-O2", "-std=gnu11", "-D_GNU_SOURCE", "-DLV_CONF_INCLUDE_SIMPLE",
         f'-DART_SD_ROOT="{sd}"', "-I" + str(app), "-ffunction-sections", "-fdata-sections",
         "-Wl,--gc-sections", str(source), str(app / "artcache.c"), str(app / "art.c"),
         "-lm", "-o", str(exe)])
    out = run([str(exe), str(root)]).stdout
    metrics = {}
    for line in out.splitlines():
        key, _, value = line.partition("=")
        metrics[key] = int(value)
    return metrics


def measure_library_db(tmp):
    import sqlite3
    db_file = tmp / "song.db"
    con = sqlite3.connect(db_file)
    cur = con.cursor()
    cur.execute("CREATE TABLE SONG(ID INTEGER PRIMARY KEY,PATH,NAME,TITLE,ALBUM,ARTIST,GENRE,DURATION,TRACK,DISC,"
                "IS_CUE,IS_ISO,ALBUM_ARTIST,TITLE_CODE,NAME_CODE,ARTIST_CODE,ALBUM_CODE,GENRE_CODE,ALBUM_ARTIST_CODE);")
    rows = []
    for i in range(3000):
        artist_no, album_no, track_no = i // 10, i // 100, i % 100
        path = f"/music/artist{artist_no:03d}/album{album_no:03d}/track{track_no:03d}.flac"
        title = f"Track {track_no:02d} of Album {album_no:02d}"
        artist = f"Artist {artist_no:03d}"
        album = f"Album {album_no:02d}"
        genre = f"Genre {artist_no % 12:02d}"
        rows.append((i + 1, path, title, title, album, artist, genre, 180000 + (i % 60) * 1000,
                     track_no + 1, 1, 0, 0, "", i + 1, i + 1, artist_no + 1, album_no + 1,
                     (artist_no % 12) + 1, 0))
    cur.executemany("INSERT INTO SONG VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.commit()
    con.close()

    root = tmp / "db-bench"
    root.mkdir()
    source = root / "bench.c"
    source.write_text(r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "sqlite3.h"
#include "jsmn.h"
static int sd_io_begin(void){return 1;}
static void sd_io_end(void){}
static int sd_write_begin(void){return 1;}
static void sd_write_end(void){}
static long long us(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000000LL+t.tv_nsec/1000;}
#define DB_PATH "DBPATH_PLACEHOLDER"
#include "musicdb.h"
static int fw_custom_peq_curve_writecheck(const int *hz, int count){(void)hz;(void)count;return 1;}
static int fw_custom_peq_writable(void){return 1;}
#include "musicdb.c"
int main(void){
    long long t0 = us(); int n = mdb_load(); long long t1 = us();
    char (*names)[MDB_STR] = malloc(5000 * MDB_STR);
    char (*artists)[MDB_STR] = malloc(5000 * MDB_STR);
    int *counts = malloc(5000 * sizeof(int));
    if(!names || !artists || !counts) return 2;
    long long t2 = us(); int na = mdb_artists(names, 5000); long long t3 = us();
    volatile int sink = na;
    long long t4 = us(); for(int i = 0; i < 1000; i++) sink += mdb_artists(names, 5000); long long t5 = us();
    long long t6 = us(); int nal = mdb_albums(names, artists, counts, 5000); long long t7 = us();
    long long t8 = us(); for(int i = 0; i < 1000; i++) sink += mdb_albums(names, artists, counts, 5000); long long t9 = us();
    long long t10 = us(); int ng = mdb_genres(names, counts, 5000); long long t11 = us();
    long long t12 = us(); for(int i = 0; i < 1000; i++) sink += mdb_genres(names, counts, 5000); long long t13 = us();
    long long t14 = us(); int id = 0; for(int i = 0; i < 100; i++) id = mdb_song_id_by_path("/music/artist000/album000/track001.flac"); long long t15 = us();
    printf("songs=%d\n", n);
    printf("load_us=%lld\n", t1 - t0);
    printf("artists=%d\nartists_cold_us=%lld\nartists_warm_us=%lld\n", na, t3 - t2, (t5 - t4) / 1000);
    printf("albums=%d\nalbums_cold_us=%lld\nalbums_warm_us=%lld\n", nal, t7 - t6, (t9 - t8) / 1000);
    printf("genres=%d\ngenres_cold_us=%lld\ngenres_warm_us=%lld\n", ng, t11 - t10, (t13 - t12) / 1000);
    printf("path_id=%d\npath_lookup_us=%lld\n", id, (t15 - t14) / 100);
    (void)sink;
    return 0;
}
''')
    cc = os.environ.get("CC", "cc")
    source.write_text((root / "bench.c").read_text().replace("DBPATH_PLACEHOLDER", str(db_file)))
    exe = root / "bench"
    run([cc, "-O2", "-std=gnu11", "-D_GNU_SOURCE", "-DLV_CONF_INCLUDE_SIMPLE", "-I" + str(app),
         str(source), str(app / "sqlite3.c"), "-pthread", "-lm", "-ldl", "-o", str(exe)])

    def run_bench():
        values_list = []
        for _ in range(3):
            out = run([str(exe)], timeout=30).stdout
            values = {}
            for line in out.splitlines():
                key, _, value = line.partition("=")
                values[key] = int(value)
            if values.get("songs") != 3000 or values.get("path_id") == 0:
                raise RuntimeError(f"unexpected library DB bench output: {out}")
            values_list.append(values)
        return values_list

    plain = run_bench()
    con = sqlite3.connect(db_file)
    con.execute("CREATE INDEX diskos_song_path ON SONG(PATH);")
    con.commit()
    con.close()
    indexed = run_bench()
    result = {"songs": 3000}
    keys = ["load_us", "artists", "artists_cold_us", "artists_warm_us", "albums", "albums_cold_us",
            "albums_warm_us", "genres", "genres_cold_us", "genres_warm_us"]
    for key in keys:
        result[key] = median(r[key] for r in plain)
    result["path_lookup_scan_us"] = median(r["path_lookup_us"] for r in plain)
    result["path_lookup_indexed_us"] = median(r["path_lookup_us"] for r in indexed)
    return result


def environment_info():
    git_head, git_status = None, None
    try:
        git_head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=app.parent,
                                  capture_output=True, text=True).stdout.strip() or None
        git_status = subprocess.run(["git", "status", "--porcelain"], cwd=app.parent,
                                    capture_output=True, text=True).stdout
    except OSError:
        pass
    return {
        "host_only": True,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "compiler": subprocess.run(["cc", "--version"], capture_output=True, text=True).stdout.splitlines()[0],
        "python": platform.python_version(),
        "git_head": git_head,
        "git_dirty": bool(git_status.strip()) if git_status is not None else None,
        "host_render_sha256": sha256_file(renderer),
        "artdec_sha256": sha256_file(artdec),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json-out", type=Path, help="write the full measurement JSON here")
    parser.add_argument("--quick", action="store_true", help="skip the larger theme matrix")
    args = parser.parse_args()
    if not renderer.is_file():
        raise SystemExit(f"missing {renderer}; run: make -C ui CROSS= host-render")
    if not artdec.is_file():
        raise SystemExit(f"missing {artdec}; run: make -C ui CROSS= host-render")

    with tempfile.TemporaryDirectory(prefix="diskos-runtime-perf-") as tmpdir:
        tmp = Path(tmpdir)
        art = tmp / "art.png"
        art.write_bytes(png(64, 64, (209, 57, 12)))
        decode_png = tmp / "cover-1024.png"
        decode_png.write_bytes(gradient_png())
        metrics = {"environment": environment_info()}
        metrics["fixtures"] = {
            "art_png_sha256": sha256_file(art),
            "decode_png_sha256": sha256_file(decode_png),
            "decode_png_size": decode_png.stat().st_size,
        }
        print("startup...", flush=True)
        metrics["startup"] = measure_startup(tmp, art)
        print("screen_entry...", flush=True)
        metrics["screen_entry"] = measure_screen_entry(tmp, art)
        print("theme_rendering...", flush=True)
        if args.quick:
            metrics["theme_rendering"] = {
                "10/v0/preview-home": measure_theme_rendering_one(tmp, 10, 0, "preview-home", art),
            }
        else:
            metrics["theme_rendering"] = measure_theme_rendering(tmp, art)
        print("list_scroll...", flush=True)
        metrics["list_scroll"] = measure_scroll(tmp, art)
        print("artwork...", flush=True)
        metrics["artwork"] = {
            "decode": measure_artwork_decode(tmp, decode_png),
            "cache": measure_artwork_cache(tmp),
        }
        print("library_db...", flush=True)
        metrics["library_db"] = measure_library_db(tmp)
        metrics["device"] = {
            "status": "not-measured",
            "reason": "no physical Disc, MIPS toolchain or qemu in this host environment",
            "note": "device numbers must be recorded separately before declaring the change complete",
        }
        metrics["generated_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        text = json.dumps(metrics, indent=2) + "\n"
        if args.json_out:
            args.json_out.write_text(text)
        print(text)


if __name__ == "__main__":
    main()
