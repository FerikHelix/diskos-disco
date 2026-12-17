# PyInstaller spec - Linux onefile, macOS app bundle, Windows x64 onedir.
# Bundles the native flashing tools (vendor/<os>-<arch>/) and the payload
# (mq_ui + on-device init scripts) as data, plus pyusb. The result needs no
# system Python and no system packages: "remove the tool" = delete this file.
import os

ROOT = os.path.abspath(os.path.join(os.getcwd()))   # run from installer/
# host tag for the vendor dir to bundle (build on each target OS)
import platform
_sys = platform.system().lower()
_os = {"darwin": "macos", "linux": "linux"}.get(_sys, _sys)
_arch = {"x86_64": "x86_64", "amd64": "x86_64", "arm64": "arm64",
         "aarch64": "arm64"}.get(platform.machine().lower(), platform.machine().lower())
TAG = f"{_os}-{_arch}"

# EXPLICIT allowlists: only these files are bundled. Anything else lying in vendor/<tag>/ or payload/
# (backups, scratch tools such as diskos-prefstat, keys) can never be picked up by a directory listing.
_required_native = ["usbboot", "mksquashfs", "unsquashfs",
                    "my_write6_dram.bin", "disc_spl_lpddr3.bin"]
if _os == "windows":
    _required_native = [n + ".exe" if not n.endswith(".bin") else n for n in _required_native]
    _required_native += ["bind_winusb.exe", "msys-2.0.dll", "MANIFEST.txt"]
_required_payload = ["mq_ui", "S96diskos_select", "S97diskos_install", "S99usbserial", "diskos-debug.sh",
                     "dropbearmulti", "diskos-rmguard", "diskos-selected", "diskos-bootprobe", "diskos-artdec",
                     "diskos-launch", "diskos-verify.sh"]
vend = os.path.join(ROOT, "vendor", TAG)
payload = os.path.join(ROOT, "payload")

# FAIL the build (don't ship an unusable artifact) if any required native tool or
# payload for this host is missing.
_missing = [n for n in _required_native if not os.path.exists(os.path.join(vend, n))]
_missing += [f"payload/{n}" for n in _required_payload if not os.path.exists(os.path.join(payload, n))]
if _missing:
    raise SystemExit(f"REFUSING to build: missing bundled files for {TAG}: {_missing}. "
                     f"Populate vendor/{TAG}/ and payload/ first.")

datas = [(os.path.join(vend, n), f"vendor/{TAG}") for n in _required_native]
datas += [(os.path.join(payload, n), "payload") for n in _required_payload]
if _os == "windows":
    # Runtime verify_windows_*_bundle() re-hashes these manifest inputs from
    # resource_root() (_internal in a PyInstaller onedir build).
    _windows_sources = [
        "src/usbboot/usbboot.c", "build/build-windows-tools.sh", "build/windows-build.lock",
        "src/windows-driver/bind_winusb.c", "src/windows-driver/bind_winusb.rc",
        "src/windows-driver/bind_winusb.manifest", "build/build-windows-driver.sh",
    ]
    _missing = [n for n in _windows_sources if not os.path.isfile(os.path.join(ROOT, n))]
    if _missing:
        raise SystemExit(f"REFUSING to build: missing Windows manifest inputs: {_missing}")
    datas += [(os.path.join(ROOT, n), os.path.dirname(n)) for n in _windows_sources]
libdir = os.path.join(vend, "lib")           # bundled dylibs (macOS), built by vendor/setup-macos.sh
if _os != "windows" and os.path.isdir(libdir):
    for fn in sorted(os.listdir(libdir)):
        if os.path.isfile(os.path.join(libdir, fn)):
            datas.append((os.path.join(libdir, fn), f"vendor/{TAG}/lib"))

# pycryptodome loads C submodules dynamically; collect them all so the frozen
# app can AES-decrypt the FiiO OTA chunks.
from PyInstaller.utils.hooks import collect_submodules
hidden = ["usb", "usb.core", "usb.backend.libusb1"] + collect_submodules("Crypto")

entries = [os.path.join(ROOT, "diskos_installer", "__main__.py")]
if _os == "windows":
    entries.append(os.path.join(ROOT, "diskos_installer", "gui_entry.py"))

a = Analysis(
    entries,
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
if _os == "windows":
    entry_paths = {os.path.normcase(os.path.abspath(path)) for path in entries}
    shared_scripts = [script for script in a.scripts
                      if os.path.normcase(os.path.abspath(script[1])) not in entry_paths]

    def scripts_for(entry):
        selected = [script for script in a.scripts
                    if os.path.normcase(os.path.abspath(script[1])) == os.path.normcase(entry)]
        if len(selected) != 1:
            raise SystemExit(f"Expected exactly one frozen entry script: {entry}")
        return shared_scripts + selected

    gui_exe = EXE(
        pyz, scripts_for(os.path.join(ROOT, "diskos_installer", "gui_entry.py")), [],
        exclude_binaries=True, contents_directory="_internal",
        name="diskos-installer", debug=False, bootloader_ignore_signals=False,
        strip=False, upx=False, console=False,
    )
    cli_exe = EXE(
        pyz, scripts_for(os.path.join(ROOT, "diskos_installer", "__main__.py")), [],
        exclude_binaries=True, contents_directory="_internal",
        name="diskos-installer-cli", debug=False, bootloader_ignore_signals=False,
        strip=False, upx=False, console=True,
    )
    coll = COLLECT(gui_exe, cli_exe, a.binaries, a.datas,
                   strip=False, upx=False, name="diskos-installer")
else:
    # onefile: pass binaries + datas straight into EXE with no COLLECT step.
    exe = EXE(
        pyz, a.scripts, a.binaries, a.datas, [],
        name="diskos-installer",
        debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
        console=True,
    )
