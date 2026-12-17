# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Owner update keys and signed SD updates for the GUI on Linux, macOS and Windows.

Install: make the keys or use an existing keys folder; the installer then flashes with
<keys>/diskos-root.pub.pem as the OTA root. Update: sign an mq_ui and replace the
diskos-update folder at the top of the Disc's SD card - found through USB storage mode, or any card the user picks.
On POSIX with openssl the reference shell scripts are used; native Windows (and hosts without sh)
use the bundled pycryptodome with the same P-256 file and signature formats. No Tk here, so it is
testable without a display."""
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

INSTALL_KEY = "diskos-root.pub.pem"
SIGN_FILES = ("leaf.key", "leafpub.pem", "keyauthz", "keyauthz.sig")
UPDATE_FILES = ("mq_ui", "update.manifest", "update.manifest.sig", "leafpub.pem", "keyauthz", "keyauthz.sig")

# The Disc's USB storage mode (stock /usr/project/storage_config.sh; Disco uses the same gadget).
DISC_USB_IDS = {("0525", "a4a5")}
DISC_USB_SERIAL = "ingenic-storage"

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_keys_dir():
    """Where new keys go: ~/Documents/diskOS Keys (as on Windows), or ~/diskOS Keys without a Documents folder."""
    home = os.path.expanduser("~")
    docs = os.path.join(home, "Documents")
    return os.path.join(docs if os.path.isdir(docs) else home, "diskOS Keys")


def keys_status(folder):
    """(can_install, can_sign, missing_for_sign) for a keys folder."""
    if not folder or not os.path.isdir(folder):
        return False, False, list(SIGN_FILES)
    missing = [f for f in SIGN_FILES if not os.path.isfile(os.path.join(folder, f))]
    return os.path.isfile(os.path.join(folder, INSTALL_KEY)), not missing, missing


def tool(name):
    """diskos-keys.sh / diskos-sign.sh: from a source checkout (ui/tools/owner-keys) or a release folder (tools/)."""
    for d in (os.path.join(_ROOT, "ui", "tools", "owner-keys"), os.path.join(_ROOT, "tools")):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            return p
    raise FileNotFoundError(f"{name} not found next to the installer")


def _run(cmd, log):
    """Run a command, streaming its output lines to log(line). Returns the exit code."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    for line in p.stdout:
        log(line.rstrip("\n"))
    return p.wait()


def _native_crypto():
    try:
        from Crypto.PublicKey import ECC
        from Crypto.Signature import DSS
        from Crypto.Hash import SHA256
    except ImportError:
        try:
            from Cryptodome.PublicKey import ECC
            from Cryptodome.Signature import DSS
            from Cryptodome.Hash import SHA256
        except ImportError as exc:
            raise RuntimeError(
                "Native key operations need pycryptodome; use the bundled installer build "
                "(or install pycryptodome)"
            ) from exc
    return ECC, DSS, SHA256


def _der_signature(key, data, DSS, SHA256):
    return DSS.new(key, "fips-186-3", encoding="der").sign(SHA256.new(data))


def _use_shell():
    return os.name != "nt" and shutil.which("sh") is not None


def _native_make_keys(folder, log):
    ECC, DSS, SHA256 = _native_crypto()
    root_key = ECC.generate(curve="P-256")
    leaf_key = ECC.generate(curve="P-256")
    root_pub = root_key.public_key().export_key(format="PEM")
    leaf_pub = leaf_key.public_key().export_key(format="PEM")
    if not isinstance(root_pub, str):
        root_pub = root_pub.decode("ascii")
    if not isinstance(leaf_pub, str):
        leaf_pub = leaf_pub.decode("ascii")
    authz = ("diskos-keyauthz-v1\nkeyid=owner-leaf-1\nkeyepoch=1\nrole=tier-a\n"
             "pubkey_sha256=" + hashlib.sha256(leaf_pub.encode("ascii")).hexdigest() + "\n").encode("ascii")
    authz_sig = _der_signature(root_key, authz, DSS, SHA256)
    DSS.new(root_key.public_key(), "fips-186-3", encoding="der").verify(SHA256.new(authz), authz_sig)
    os.makedirs(folder, exist_ok=True)
    try:
        os.chmod(folder, 0o700)
    except OSError:
        pass
    files = {
        "root.key": root_key.export_key(format="PEM", pkcs=8),
        "root.pub.pem": root_pub,
        "leaf.key": leaf_key.export_key(format="PEM", pkcs=8),
        "leafpub.pem": leaf_pub,
        "keyauthz": authz.decode("ascii"),
        "keyauthz.sig": authz_sig,
        "diskos-root.pub.pem": root_pub,
    }
    for name, value in files.items():
        path = os.path.join(folder, name)
        with open(path, "wb" if isinstance(value, bytes) else "w") as stream:
            stream.write(value)
        if name in ("root.key", "leaf.key"):
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
    log("Keys made in " + folder)
    log("1. Copy diskos-root.pub.pem into the installer's payload/ folder and flash once.")
    log("2. Back up root.key and leaf.key somewhere safe. Lose them = no more SD updates until you reflash new keys.")


def _native_sign_update(mq_ui, keys, out_dir, log):
    ECC, DSS, SHA256 = _native_crypto()
    for name in ("leaf.key", "leafpub.pem", "keyauthz", "keyauthz.sig"):
        if not os.path.isfile(os.path.join(keys, name)):
            raise RuntimeError(f"missing {os.path.join(keys, name)} - make update keys first")
    with open(mq_ui, "rb") as stream:
        ui_data = stream.read()
    if len(ui_data) < 20 or ui_data[:4] != b"\x7fELF" or ui_data[18:20] != b"\x08\x00":
        raise RuntimeError(f"{mq_ui} is not a MIPS mq_ui binary")
    epoch = max(0, int((time.time() - 1767225600) // 60))
    last_path = os.path.join(keys, "last-epoch")
    try:
        last = int(open(last_path).read().strip())
    except (OSError, ValueError):
        last = 0
    if epoch <= last:
        epoch = last + 1
    version = update_label(mq_ui)
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,32}", version):
        version = f"custom-{epoch}"
    manifest = (f"diskos-update-v1\ncomponent=mq_ui\nepoch={epoch}\nversion={version}\n"
                f"size={len(ui_data)}\nsha256={hashlib.sha256(ui_data).hexdigest()}\n"
                "channel=sd\n").encode("ascii")
    leaf_key = ECC.import_key(open(os.path.join(keys, "leaf.key"), "rb").read())
    leaf_pub = ECC.import_key(open(os.path.join(keys, "leafpub.pem"), "rb").read())
    signature = _der_signature(leaf_key, manifest, DSS, SHA256)
    DSS.new(leaf_pub, "fips-186-3", encoding="der").verify(SHA256.new(manifest), signature)
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "mq_ui"), "wb") as stream:
        stream.write(ui_data)
    for name in ("leafpub.pem", "keyauthz", "keyauthz.sig"):
        shutil.copy2(os.path.join(keys, name), os.path.join(out_dir, name))
    with open(os.path.join(out_dir, "update.manifest"), "wb") as stream:
        stream.write(manifest)
    with open(os.path.join(out_dir, "update.manifest.sig"), "wb") as stream:
        stream.write(signature)
    try:
        with open(last_path, "w") as stream:
            stream.write(str(epoch))
    except OSError:
        pass
    log(f"Signed {version} (epoch {epoch}, mq_ui md5 {hashlib.md5(ui_data).hexdigest()})")
    log(f"Copy the folder {out_dir} to the root of the SD card (it must be <SD>/diskos-update/).")
    return out_dir


def make_keys(folder, log):
    """Make new keys into `folder` (created). Refuses to touch a folder that already holds keys."""
    if os.path.exists(os.path.join(folder, "root.key")) or os.path.exists(os.path.join(folder, "leaf.key")):
        raise RuntimeError(f"There are already keys in {folder}. Choose \"Use my keys folder\" instead.")
    if not _use_shell():
        return _native_make_keys(folder, log)
    tmp = tempfile.mkdtemp(prefix="diskos-keys.")
    try:
        out = os.path.join(tmp, "keys")
        if _run(["sh", tool("diskos-keys.sh"), out], log) != 0:
            raise RuntimeError("Making the keys failed (see the log).")
        os.makedirs(folder, exist_ok=True)
        os.chmod(folder, 0o700)
        for f in os.listdir(out):
            shutil.copy2(os.path.join(out, f), os.path.join(folder, f))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def update_label(mq_ui):
    """The package label: the version in mq_ui.build.json next to the file when it matches, else 'custom'."""
    meta = os.path.join(os.path.dirname(os.path.abspath(mq_ui)), "mq_ui.build.json")
    try:
        with open(meta) as f:
            v = str(json.load(f).get("version", ""))
    except (OSError, ValueError):
        return "custom"
    ok = v and len(v) <= 32 and all(c.isalnum() or c in "._-" for c in v)
    return v if ok else "custom"


def sign_update(mq_ui, keys, out_dir, log):
    """Sign mq_ui with the keys into out_dir (emptied and recreated). Returns out_dir."""
    if not _use_shell():
        _native_sign_update(mq_ui, keys, out_dir, log)
    elif _run(["sh", tool("diskos-sign.sh"), mq_ui, update_label(mq_ui), keys, out_dir], log) != 0:
        raise RuntimeError("Signing didn't work (see the log).")
    missing = [f for f in UPDATE_FILES if not os.path.isfile(os.path.join(out_dir, f))]
    if missing:
        raise RuntimeError("The signed update is incomplete: missing " + ", ".join(missing))
    return out_dir


# ---- finding the Disc ------------------------------------------------------------------------------------------------
def _unescape(s):
    """/proc/mounts escapes space, tab, newline and backslash as octal."""
    return s.replace("\\040", " ").replace("\\011", "\t").replace("\\012", "\n").replace("\\134", "\\")


def _usb_identity(dev, sys_root="/sys"):
    """(vid, pid, serial) of the USB device behind /dev/<dev> (a partition or a disk), or None."""
    name = os.path.basename(dev)
    p = os.path.join(sys_root, "class", "block", name)
    if not os.path.exists(p):
        return None
    p = os.path.realpath(p)
    while p and p != os.path.dirname(p):
        v = os.path.join(p, "idVendor")
        if os.path.isfile(v):
            def rd(f):
                try:
                    with open(os.path.join(p, f)) as fh:
                        return fh.read().strip().lower()
                except OSError:
                    return ""
            return rd("idVendor"), rd("idProduct"), rd("serial")
        p = os.path.dirname(p)
    return None


def _windows_cards():
    """Removable drives on Windows, found through the Win32 kernel32 APIs (no external tools)."""
    if os.name != "nt":
        return []
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetLogicalDriveStringsW.argtypes = [ctypes.c_uint32, ctypes.c_wchar_p]
        kernel32.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
        kernel32.GetDriveTypeW.restype = ctypes.c_uint32
        kernel32.GetVolumeInformationW.argtypes = [
            ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32,
            ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32),
            ctypes.POINTER(ctypes.c_uint32), ctypes.c_wchar_p, ctypes.c_uint32]
    except (AttributeError, OSError):
        return []
    buf = ctypes.create_unicode_buffer(1024)
    length = kernel32.GetLogicalDriveStringsW(len(buf), buf)
    if not length or length >= len(buf):
        return []
    cards = []
    for root in [part for part in buf[:length].split("\0") if part]:
        if kernel32.GetDriveTypeW(root) != 2:      # DRIVE_REMOVABLE
            continue
        if not os.path.isdir(root):
            continue
        label = ctypes.create_unicode_buffer(261)
        try:
            ok = kernel32.GetVolumeInformationW(root, label, len(label), None, None, None, None, 0)
        except OSError:
            ok = 0
        name = root.rstrip("\\") or root
        volume = label.value.strip() if ok else ""
        if volume:
            name += "  " + volume
        cards.append({"path": root, "name": name, "disc": False})
    return cards


def find_cards(mounts="/proc/self/mounts", sys_root="/sys"):
    """Mounted USB volumes the user can write to: [{"path", "name", "disc"}], the Disc first.
    disc = the Disc in USB storage mode (its gadget's USB id/serial); other USB volumes (a card reader) are listed
    too, as the user's choice."""
    if os.name == "nt":
        return _windows_cards()
    seen, cards = set(), []
    try:
        with open(mounts) as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    for line in lines:
        parts = line.split()
        if len(parts) < 3 or not parts[0].startswith("/dev/"):
            continue
        dev, mnt = parts[0], _unescape(parts[1])
        if mnt in seen or mnt in ("/", "/boot", "/home") or mnt.startswith(("/boot/", "/sys", "/proc")):
            continue
        ident = _usb_identity(dev, sys_root)
        if ident is None or not os.access(mnt, os.W_OK):
            continue
        vid, pid, serial = ident
        disc = (vid, pid) in DISC_USB_IDS or serial == DISC_USB_SERIAL
        seen.add(mnt)
        cards.append({"path": mnt, "name": ("Disc (USB storage) - " if disc else "") + os.path.basename(mnt.rstrip("/")),
                      "disc": disc})
    cards.sort(key=lambda c: not c["disc"])
    return cards


def place_update(update_dir, card_root, log):
    """Copy the six files one by one into <card>/diskos-update (created if missing), overwriting the previous run's,
    then flush and read each back. Never copy/move the folder as a whole: on some cards deleting the old folder
    silently fails and the new one ends up nested inside it (docs/UPDATING.md, step 4). Overwriting all six by name
    replaces every file of the previous run, so two runs are never mixed."""
    dest = os.path.join(card_root, "diskos-update")
    os.makedirs(dest, exist_ok=True)
    for f in UPDATE_FILES:
        src, dst = os.path.join(update_dir, f), os.path.join(dest, f)
        with open(src, "rb") as a, open(dst, "wb") as b:
            shutil.copyfileobj(a, b)
            b.flush()
            os.fsync(b.fileno())
        log("Copied " + f)
    if hasattr(os, "sync"):
        os.sync()
    for f in UPDATE_FILES:                                      # what is on the card now must be what was signed
        with open(os.path.join(update_dir, f), "rb") as a, open(os.path.join(dest, f), "rb") as b:
            if a.read() != b.read():
                raise RuntimeError(f"{f} on the card doesn't match the signed file. Copy it again.")
    log("Wrote " + dest)
    return dest


def keep_update(update_dir):
    """No card: keep the signed folder under ~/diskOS Updates/<time>/diskos-update for copying by hand."""
    base = os.path.join(os.path.dirname(default_keys_dir()), "diskOS Updates", time.strftime("%Y-%m-%d_%H%M%S"))
    dest = os.path.join(base, "diskos-update")
    shutil.copytree(update_dir, dest)
    return dest
