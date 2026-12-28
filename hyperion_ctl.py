#!/usr/bin/env python3
"""
hyperion_ctl.py — Lightweight root-only Termux TUI for Hyperion Kernel
Target: Xiaomi Redmi 7 / Y3 (onclite / onc, SDM632, Linux 4.9.337 waffle-bakasu)

Strictly focused on features NOT covered by Android Settings or typical
kernel managers (SmartPack / FKM / EXKM):
  1. Drives & Filesystems (bypass Android vold): SD/OTG auto-detect,
     mount / unmount / format / fsck / fstrim (exFAT, NTFS, BTRFS,
     HFS/HFS+, ISO9660, UDF, ext4, F2FS, vfat), LUKS2 unlock/mount/lock,
     CIFS/SMB & NFS shares, SAF Directories manager, Auto-Mount log viewer,
     helper checker.
  2. USB HID Gadget (configfs): virtual keyboard & mouse enable/disable.
  3. Kernel Feature & Hardware Diagnostics (/proc/config.gz view + search,
     live USB/net/tty/js, export report to /sdcard/Download/).
  4. Quick sysctl view & presets (swappiness, vfs_cache_pressure,
     extra_free_kbytes, TCP congestion control).

Touch & keyboard controls supported in Termux.
Does NOT touch CPU/GPU clocks, governors, I/O schedulers, WireGuard tunnels,
KCAL, or Sound Control.
"""

from __future__ import annotations

import curses
import datetime
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Callable, Optional

VERSION = "1.2.0"
TERMUX_BIN = "/data/data/com.termux/files/usr/bin"
TERMUX_LIB = "/data/data/com.termux/files/usr/lib"
MODULE_CRYPTSETUP = Path("/data/adb/modules/hyperion-automount/bin/cryptsetup")
TERMUX_CRYPTSETUP = Path("/data/data/com.termux/files/usr/bin/cryptsetup")
DEFAULT_MNT_ROOT = Path("/mnt/media_rw")
LINK_BASE = Path("/sdcard/External")
DOWNLOAD_DIR = Path("/sdcard/Download")
STATE_JSON = Path("/data/adb/hyperion-ctl/state.json")
AUTOMOUNT_STATE_DIR = Path("/data/local/tmp/hyperion-automount-state")
AUTOMOUNT_LOG = Path("/data/local/tmp/hyperion-automount.log")
LUKS_STATE_DIR = Path("/data/local/tmp/hyperion-luks-state")
LUKS_PROMPTED_DIR = Path("/data/local/tmp/hyperion-luks-prompted")
APP_PKG = "io.github.ayankarmakar913.hyperion"
ACTION_RCV = f"{APP_PKG}/.luks.LuksActionReceiver"
LUKS_FS_TYPES = frozenset({"crypto_luks", "crypt_luks"})
CONFIGFS_ROOT = Path("/config")
GADGET_ROOT = CONFIGFS_ROOT / "usb_gadget"
HYPERION_GADGET_NAME = "hyperion_hid"
READ_ONLY_FS = frozenset({"iso9660", "udf", "hfs", "squashfs"})
NETWORK_FS = frozenset({"cifs", "smbfs", "nfs", "nfs4"})

# Ensure Termux binaries are reachable even under `su`.
_PATH_PARTS = [p for p in os.environ.get("PATH", "").split(":") if p]
for _extra in (TERMUX_BIN, "/system/xbin", "/system/bin", "/sbin", "/vendor/bin"):
    if _extra not in _PATH_PARTS and os.path.isdir(_extra):
        _PATH_PARTS.append(_extra)
os.environ["PATH"] = ":".join(_PATH_PARTS)

# Standard USB HID Boot Keyboard (63 bytes) & Boot Mouse (52 bytes) descriptors.
HID_KBD_DESC = bytes([
    0x05, 0x01, 0x09, 0x06, 0xA1, 0x01, 0x05, 0x07,
    0x19, 0xE0, 0x29, 0xE7, 0x15, 0x00, 0x25, 0x01,
    0x75, 0x01, 0x95, 0x08, 0x81, 0x02, 0x95, 0x01,
    0x75, 0x08, 0x81, 0x03, 0x95, 0x05, 0x75, 0x01,
    0x05, 0x08, 0x19, 0x01, 0x29, 0x05, 0x91, 0x02,
    0x95, 0x01, 0x75, 0x03, 0x91, 0x03, 0x95, 0x06,
    0x75, 0x08, 0x15, 0x00, 0x25, 0x65, 0x05, 0x07,
    0x19, 0x00, 0x29, 0x65, 0x81, 0x00, 0xC0,
])

HID_MOUSE_DESC = bytes([
    0x05, 0x01, 0x09, 0x02, 0xA1, 0x01, 0x09, 0x01,
    0xA1, 0x00, 0x05, 0x09, 0x19, 0x01, 0x29, 0x03,
    0x15, 0x00, 0x25, 0x01, 0x95, 0x03, 0x75, 0x01,
    0x81, 0x02, 0x95, 0x01, 0x75, 0x05, 0x81, 0x03,
    0x05, 0x01, 0x09, 0x30, 0x09, 0x31, 0x09, 0x38,
    0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x95, 0x03,
    0x81, 0x06, 0xC0, 0xC0,
])

# Helper binary -> Termux package mapping.
FS_HELPERS: list[tuple[str, str, str]] = [
    ("ntfs-3g", "ntfs-3g", "NTFS read/write mount"),
    ("ntfsfix", "ntfs-3g", "NTFS check (read-only -n)"),
    ("mkfs.ntfs", "ntfs-3g", "NTFS format (root-repo / ntfs-3g)"),
    ("mkfs.exfat", "exfatprogs", "exFAT format"),
    ("fsck.exfat", "exfatprogs", "exFAT check"),
    ("mkfs.ext4", "e2fsprogs", "ext4 format"),
    ("fsck.ext4", "e2fsprogs", "ext4 check"),
    ("mkfs.f2fs", "f2fs-tools", "F2FS format"),
    ("fsck.f2fs", "f2fs-tools", "F2FS check"),
    ("mkfs.vfat", "dosfstools", "FAT32 format"),
    ("fsck.vfat", "dosfstools", "FAT32 check"),
    ("mkfs.btrfs", "btrfs-progs", "BTRFS format (optional)"),
    ("mkfs.hfsplus", "hfsprogs", "HFS+ format (optional)"),
    ("mount.cifs", "cifs-utils", "CIFS/SMB mount helper"),
    ("mount.nfs", "nfs-utils", "NFS mount helper (optional)"),
    ("cryptsetup", "cryptsetup", "LUKS2 encrypted drive unlock"),
    ("blkid", "util-linux", "Filesystem UUID/label detection"),
    ("fstrim", "util-linux", "TRIM mounted drives"),
]

HYPERION_CONFIG_GROUPS: list[tuple[str, list[str]]] = [
    ("Core & Root", [
        "CONFIG_KSU",
        "CONFIG_KSU_SUSFS",
        "CONFIG_NOMOUNT",
        "CONFIG_WIREGUARD",
        "CONFIG_ADRENO_IDLER",
        "CONFIG_IKCONFIG_PROC",
    ]),
    ("DroidSpaces / Containers", [
        "CONFIG_NAMESPACES",
        "CONFIG_PID_NS",
        "CONFIG_NET_NS",
        "CONFIG_USER_NS",
        "CONFIG_UTS_NS",
        "CONFIG_IPC_NS",
        "CONFIG_SYSVIPC",
        "CONFIG_OVERLAY_FS",
        "CONFIG_CGROUP_DEVICE",
        "CONFIG_MEMCG",
        "CONFIG_SECCOMP_FILTER",
    ]),
    ("Filesystems", [
        "CONFIG_EXFAT_FS",
        "CONFIG_NTFS_FS",
        "CONFIG_NTFS_RW",
        "CONFIG_F2FS_FS",
        "CONFIG_BTRFS_FS",
        "CONFIG_HFS_FS",
        "CONFIG_HFSPLUS_FS",
        "CONFIG_SQUASHFS",
        "CONFIG_ISO9660_FS",
        "CONFIG_UDF_FS",
        "CONFIG_CIFS",
        "CONFIG_NFS_FS",
    ]),
    ("USB, Wi-Fi & Input", [
        "CONFIG_USB_CONFIGFS_F_HID",
        "CONFIG_MAC80211",
        "CONFIG_CFG80211",
        "CONFIG_USB_ACM",
        "CONFIG_USB_NET_AX88179_178A",
        "CONFIG_USB_NET_CDC_MBIM",
        "CONFIG_USB_NET_QMI_WWAN",
        "CONFIG_USB_NET_RNDIS_HOST",
        "CONFIG_USB_NET_DM9601",
        "CONFIG_USB_NET_SR9700",
        "CONFIG_USB_NET_SMSC95XX",
        "CONFIG_JOYSTICK_XPAD",
        "CONFIG_INPUT_JOYDEV",
        "CONFIG_SND_USB_AUDIO",
    ]),
    ("TCP / Netfilter", [
        "CONFIG_TCP_CONG_BBR",
        "CONFIG_TCP_CONG_HTCP",
        "CONFIG_TCP_CONG_WESTWOOD",
        "CONFIG_TCP_CONG_CUBIC",
        "CONFIG_NETFILTER_XT_TARGET_HL",
    ]),
]

SYSCTL_KEYS: list[tuple[str, str, str]] = [
    ("vm.swappiness", "/proc/sys/vm/swappiness", "Swap/zRAM aggressiveness (0–200)"),
    ("vm.vfs_cache_pressure", "/proc/sys/vm/vfs_cache_pressure", "Dentry/inode reclaim pressure"),
    ("vm.extra_free_kbytes", "/proc/sys/vm/extra_free_kbytes", "Extra free RAM reserve (kB)"),
    ("net.ipv4.tcp_congestion_control", "/proc/sys/net/ipv4/tcp_congestion_control", "Active TCP congestion algo"),
]

SYSCTL_PRESETS: list[tuple[str, str, dict[str, str]]] = [
    (
        "Hyperion Default",
        "swappiness=100, vfs_cache_pressure=80, tcp=bbr (keeps current extra_free_kbytes)",
        {
            "/proc/sys/vm/swappiness": "100",
            "/proc/sys/vm/vfs_cache_pressure": "80",
            "/proc/sys/net/ipv4/tcp_congestion_control": "bbr",
        },
    ),
    (
        "Multitasking / zRAM Heavy",
        "swappiness=120, vfs_cache_pressure=60, extra_free_kbytes=16384, tcp=bbr",
        {
            "/proc/sys/vm/swappiness": "120",
            "/proc/sys/vm/vfs_cache_pressure": "60",
            "/proc/sys/vm/extra_free_kbytes": "16384",
            "/proc/sys/net/ipv4/tcp_congestion_control": "bbr",
        },
    ),
    (
        "Low-Memory Headroom",
        "swappiness=100, vfs_cache_pressure=100, extra_free_kbytes=24576, tcp=bbr",
        {
            "/proc/sys/vm/swappiness": "100",
            "/proc/sys/vm/vfs_cache_pressure": "100",
            "/proc/sys/vm/extra_free_kbytes": "24576",
            "/proc/sys/net/ipv4/tcp_congestion_control": "bbr",
        },
    ),
]


# --------------------------------------------------------------------------
# System helpers
# --------------------------------------------------------------------------

def run_cmd(cmd: list[str], timeout: int = 30) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"Command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", f"Command timed out after {timeout}s: {' '.join(cmd)}"
    except Exception as exc:
        return 1, "", str(exc)


def read_text(path: Path, default: str = "") -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except Exception:
        return default


def write_text(path: Path, value: str) -> tuple[bool, str]:
    try:
        path.write_text(value, encoding="utf-8")
        return True, ""
    except Exception as exc:
        return False, str(exc)


def safe_iterdir(path: Path) -> list[Path]:
    try:
        return sorted(path.iterdir(), key=lambda p: p.name)
    except OSError:
        return []


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.1f} TiB"


def get_mounts() -> list[tuple[str, str, str, str]]:
    """Return list of (source, target, fstype, options) from /proc/mounts."""
    out: list[tuple[str, str, str, str]] = []
    try:
        for line in Path("/proc/mounts").read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split()
            if len(parts) >= 4:
                out.append((parts[0], parts[1], parts[2], parts[3]))
    except Exception:
        pass
    return out


def sanitize_name(raw: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", raw).strip("_")


def read_state_json() -> dict:
    """Read shared /data/adb/hyperion-ctl/state.json safely."""
    if not STATE_JSON.is_file():
        return {}
    try:
        loaded = json.loads(STATE_JSON.read_text(encoding="utf-8", errors="replace"))
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        return {}


def write_state_json(data: dict) -> tuple[bool, str]:
    """Atomically write shared /data/adb/hyperion-ctl/state.json."""
    try:
        STATE_JSON.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_JSON.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(STATE_JSON)
        return True, ""
    except Exception as exc:
        return False, str(exc)


def read_automount_enabled() -> bool:
    """Shared toggle with hyperion-automount & Hyperion Manager (defaults True)."""
    data = read_state_json()
    return bool(data.get("automount", True))


def write_automount_enabled(enabled: bool) -> tuple[bool, str]:
    data = read_state_json()
    data["automount"] = bool(enabled)
    return write_state_json(data)


def read_saf_roots() -> list[str]:
    """Read shared SAF directory roots from state.json."""
    data = read_state_json()
    raw = data.get("saf_roots", [])
    if not isinstance(raw, list):
        return []
    seen: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            continue
        clean = item.strip().rstrip("/")
        if clean.startswith("/") and clean not in seen:
            seen.append(clean)
    return seen


def add_saf_root(path: str) -> tuple[bool, str]:
    clean = path.strip().rstrip("/")
    if not clean or not clean.startswith("/"):
        return False, "SAF directory must be an absolute path starting with /."
    data = read_state_json()
    roots = read_saf_roots()
    if clean not in roots:
        roots.append(clean)
    data["saf_roots"] = roots
    return write_state_json(data)


def remove_saf_root(path: str) -> tuple[bool, str]:
    clean = path.strip().rstrip("/")
    data = read_state_json()
    roots = [r for r in read_saf_roots() if r != clean]
    data["saf_roots"] = roots
    return write_state_json(data)


def is_path_readonly(path: str, mounts: Optional[list[tuple[str, str, str, str]]] = None) -> tuple[bool, bool]:
    """Return (is_mounted, is_readonly) matching HyperionDocumentsProvider logic."""
    if mounts is None:
        mounts = get_mounts()
    clean = path.rstrip("/")
    best = None
    best_len = -1
    for _src, tgt, fstype, opts in mounts:
        tc = tgt.rstrip("/") or "/"
        if clean == tc or clean.startswith(tc + "/"):
            if len(tc) > best_len:
                best = (tc, fstype, opts)
                best_len = len(tc)
    if best is None:
        return False, False
    _tc, fstype, opts = best
    if fstype in READ_ONLY_FS or "ro" in opts.split(","):
        return True, True
    return True, False


def ensure_external_symlink(mnt_path: str) -> None:
    p = Path(mnt_path)
    if str(p).startswith(str(DEFAULT_MNT_ROOT) + "/"):
        try:
            LINK_BASE.mkdir(parents=True, exist_ok=True)
            link = LINK_BASE / p.name
            if link.is_symlink() or link.exists():
                link.unlink()
            os.symlink(mnt_path, link)
        except OSError:
            pass


def cleanup_mount_artifacts(target: str) -> None:
    """Remove matching /sdcard/External symlink, empty /mnt/media_rw dir, and automount state."""
    p = Path(target)
    try:
        if LINK_BASE.is_dir():
            for entry in safe_iterdir(LINK_BASE):
                if entry.is_symlink():
                    try:
                        if os.readlink(entry) == target:
                            entry.unlink()
                    except OSError:
                        pass
    except OSError:
        pass
    if str(p).startswith(str(DEFAULT_MNT_ROOT) + "/"):
        try:
            p.rmdir()
        except OSError:
            pass
    if AUTOMOUNT_STATE_DIR.is_dir():
        for sf in safe_iterdir(AUTOMOUNT_STATE_DIR):
            if not sf.is_file():
                continue
            parts = read_text(sf).split("|")
            if len(parts) >= 2 and parts[1] == target:
                try:
                    sf.unlink()
                except OSError:
                    pass


def is_internal_block(name: str) -> bool:
    """Reject internal eMMC (incl. boot0/boot1/rpmb) / dm / zram / ram / loop devices for safety."""
    return bool(re.match(r"^(mmcblk0|dm-|zram|ram|loop|nbd|mtd)", name))


def detect_removable_blocks() -> list[dict]:
    """Detect external SD cards (mmcblk1*) and USB OTG disks (sd*)."""
    mounts = get_mounts()
    mnt_by_dev: dict[str, list[str]] = {}
    for src, tgt, fstype, _opts in mounts:
        base = os.path.basename(src)
        mnt_by_dev.setdefault(base, []).append(f"{tgt} ({fstype})")
        mnt_by_dev.setdefault(src, []).append(f"{tgt} ({fstype})")

    blkid_info: dict[str, str] = {}
    if shutil.which("blkid"):
        rc, out, _ = run_cmd(["blkid"], timeout=10)
        if rc == 0:
            for line in out.splitlines():
                if ":" in line:
                    dev, rest = line.split(":", 1)
                    blkid_info[os.path.basename(dev.strip())] = rest.strip()

    results: list[dict] = []
    sys_block = Path("/sys/class/block")
    if not sys_block.is_dir():
        return results

    for entry in safe_iterdir(sys_block):
        name = entry.name
        if is_internal_block(name):
            continue
        if not (re.match(r"^mmcblk[1-9]\d*(p\d+)?$", name) or re.match(r"^sd[a-z]+\d*$", name)):
            continue

        dev_path = Path("/dev/block") / name
        if not dev_path.exists():
            dev_path = Path("/dev") / name

        sectors_str = read_text(entry / "size", "0")
        size_bytes = int(sectors_str) * 512 if sectors_str.isdigit() else 0
        is_part = (entry / "partition").exists()
        ro = read_text(entry / "ro", "0") == "1"

        fstype = ""
        label = ""
        uuid = ""
        info = blkid_info.get(name, "")
        m_type = re.search(r'TYPE="([^"]+)"', info)
        m_label = re.search(r'LABEL="([^"]+)"', info)
        m_uuid = re.search(r'(?<![A-Z])UUID="([^"]+)"', info)
        if m_type:
            fstype = m_type.group(1)
        if m_label:
            label = m_label.group(1)
        if m_uuid:
            uuid = m_uuid.group(1)

        mnts = mnt_by_dev.get(str(dev_path), []) or mnt_by_dev.get(name, [])
        results.append({
            "name": name,
            "path": str(dev_path),
            "size": human_size(size_bytes),
            "size_bytes": size_bytes,
            "is_part": is_part,
            "ro": ro,
            "fstype": fstype or "unknown",
            "label": label,
            "uuid": uuid,
            "mounts": mnts,
        })
    return results


def parse_kernel_config() -> tuple[dict[str, str], str]:
    """Read /proc/config.gz into {CONFIG_FOO: 'y'|'m'|'n'|value}."""
    cfg_path = Path("/proc/config.gz")
    if not cfg_path.exists():
        return {}, "/proc/config.gz not found (CONFIG_IKCONFIG_PROC disabled?)"
    try:
        data: dict[str, str] = {}
        with gzip.open(cfg_path, "rt", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line.startswith("# CONFIG_") and line.endswith(" is not set"):
                    key = line[2:].split(" ", 1)[0]
                    data[key] = "n"
                elif line.startswith("CONFIG_") and "=" in line:
                    key, val = line.split("=", 1)
                    data[key] = val
        return data, ""
    except Exception as exc:
        return {}, f"Failed to read /proc/config.gz: {exc}"


# --------------------------------------------------------------------------
# Curses TUI primitives
# --------------------------------------------------------------------------

class TUI:
    def __init__(self, stdscr: curses.window) -> None:
        self.scr = stdscr
        self.has_colors = False
        self.mouse_enabled = False
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        if curses.has_colors():
            curses.start_color()
            try:
                curses.use_default_colors()
            except curses.error:
                pass
            curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_CYAN)    # selected row
            curses.init_pair(2, curses.COLOR_CYAN, -1)                     # accent/header
            curses.init_pair(3, curses.COLOR_GREEN, -1)                    # ok / [ON] / [RW]
            curses.init_pair(4, curses.COLOR_YELLOW, -1)                   # warn / [MOD] / [RO]
            curses.init_pair(5, curses.COLOR_RED, -1)                      # err / [OFF] / [FAIL]
            curses.init_pair(6, curses.COLOR_WHITE, curses.COLOR_BLUE)     # footer bar
            curses.init_pair(7, curses.COLOR_BLACK, curses.COLOR_WHITE)    # footer touch button
            self.has_colors = True
        self.scr.keypad(True)
        try:
            mask = (
                curses.BUTTON1_CLICKED
                | curses.BUTTON1_PRESSED
                | curses.BUTTON1_RELEASED
                | curses.BUTTON4_PRESSED
            )
            if hasattr(curses, "BUTTON5_PRESSED"):
                mask |= curses.BUTTON5_PRESSED
            if hasattr(curses, "REPORT_MOUSE_POSITION"):
                mask |= curses.REPORT_MOUSE_POSITION
            curses.mousemask(mask)
            curses.mouseinterval(0)
            self.mouse_enabled = True
        except curses.error:
            pass

    def cp(self, pair: int) -> int:
        return curses.color_pair(pair) if self.has_colors else 0

    def dims(self) -> tuple[int, int]:
        return self.scr.getmaxyx()

    def safe_addnstr(self, y: int, x: int, text: str, max_len: int, attr: int = 0) -> None:
        h, w = self.dims()
        if y < 0 or y >= h or x < 0 or x >= w or max_len <= 0:
            return
        limit = min(max_len, max(0, w - x - (1 if y == h - 1 else 0)))
        if limit <= 0:
            return
        try:
            if attr:
                self.scr.attron(attr)
            self.scr.addnstr(y, x, text, limit)
            if attr:
                self.scr.attroff(attr)
        except curses.error:
            pass

    @staticmethod
    def _is_scroll_up(bstate: int) -> bool:
        return bool(bstate & curses.BUTTON4_PRESSED)

    @staticmethod
    def _is_scroll_down(bstate: int) -> bool:
        b5 = getattr(curses, "BUTTON5_PRESSED", 0)
        return bool(b5 and (bstate & b5))

    @staticmethod
    def _is_tap(bstate: int) -> bool:
        return bool(bstate & (curses.BUTTON1_CLICKED | curses.BUTTON1_RELEASED))

    def _badge_attr(self, text: str) -> int:
        if any(t in text for t in ("[ERR]", "[FAIL]", "[OFF]", "[NO]", "DESTRUCTIVE")):
            return self.cp(5)
        if any(t in text for t in ("[WARN]", "[MISS]", "[RO]", "[MOD]", "[MNT]", "[LUKS]")):
            return self.cp(4)
        if any(t in text for t in ("[ON]", "[ON ", "[OK]", "[RW]", "[WIFI]")):
            return self.cp(3)
        return 0

    def draw_footer(
        self,
        buttons: list[tuple[str, str]],
        hint: str = "",
    ) -> list[tuple[int, int, str]]:
        """Render bottom bar with tappable buttons; returns [(x0, x1, action_id)]."""
        h, w = self.dims()
        y = h - 1
        self.safe_addnstr(y, 0, " " * max(1, w - 1), max(1, w - 1), self.cp(6))
        hitboxes: list[tuple[int, int, str]] = []
        x = 1
        for action_id, label in buttons:
            btn = f" {label} "
            if x + len(btn) >= w - 1:
                break
            self.safe_addnstr(y, x, btn, len(btn), self.cp(7) | curses.A_BOLD)
            hitboxes.append((x, x + len(btn) - 1, action_id))
            x += len(btn) + 1
        if hint and x + 2 < w - 1:
            self.safe_addnstr(y, x + 1, hint, w - x - 2, self.cp(6))
        return hitboxes

    def _hit_button(self, mx: int, hitboxes: list[tuple[int, int, str]]) -> Optional[str]:
        for x0, x1, action_id in hitboxes:
            if x0 <= mx <= x1:
                return action_id
        return None

    def draw_chrome(self, title: str, footer_buttons: Optional[list[tuple[str, str]]] = None, hint: str = "") -> list[tuple[int, int, str]]:
        h, w = self.dims()
        self.scr.erase()
        hdr = f" Hyperion v{VERSION} │ {title} "
        self.safe_addnstr(0, 0, hdr.ljust(max(1, w - 1)), max(1, w - 1), self.cp(2) | curses.A_BOLD)
        if h > 1 and w > 1:
            try:
                self.scr.hline(1, 0, curses.ACS_HLINE, w - 1)
            except curses.error:
                pass
        if footer_buttons is None:
            footer_buttons = [("back", "Back")]
        return self.draw_footer(footer_buttons, hint)

    def _render_menu_row(self, y: int, label: str, w: int, is_sel: bool, is_sep: bool) -> None:
        max_w = max(1, w - 2)
        if is_sep:
            clean = label.strip("─ ")
            line = f"── {clean} "
            if len(line) < max_w:
                line += "─" * (max_w - len(line))
            self.safe_addnstr(y, 1, line, max_w, self.cp(2) | curses.A_BOLD)
            return
        text = f" {label}"
        if is_sel:
            self.safe_addnstr(y, 1, text.ljust(max_w), max_w, self.cp(1) | curses.A_BOLD)
        else:
            attr = self._badge_attr(label)
            self.safe_addnstr(y, 1, text, max_w, attr)

    def menu(
        self,
        title: str,
        items: list[tuple[str, str]],
        subtitle: str = "",
        footer: str = "",
        is_root_menu: bool = False,
        allow_refresh: bool = True,
    ) -> Optional[str]:
        """Returns selected key, '__REFRESH__' on Refresh/r, or None on Back/Quit/Esc."""
        if not items:
            self.show_text(title, [subtitle or "(No items found)"])
            return None

        def is_sep(pos: int) -> bool:
            return items[pos][0].startswith("sep")

        def step(start: int, delta: int) -> int:
            if not any(not is_sep(i) for i in range(len(items))):
                return start
            pos = (start + delta) % len(items)
            while is_sep(pos):
                pos = (pos + delta) % len(items)
            return pos

        buttons: list[tuple[str, str]] = []
        if allow_refresh:
            buttons.append(("refresh", "Refresh"))
        buttons.append(("back", "Quit" if is_root_menu else "Back"))
        hint = footer or ("Tap/↑↓ Enter" if self.mouse_enabled else "↑↓/jk Enter")

        idx = 0
        if is_sep(idx):
            idx = step(idx, 1)
        top = 0
        while True:
            h, w = self.dims()
            hitboxes = self.draw_chrome(title, buttons, hint)
            row = 2
            if subtitle:
                for line in textwrap.wrap(subtitle, max(10, w - 4))[:2]:
                    self.safe_addnstr(row, 2, line, max(1, w - 4), self.cp(2))
                    row += 1
                row += 1
            avail = max(1, h - row - 1)
            if idx < top:
                top = idx
            elif idx >= top + avail:
                top = idx - avail + 1

            row_start = row
            for i in range(avail):
                pos = top + i
                if pos >= len(items):
                    break
                key, label = items[pos]
                self._render_menu_row(row + i, label, w, pos == idx, is_sep(pos))

            self.scr.refresh()
            ch = self.scr.getch()
            if ch == curses.KEY_MOUSE:
                try:
                    _mid, mx, my, _mz, bstate = curses.getmouse()
                except curses.error:
                    continue
                if self._is_scroll_up(bstate):
                    idx = step(idx, -1)
                elif self._is_scroll_down(bstate):
                    idx = step(idx, 1)
                elif self._is_tap(bstate):
                    if my == h - 1:
                        act = self._hit_button(mx, hitboxes)
                        if act == "refresh":
                            return "__REFRESH__"
                        if act == "back":
                            return None
                    elif row_start <= my < row_start + avail:
                        pos = top + (my - row_start)
                        if 0 <= pos < len(items) and not is_sep(pos):
                            idx = pos
                            return items[pos][0]
            elif ch in (curses.KEY_UP, ord("k")):
                idx = step(idx, -1)
            elif ch in (curses.KEY_DOWN, ord("j")):
                idx = step(idx, 1)
            elif ch == curses.KEY_PPAGE:
                idx = max(0, idx - avail)
                if is_sep(idx):
                    idx = step(idx, -1)
            elif ch == curses.KEY_NPAGE:
                idx = min(len(items) - 1, idx + avail)
                if is_sep(idx):
                    idx = step(idx, 1)
            elif ch in (10, 13, curses.KEY_ENTER):
                if not is_sep(idx):
                    return items[idx][0]
            elif ch == ord("r") and allow_refresh:
                return "__REFRESH__"
            elif ch in (27, ord("q")):
                return None

    def show_text(
        self,
        title: str,
        lines: list[str],
        color_fn: Optional[Callable[[str], int]] = None,
        extra_buttons: Optional[list[tuple[str, str]]] = None,
    ) -> Optional[str]:
        """Scrollable viewer with touch/wheel + tappable buttons. Returns button id or None."""
        wrapped: list[str] = []
        _, w = self.dims()
        max_w = max(12, w - 3)
        for line in lines:
            if not line:
                wrapped.append("")
            else:
                wrapped.extend(textwrap.wrap(line, max_w, replace_whitespace=False) or [""])

        buttons: list[tuple[str, str]] = list(extra_buttons or [])
        buttons.append(("up", "▲"))
        buttons.append(("down", "▼"))
        buttons.append(("back", "Back"))

        offset = 0
        while True:
            h, w = self.dims()
            avail = max(1, h - 3)
            max_off = max(0, len(wrapped) - avail)
            offset = min(offset, max_off)
            pct = f"{min(100, int((offset + avail) * 100 / max(1, len(wrapped))))}%" if len(wrapped) > avail else ""
            hitboxes = self.draw_chrome(title, buttons, pct)
            for i in range(avail):
                pos = offset + i
                if pos >= len(wrapped):
                    break
                ln = wrapped[pos]
                attr = color_fn(ln) if color_fn else self._badge_attr(ln)
                self.safe_addnstr(2 + i, 1, ln, max(1, w - 2), attr)
            self.scr.refresh()
            ch = self.scr.getch()
            if ch == curses.KEY_MOUSE:
                try:
                    _mid, mx, my, _mz, bstate = curses.getmouse()
                except curses.error:
                    continue
                if self._is_scroll_up(bstate):
                    offset = max(0, offset - 3)
                elif self._is_scroll_down(bstate):
                    offset = min(max_off, offset + 3)
                elif self._is_tap(bstate) and my == h - 1:
                    act = self._hit_button(mx, hitboxes)
                    if act == "up":
                        offset = max(0, offset - max(1, avail // 2))
                    elif act == "down":
                        offset = min(max_off, offset + max(1, avail // 2))
                    elif act == "back":
                        return None
                    elif act:
                        return act
            elif ch in (curses.KEY_DOWN, ord("j")):
                offset = min(max_off, offset + 1)
            elif ch in (curses.KEY_UP, ord("k")):
                offset = max(0, offset - 1)
            elif ch == curses.KEY_NPAGE:
                offset = min(max_off, offset + avail)
            elif ch == curses.KEY_PPAGE:
                offset = max(0, offset - avail)
            elif ch in (27, ord("q"), 10, 13, curses.KEY_ENTER):
                return None

    def message(self, title: str, body: str, kind: str = "info") -> None:
        pair = {"ok": 3, "warn": 4, "err": 5}.get(kind, 2)
        self.show_text(title, body.splitlines(), lambda _l: self.cp(pair))

    def confirm(self, title: str, body: str, require_word: Optional[str] = None) -> bool:
        if require_word:
            ans = self.prompt(
                title,
                f"{body}\n\nType '{require_word}' to confirm (empty/Cancel aborts):",
                "",
            )
            return ans == require_word
        buttons = [("yes", "Yes"), ("no", "No")]
        while True:
            h, w = self.dims()
            hitboxes = self.draw_chrome(title, buttons, "y/n")
            row = 3
            for line in body.splitlines():
                for wl in textwrap.wrap(line, max(10, w - 4)) or [""]:
                    if row < h - 2:
                        self.safe_addnstr(row, 2, wl, max(1, w - 4), self.cp(4) | curses.A_BOLD)
                        row += 1
            self.scr.refresh()
            ch = self.scr.getch()
            if ch == curses.KEY_MOUSE:
                try:
                    _mid, mx, my, _mz, bstate = curses.getmouse()
                except curses.error:
                    continue
                if self._is_tap(bstate) and my == h - 1:
                    act = self._hit_button(mx, hitboxes)
                    if act == "yes":
                        return True
                    if act == "no":
                        return False
            elif ch in (ord("y"), ord("Y")):
                return True
            elif ch in (ord("n"), ord("N"), 27, ord("q")):
                return False

    def prompt(self, title: str, body: str, default: str = "", secret: bool = False) -> Optional[str]:
        try:
            curses.curs_set(1)
        except curses.error:
            pass
        curses.noecho()
        buf = list(default)
        buttons = [("ok", "Submit"), ("cancel", "Cancel")]
        try:
            while True:
                h, w = self.dims()
                hitboxes = self.draw_chrome(title, buttons, "Enter/Esc")
                row = 3
                for line in body.splitlines():
                    for wl in textwrap.wrap(line, max(10, w - 4)) or [""]:
                        if row < h - 4:
                            self.safe_addnstr(row, 2, wl, max(1, w - 4))
                            row += 1
                row += 1
                shown = "*" * len(buf) if secret else "".join(buf)
                field_y = min(row, h - 2)
                max_fw = max(1, w - 4)
                field = f"> {shown}"
                self.safe_addnstr(field_y, 2, field.ljust(max_fw), max_fw, self.cp(1))
                try:
                    self.scr.move(field_y, min(w - 2, 4 + len(shown)))
                except curses.error:
                    pass
                self.scr.refresh()
                ch = self.scr.getch()
                if ch == curses.KEY_MOUSE:
                    try:
                        _mid, mx, my, _mz, bstate = curses.getmouse()
                    except curses.error:
                        continue
                    if self._is_tap(bstate) and my == h - 1:
                        act = self._hit_button(mx, hitboxes)
                        if act == "ok":
                            return "".join(buf).strip()
                        if act == "cancel":
                            return None
                elif ch in (10, 13, curses.KEY_ENTER):
                    return "".join(buf).strip()
                elif ch == 27:
                    return None
                elif ch in (curses.KEY_BACKSPACE, 127, 8):
                    if buf:
                        buf.pop()
                elif 32 <= ch <= 126:
                    buf.append(chr(ch))
        finally:
            try:
                curses.curs_set(0)
            except curses.error:
                pass


# --------------------------------------------------------------------------
# Menu 1: Drives & Filesystems (bypass Android vold)
# --------------------------------------------------------------------------

def check_helpers(ui: TUI) -> None:
    lines = ["Userspace filesystem helper status:", ""]
    missing_pkgs: set[str] = set()
    for binary, pkg, desc in FS_HELPERS:
        found = shutil.which(binary)
        if found:
            lines.append(f"  [OK]   {binary:<12} {desc}")
        else:
            lines.append(f"  [MISS] {binary:<12} {desc} ({pkg})")
            missing_pkgs.add(pkg)

    lines.append("")
    if missing_pkgs:
        pkgs = " ".join(sorted(missing_pkgs))
        lines.append("Run `pkg install` as non-root Termux user:")
        lines.append(f"  pkg install {pkgs}")
        lines.append("(btrfs-progs/hfsprogs/nfs-utils are optional.)")
    else:
        lines.append("All common filesystem helpers are installed.")

    def color(ln: str) -> int:
        if "[OK]" in ln:
            return ui.cp(3)
        if "[MISS]" in ln:
            return ui.cp(4)
        return 0

    ui.show_text("Helper Packages", lines, color)


def fsck_block_flow(ui: TUI, dev: dict) -> None:
    """Run a safe, read-only filesystem check on an unmounted external device."""
    if is_internal_block(dev["name"]):
        ui.message("Blocked", f"Refusing fsck on internal/protected device: {dev['name']}", "err")
        return
    if dev["mounts"]:
        ui.message(
            "Device Mounted",
            f"{dev['path']} is currently mounted:\n  "
            + "\n  ".join(dev["mounts"])
            + "\n\nUnmount it first to avoid false corruption warnings.",
            "warn",
        )
        return

    fstype = dev["fstype"].lower()
    cmd_map = {
        "exfat": ("fsck.exfat", ["fsck.exfat", "-n", dev["path"]], "exfatprogs"),
        "ext4": ("fsck.ext4", ["fsck.ext4", "-n", "-f", dev["path"]], "e2fsprogs"),
        "ext3": ("fsck.ext3", ["fsck.ext3", "-n", "-f", dev["path"]], "e2fsprogs"),
        "ext2": ("fsck.ext2", ["fsck.ext2", "-n", "-f", dev["path"]], "e2fsprogs"),
        "f2fs": ("fsck.f2fs", ["fsck.f2fs", "-d", "0", dev["path"]], "f2fs-tools"),
        "vfat": ("fsck.vfat", ["fsck.vfat", "-n", dev["path"]], "dosfstools"),
        "ntfs": ("ntfsfix", ["ntfsfix", "-n", dev["path"]], "ntfs-3g"),
        "btrfs": ("btrfs", ["btrfs", "check", "--readonly", dev["path"]], "btrfs-progs"),
        "hfsplus": ("fsck.hfsplus", ["fsck.hfsplus", "-n", dev["path"]], "hfsprogs"),
    }
    spec = cmd_map.get(fstype)
    if not spec:
        ui.message(
            "Unsupported FS",
            f"No read-only fsck command mapped for type='{dev['fstype']}'.\n"
            "Try running `blkid` or installing helper tools first.",
            "warn",
        )
        return
    binary, cmd, pkg = spec
    if not shutil.which(binary):
        ui.message(
            "Missing Checker",
            f"'{binary}' not found.\nInstall in non-root Termux: pkg install {pkg}",
            "err",
        )
        return

    if not ui.confirm("Read-Only Filesystem Check", f"Run safe check:\n  {' '.join(cmd)}\n\n(No changes will be written.)"):
        return

    rc, out, err = run_cmd(cmd, timeout=120)
    combined = "\n".join(x for x in (out, err) if x) or "(no output)"
    tag = "[OK] Check finished cleanly." if rc == 0 else f"[WARN] Exit code {rc}"
    ui.message(f"fsck {dev['name']}", f"{tag}\n\n{combined}", "ok" if rc == 0 else "warn")


def fstrim_block_flow(ui: TUI, dev: dict) -> None:
    """Run fstrim on a mounted, writable external block device."""
    if is_internal_block(dev["name"]):
        ui.message("Blocked", f"Refusing fstrim on internal/protected device: {dev['name']}", "err")
        return
    if not dev["mounts"]:
        ui.message("Not Mounted", f"{dev['path']} is not mounted.\nMount it first before running fstrim.", "warn")
        return
    if not shutil.which("fstrim"):
        ui.message("Missing Tool", "'fstrim' not found.\nInstall in non-root Termux: pkg install util-linux", "err")
        return

    mnt_tgt = dev["mounts"][0].split(" (", 1)[0]
    is_mnt, is_ro = is_path_readonly(mnt_tgt)
    if not is_mnt:
        ui.message("Not Mounted", f"Mountpoint not found in /proc/mounts: {mnt_tgt}", "warn")
        return
    if is_ro:
        ui.message("Read-Only Mount", f"{mnt_tgt} is mounted read-only [RO]. Cannot TRIM.", "warn")
        return
    if dev["fstype"].lower() in NETWORK_FS:
        ui.message("Unsupported", "fstrim does not apply to network shares.", "warn")
        return

    if not ui.confirm("Run fstrim", f"TRIM free blocks on:\n  {mnt_tgt} ({dev['path']})\n\n(Requires drive/controller discard support.)"):
        return

    rc, out, err = run_cmd(["fstrim", "-v", mnt_tgt], timeout=120)
    combined = "\n".join(x for x in (out, err) if x) or "(no output)"
    ui.message(f"fstrim {dev['name']}", combined, "ok" if rc == 0 else "warn")


def menu_saf_roots(ui: TUI) -> None:
    """Manage shared SAF roots ('saf_roots') in /data/adb/hyperion-ctl/state.json."""
    while True:
        roots = read_saf_roots()
        mounts = get_mounts()
        items: list[tuple[str, str]] = []
        for i, root_path in enumerate(roots):
            is_mnt, is_ro = is_path_readonly(root_path, mounts)
            badge = "[RO] " if (is_mnt and is_ro) else "[RW] " if is_mnt else "[OFF]"
            items.append((f"rm:{i}", f"{badge} {root_path}"))
        if not roots:
            items.append(("sep_empty", "No SAF directories configured"))
        items += [
            ("sep_act", "Actions"),
            ("add", "+ Add Directory to SAF"),
        ]
        sel = ui.menu(
            "SAF Directories (state.json)",
            items,
            subtitle="Synced with Hyperion Manager DocumentsProvider",
        )
        if sel is None:
            return
        if sel == "__REFRESH__":
            continue
        if sel == "add":
            quick = sorted({
                tgt for _src, tgt, _fs, _opts in mounts
                if tgt.startswith(str(DEFAULT_MNT_ROOT) + "/") and tgt not in roots
            })
            if quick:
                picks = [(p, f"[MNT] {p}") for p in quick] + [("__CUSTOM__", "+ Enter custom path")]
                choice = ui.menu("Pick Directory for SAF", picks, allow_refresh=False)
                if not choice:
                    continue
                if choice == "__CUSTOM__":
                    path = ui.prompt("Add SAF Directory", "Enter absolute path:", str(DEFAULT_MNT_ROOT) + "/")
                else:
                    path = choice
            else:
                path = ui.prompt("Add SAF Directory", "Enter absolute path:", str(DEFAULT_MNT_ROOT) + "/")
            if not path:
                continue
            ok, err = add_saf_root(path)
            if ok:
                ui.message(
                    "SAF Root Added",
                    f"[OK] Added to state.json:\n  {path}\n\n"
                    "Tip: Reopen Hyperion Manager or Files app to refresh SAF roots.",
                    "ok",
                )
            else:
                ui.message("SAF Error", f"[ERR] {err}", "err")
        elif sel.startswith("rm:"):
            target = roots[int(sel.split(":")[1])]
            if ui.confirm("Remove SAF Root", f"Remove from Android SAF picker?\n  {target}\n\n(Files are NOT deleted.)"):
                ok, err = remove_saf_root(target)
                if ok:
                    ui.message("Removed", f"[OK] Removed SAF root:\n  {target}", "ok")
                else:
                    ui.message("SAF Error", f"[ERR] {err}", "err")


def show_automount_log(ui: TUI) -> None:
    """View and optionally clear /data/local/tmp/hyperion-automount.log."""
    def color(ln: str) -> int:
        if "FAILED" in ln or "[ERR]" in ln:
            return ui.cp(5)
        if "SKIP" in ln or "ro fallback" in ln or "[WARN]" in ln:
            return ui.cp(4)
        if "MOUNTED" in ln and "UNMOUNTED" not in ln:
            return ui.cp(3)
        if "UNMOUNTED" in ln or ln.startswith("──"):
            return ui.cp(2) | curses.A_BOLD
        return 0

    while True:
        if not AUTOMOUNT_LOG.is_file():
            lines = [
                f"[WARN] Log not found: {AUTOMOUNT_LOG}",
                "",
                "Is the Hyperion AutoMount module installed and booted?",
            ]
        else:
            raw = read_text(AUTOMOUNT_LOG, "")
            tail = raw.splitlines()[-200:] if raw else ["(log file is empty)"]
            lines = [f"── {AUTOMOUNT_LOG} (last {len(tail)} lines) ──", ""] + tail
        act = ui.show_text(
            "Auto-Mount Log",
            lines,
            color_fn=color,
            extra_buttons=[("refresh", "Refresh"), ("clear", "Clear")],
        )
        if act == "refresh":
            continue
        if act == "clear":
            if AUTOMOUNT_LOG.is_file() and ui.confirm("Clear Log", f"Truncate {AUTOMOUNT_LOG}?"):
                ok, err = write_text(AUTOMOUNT_LOG, "")
                if not ok:
                    ui.message("Error", f"[ERR] {err}", "err")
            continue
        return


# --------------------------------------------------------------------------
# LUKS2 Encrypted Drive Helpers (parity with Hyperion Kernel Manager)
# --------------------------------------------------------------------------

def is_luks_fstype(fstype: str) -> bool:
    return fstype.strip().lower() in LUKS_FS_TYPES


def luks_state_key(uuid: str, device: str) -> str:
    clean_uuid = uuid.strip()
    return clean_uuid if clean_uuid else os.path.basename(device)


def luks_default_mapper(uuid: str) -> str:
    clean = re.sub(r"[^a-z0-9]", "", uuid.strip().lower())
    return f"luks_{clean[:8]}" if len(clean) >= 8 else "luks_vol"


def resolve_cryptsetup() -> tuple[Optional[str], Optional[dict[str, str]]]:
    """Return (binary_path, env) matching hyperion-automount & Hyperion Manager."""
    env = os.environ.copy()
    if MODULE_CRYPTSETUP.is_file() and os.access(MODULE_CRYPTSETUP, os.X_OK):
        return str(MODULE_CRYPTSETUP), env
    if TERMUX_CRYPTSETUP.is_file() and os.access(TERMUX_CRYPTSETUP, os.X_OK):
        cur_ld = env.get("LD_LIBRARY_PATH", "")
        env["LD_LIBRARY_PATH"] = f"{TERMUX_LIB}:{cur_ld}" if cur_ld else TERMUX_LIB
        return str(TERMUX_CRYPTSETUP), env
    found = shutil.which("cryptsetup")
    if found:
        return found, env
    return None, None


def read_luks_states() -> list[dict]:
    """Read unlocked LUKS2 state files from /data/local/tmp/hyperion-luks-state/."""
    entries: list[dict] = []
    if not LUKS_STATE_DIR.is_dir():
        return entries
    for sf in safe_iterdir(LUKS_STATE_DIR):
        if not sf.is_file():
            continue
        parts = read_text(sf).split("|")
        if len(parts) < 4:
            continue
        entries.append({
            "key": sf.name,
            "device": parts[0].strip(),
            "uuid": parts[1].strip(),
            "mapper": parts[2].strip(),
            "mount_point": parts[3].strip(),
            "link_path": parts[4].strip() if len(parts) >= 5 else "",
        })
    return entries


def _blkid_field(dev_path: str, field: str) -> str:
    if not shutil.which("blkid"):
        return ""
    rc, out, _ = run_cmd(["blkid", "-s", field, "-o", "value", dev_path], timeout=10)
    if rc == 0 and out.strip():
        return out.splitlines()[0].strip()
    rc2, out2, _ = run_cmd(["blkid", dev_path], timeout=10)
    if rc2 == 0 and out2:
        m = re.search(rf'(?<![A-Z]){re.escape(field)}="([^"]+)"', out2)
        if m:
            return m.group(1).strip()
    return ""


def _zero_bytes(buf: bytearray) -> None:
    for i in range(len(buf)):
        buf[i] = 0


def _notify_luks_cleaned(uuid: str, mapper: str = "") -> None:
    if shutil.which("am"):
        cmd = [
            "am", "broadcast",
            "-n", ACTION_RCV,
            "-a", f"{APP_PKG}.ACTION_LUKS_CLEANED",
            "--es", "uuid", uuid,
        ]
        if mapper:
            cmd += ["--es", "mapper", mapper]
        run_cmd(cmd, timeout=5)


def luks_unlock_and_mount(ui: TUI, dev: dict) -> None:
    """Unlock LUKS2 via stdin (no CLI arg or temp file) and mount with noatime."""
    if is_internal_block(dev["name"]):
        ui.message("Blocked", f"Refusing to unlock internal/protected device: {dev['name']}", "err")
        return
    cs_bin, cs_env = resolve_cryptsetup()
    if not cs_bin or cs_env is None:
        ui.message(
            "Missing cryptsetup",
            "cryptsetup not found.\nInstall in non-root Termux: pkg install cryptsetup\n"
            f"Or place a static arm64 binary at {MODULE_CRYPTSETUP}.",
            "err",
        )
        return
    try:
        probe = subprocess.run(
            [cs_bin, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=cs_env,
            timeout=10,
        )
        if probe.returncode != 0:
            err_txt = (probe.stderr or probe.stdout).strip() or f"exit {probe.returncode}"
            ui.message("cryptsetup Error", f"Found {cs_bin}, but it failed to run:\n{err_txt}", "err")
            return
    except Exception as exc:
        ui.message("cryptsetup Error", f"Found {cs_bin}, but it failed to run:\n{exc}", "err")
        return

    uuid = dev.get("uuid") or _blkid_field(dev["path"], "UUID")
    key = luks_state_key(uuid, dev["path"])
    mapper = luks_default_mapper(uuid)
    mapped_path = f"/dev/mapper/{mapper}"

    pwd_str = ui.prompt(
        f"Unlock LUKS2 ({dev['name']})",
        f"Device: {dev['path']}\nUUID  : {uuid or '(unknown)'}\n\nEnter LUKS2 passphrase:",
        "",
        secret=True,
    )
    if not pwd_str:
        return

    pw_buf = bytearray(pwd_str.encode("utf-8"))
    del pwd_str

    try:
        if not os.path.exists(mapped_path):
            proc = subprocess.Popen(
                [cs_bin, "open", "--key-file", "-", dev["path"], mapper],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=cs_env,
            )
            out_b, err_b = proc.communicate(input=bytes(pw_buf), timeout=60)
            if proc.returncode != 0:
                err_txt = (err_b or out_b).decode("utf-8", errors="replace").strip()
                ui.message(
                    "Unlock Failed",
                    err_txt or f"cryptsetup open failed (exit {proc.returncode}). Wrong passphrase?",
                    "err",
                )
                return
    except Exception as exc:
        ui.message("Unlock Error", str(exc), "err")
        return
    finally:
        _zero_bytes(pw_buf)

    # Probe inner filesystem & label (e.g. ext4 / AYAN)
    fs_type = _blkid_field(mapped_path, "TYPE") or "ext4"
    label = _blkid_field(mapped_path, "LABEL")
    name = sanitize_name(label) or mapper
    mnt_dir = str(DEFAULT_MNT_ROOT / name)
    link_path = str(LINK_BASE / name)

    mnt_opts_map = {
        "ext4": "rw,noatime,nodev,nosuid",
        "f2fs": "rw,noatime,nodev,nosuid",
        "btrfs": "rw,noatime,compress=zstd",
        "ntfs": "rw,noatime,umask=0000,utf8",
        "exfat": "rw,noatime,umask=0000",
        "iso9660": "ro,noatime",
        "udf": "ro,noatime",
        "hfs": "ro,noatime",
        "hfsplus": "ro,noatime",
        "squashfs": "ro,noatime",
    }
    mnt_opts = mnt_opts_map.get(fs_type, "noatime")

    try:
        Path(mnt_dir).mkdir(parents=True, exist_ok=True)
        LINK_BASE.mkdir(parents=True, exist_ok=True)
        LUKS_STATE_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        ui.message("Directory Error", str(exc), "err")
        return

    rc, _out, err = run_cmd(["mount", "-t", fs_type, "-o", mnt_opts, mapped_path, mnt_dir], timeout=30)
    if rc != 0:
        rc, _out, err = run_cmd(["mount", "-o", "noatime", mapped_path, mnt_dir], timeout=30)
    if rc != 0:
        # Roll back opened mapper cleanly
        try:
            Path(mnt_dir).rmdir()
        except OSError:
            pass
        run_cmd([cs_bin, "close", mapper], timeout=20)
        ui.message("Mount Failed", f"Unlocked, but mount failed:\n{err or f'exit {rc}'}", "err")
        return

    ensure_external_symlink(mnt_dir)
    try:
        (LUKS_STATE_DIR / key).write_text(
            f"{dev['path']}|{uuid}|{mapper}|{mnt_dir}|{link_path}\n",
            encoding="utf-8",
        )
    except OSError:
        pass

    ui.message(
        "LUKS2 Unlocked & Mounted",
        f"[OK] {dev['path']} -> {mapped_path}\n"
        f"     Mount : {mnt_dir} ({fs_type}, {mnt_opts})\n"
        f"     Link  : {link_path}",
        "ok",
    )


def luks_lock_and_eject(ui: TUI, entry: dict) -> None:
    """Flush, unmount, close LUKS2 mapper, and remove symlink/state/notification."""
    cs_bin, cs_env = resolve_cryptsetup()
    if not cs_bin or cs_env is None:
        ui.message(
            "Missing cryptsetup",
            "cryptsetup not found.\nInstall in non-root Termux: pkg install cryptsetup\n"
            f"Or place a static arm64 binary at {MODULE_CRYPTSETUP}.",
            "err",
        )
        return
    try:
        probe = subprocess.run(
            [cs_bin, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=cs_env,
            timeout=10,
        )
        if probe.returncode != 0:
            err_txt = (probe.stderr or probe.stdout).strip() or f"exit {probe.returncode}"
            ui.message("cryptsetup Error", f"Found {cs_bin}, but it failed to run:\n{err_txt}", "err")
            return
    except Exception as exc:
        ui.message("cryptsetup Error", f"Found {cs_bin}, but it failed to run:\n{exc}", "err")
        return

    mapper = entry["mapper"]
    mnt_dir = entry["mount_point"].rstrip("/")
    uuid = entry["uuid"]
    key = entry.get("key") or luks_state_key(uuid, entry.get("device", mapper))

    if not ui.confirm(
        f"Lock & Eject {mapper}",
        f"Sync, unmount, and close:\n  Mount : {mnt_dir}\n  Mapper: {mapper}",
    ):
        return

    run_cmd(["sync"], timeout=30)
    mounts = get_mounts()
    if any(tgt.rstrip("/") == mnt_dir for _s, tgt, _f, _o in mounts):
        rc, out, err = run_cmd(["umount", mnt_dir], timeout=30)
        if rc != 0:
            ui.message("Unmount Busy / Failed", err or out or f"exit {rc}", "err")
            return

    proc = subprocess.run(
        [cs_bin, "close", mapper],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=cs_env,
        timeout=30,
    )
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout).strip() or f"exit {proc.returncode}"
        ui.message("Close Failed", msg, "err")
        return

    cleanup_mount_artifacts(mnt_dir)
    for p in (LUKS_STATE_DIR / key, LUKS_PROMPTED_DIR / key):
        try:
            if p.exists():
                p.unlink()
        except OSError:
            pass
    _notify_luks_cleaned(uuid, mapper)
    ui.message("Locked & Ejected", f"[OK] {mapper} closed and {mnt_dir} cleaned up.", "ok")


def menu_luks(ui: TUI) -> None:
    """Manage encrypted LUKS2 partitions (unlock/mount & Lock & Eject)."""
    while True:
        states = read_luks_states()
        devs = detect_removable_blocks()
        unlocked_devs = {s["device"] for s in states}
        unlocked_uuids = {s["uuid"] for s in states if s["uuid"]}
        locked_luks = [
            d for d in devs
            if is_luks_fstype(d["fstype"])
            and d["path"] not in unlocked_devs
            and (not d.get("uuid") or d["uuid"] not in unlocked_uuids)
        ]

        items: list[tuple[str, str]] = []
        if states:
            items.append(("sep_open", "Unlocked (tap to Lock & Eject)"))
            for i, st in enumerate(states):
                items.append((f"lock:{i}", f"[MNT] {st['mapper']} -> {st['mount_point']}"))
        if locked_luks:
            items.append(("sep_locked", "Locked (tap to Unlock & Mount)"))
            for i, d in enumerate(locked_luks):
                lbl = f" '{d['label']}'" if d["label"] else ""
                items.append((f"unlock:{i}", f"[LUKS] {d['name']:<9} {d['size']:>8}{lbl}"))
        if not states and not locked_luks:
            items.append(("sep_none", "No LUKS2 drives detected"))
        cs_bin, _ = resolve_cryptsetup()
        sub = f"cryptsetup: {'OK' if cs_bin else 'MISSING'}"
        sel = ui.menu("Encrypted (LUKS2) Drives", items, subtitle=sub)
        if sel is None:
            return
        if sel == "__REFRESH__":
            continue
        if sel.startswith("lock:"):
            luks_lock_and_eject(ui, states[int(sel.split(":")[1])])
        elif sel.startswith("unlock:"):
            luks_unlock_and_mount(ui, locked_luks[int(sel.split(":")[1])])


def mount_block_flow(ui: TUI, dev: dict) -> None:
    fs_choices = [
        ("auto", "auto (let kernel probe)"),
        ("exfat", "exFAT (SD cards / USB)"),
        ("ntfs", "NTFS (kernel driver)"),
        ("ntfs-3g", "NTFS (ntfs-3g FUSE helper, full RW)"),
        ("btrfs", "BTRFS (Linux SSD / USB)"),
        ("hfsplus", "HFS+ (macOS)"),
        ("hfs", "HFS (legacy macOS)"),
        ("iso9660", "ISO9660 (CD/ISO image, read-only)"),
        ("udf", "UDF (DVD/ISO image, read-only)"),
        ("ext4", "ext4 (Linux)"),
        ("vfat", "FAT32 / vfat"),
    ]
    fs = ui.menu(
        f"Mount {dev['name']} ({dev['size']})",
        fs_choices,
        subtitle=f"Detected: {dev['path']} | type={dev['fstype']} | label={dev['label'] or 'none'}",
    )
    if not fs or fs == "__REFRESH__":
        return

    default_name = sanitize_name(dev["label"]) or dev["name"]
    default_mnt = str(DEFAULT_MNT_ROOT / default_name)
    mnt = ui.prompt("Mountpoint", f"Enter mount directory for {dev['path']}:", default_mnt)
    if not mnt:
        return

    ro_default = fs in ("iso9660", "udf") or dev["ro"]
    ro = ro_default or ui.confirm("Mount Mode", "Mount read-only (-o ro)?\n(Recommended for HFS+/damaged drives.)")

    Path(mnt).mkdir(parents=True, exist_ok=True)
    if fs == "ntfs-3g":
        if not shutil.which("ntfs-3g"):
            ui.message("Missing Helper", "ntfs-3g is not installed.\nIn non-root Termux run: pkg install ntfs-3g", "err")
            return
        cmd = ["ntfs-3g"] + (["-o", "ro"] if ro else []) + [dev["path"], mnt]
    else:
        cmd = ["mount"]
        if fs != "auto":
            cmd += ["-t", fs]
        if ro:
            cmd += ["-o", "ro"]
        cmd += [dev["path"], mnt]

    rc, out, err = run_cmd(cmd)
    if rc == 0:
        ensure_external_symlink(mnt)
        ui.message("Mounted", f"Successfully mounted:\n  {dev['path']}\n  -> {mnt} ({fs}{', ro' if ro else ''})\n  Shortcut: {LINK_BASE / Path(mnt).name}", "ok")
    else:
        ui.message("Mount Failed", f"Command: {' '.join(cmd)}\n\n{err or out or 'Unknown error'}", "err")


def unmount_flow(ui: TUI) -> None:
    mounts = [
        (src, tgt, fstype, opts)
        for src, tgt, fstype, opts in get_mounts()
        if tgt.startswith("/mnt/")
        or tgt.startswith("/storage/")
        or fstype in ("cifs", "nfs", "nfs4", "btrfs", "exfat", "ntfs", "fuseblk", "hfs", "hfsplus", "iso9660", "udf")
    ]
    if not mounts:
        ui.message("Unmount", "No external /mnt/ or network mounts found.", "info")
        return
    items = [(tgt, f"{tgt}  <-  {src} [{fstype}]") for src, tgt, fstype, _ in mounts]
    tgt = ui.menu("Select Mount to Unmount", items)
    if not tgt or tgt == "__REFRESH__":
        return
    if not ui.confirm("Confirm Unmount", f"Unmount:\n  {tgt}\n\nMake sure no app or shell is using files there."):
        return
    rc, out, err = run_cmd(["umount", tgt])
    if rc == 0:
        cleanup_mount_artifacts(tgt)
        ui.message("Unmounted", f"Cleanly unmounted {tgt} (cleaned symlink & state).", "ok")
    else:
        if ui.confirm("Unmount Busy / Failed", f"{err or out}\n\nTry lazy unmount (umount -l {tgt})?"):
            rc2, out2, err2 = run_cmd(["umount", "-l", tgt])
            if rc2 == 0:
                cleanup_mount_artifacts(tgt)
                ui.message("Lazy Unmounted", f"Lazy unmount requested for {tgt} (cleaned symlink & state).", "warn")
            else:
                ui.message("Unmount Failed", err2 or out2, "err")


def format_block_flow(ui: TUI, dev: dict) -> None:
    if is_internal_block(dev["name"]):
        ui.message("Blocked", f"Refusing to format internal/protected device: {dev['name']}", "err")
        return
    if dev["mounts"]:
        ui.message("Device Mounted", f"{dev['path']} is currently mounted:\n  " + "\n  ".join(dev["mounts"]) + "\n\nUnmount it first.", "err")
        return

    fmt_choices = [
        ("exfat", "exFAT (mkfs.exfat) — best for SD/OTG"),
        ("ntfs", "NTFS (mkfs.ntfs -f) — Windows"),
        ("vfat", "FAT32 (mkfs.vfat -F 32) — universal"),
        ("ext4", "ext4 (mkfs.ext4) — Linux"),
        ("btrfs", "BTRFS (mkfs.btrfs -f) — Linux SSD"),
        ("hfsplus", "HFS+ (mkfs.hfsplus) — macOS"),
    ]
    fs = ui.menu(
        f"FORMAT {dev['name']} ({dev['size']})",
        fmt_choices,
        subtitle="WARNING: All data on this device/partition will be permanently erased!",
    )
    if not fs or fs == "__REFRESH__":
        return

    cmd_map = {
        "exfat": ("mkfs.exfat", ["mkfs.exfat", dev["path"]], "exfatprogs"),
        "ntfs": ("mkfs.ntfs", ["mkfs.ntfs", "-f", dev["path"]], "ntfs-3g"),
        "vfat": ("mkfs.vfat", ["mkfs.vfat", "-F", "32", dev["path"]], "dosfstools"),
        "ext4": ("mkfs.ext4", ["mkfs.ext4", "-F", dev["path"]], "e2fsprogs"),
        "btrfs": ("mkfs.btrfs", ["mkfs.btrfs", "-f", dev["path"]], "btrfs-progs"),
        "hfsplus": ("mkfs.hfsplus", ["mkfs.hfsplus", dev["path"]], "hfsprogs"),
    }
    binary, cmd, pkg = cmd_map[fs]
    if not shutil.which(binary):
        ui.message("Missing Formatter", f"'{binary}' not found.\nInstall in non-root Termux: pkg install {pkg}", "err")
        return

    warn = (
        f"DESTRUCTIVE ACTION — DATA LOSS WARNING!\n\n"
        f"  Device : {dev['path']}\n"
        f"  Size   : {dev['size']}\n"
        f"  Label  : {dev['label'] or '(none)'}\n"
        f"  Current: {dev['fstype']}\n"
        f"  New FS : {fs}\n"
    )
    if not ui.confirm("CONFIRM FORMAT", warn, require_word="FORMAT"):
        ui.message("Canceled", "Format canceled. No data was modified.", "info")
        return

    rc, out, err = run_cmd(cmd, timeout=120)
    if rc == 0:
        ui.message("Format Complete", f"Formatted {dev['path']} as {fs}.\n\n{out}", "ok")
    else:
        ui.message("Format Failed", f"Command: {' '.join(cmd)}\n\n{err or out}", "err")


def mount_cifs_flow(ui: TUI) -> None:
    share = ui.prompt("CIFS / SMB Share", "Remote share path (e.g. //192.168.1.10/Share):", "//")
    if not share:
        return
    mnt = ui.prompt("Mountpoint", "Local mount directory:", str(DEFAULT_MNT_ROOT / "smb"))
    if not mnt:
        return
    user = ui.prompt("SMB Username", "Username (leave empty for guest):", "guest")
    if user is None:
        return
    pwd = ""
    if user and user != "guest":
        pwd = ui.prompt("SMB Password", f"Password for {user}:", "", secret=True)
        if pwd is None:
            return
    vers = ui.prompt("SMB Protocol Version", "vers= (e.g. 3.0, 2.1, 2.0, or empty for auto):", "3.0")
    if vers is None:
        return

    opts = []
    if not user or user == "guest":
        opts.append("guest")
    else:
        opts.append(f"username={user}")
        opts.append(f"password={pwd}")
    if vers:
        opts.append(f"vers={vers}")
    Path(mnt).mkdir(parents=True, exist_ok=True)
    cmd = ["mount", "-t", "cifs", share, mnt, "-o", ",".join(opts)]
    rc, out, err = run_cmd(cmd)
    if rc == 0:
        ensure_external_symlink(mnt)
        ui.message("CIFS Mounted", f"Mounted {share} -> {mnt}", "ok")
    else:
        hint = "\n\nTip: Install cifs-utils in non-root Termux if mount.cifs is missing." if not shutil.which("mount.cifs") else ""
        ui.message("CIFS Mount Failed", f"{err or out}{hint}", "err")


def mount_nfs_flow(ui: TUI) -> None:
    export = ui.prompt("NFS Export", "Remote export (e.g. 192.168.1.10:/srv/nfs):", "")
    if not export:
        return
    mnt = ui.prompt("Mountpoint", "Local mount directory:", str(DEFAULT_MNT_ROOT / "nfs"))
    if not mnt:
        return
    opts = ui.prompt("NFS Options", "Options (e.g. nolock,vers=3 or nolock,vers=4):", "nolock,vers=3")
    if opts is None:
        return
    Path(mnt).mkdir(parents=True, exist_ok=True)
    cmd = ["mount", "-t", "nfs", "-o", opts, export, mnt]
    rc, out, err = run_cmd(cmd)
    if rc == 0:
        ensure_external_symlink(mnt)
        ui.message("NFS Mounted", f"Mounted {export} -> {mnt}", "ok")
    else:
        ui.message("NFS Mount Failed", f"{err or out}\n\nNote: BusyBox/toybox mount may need `-o nolock,vers=3` or nfs-utils.", "err")


def menu_drives(ui: TUI) -> None:
    while True:
        devs = detect_removable_blocks()
        luks_states = read_luks_states()
        items: list[tuple[str, str]] = []
        for i, d in enumerate(devs):
            badges = []
            if d["mounts"]:
                badges.append("[MNT]")
            if is_luks_fstype(d["fstype"]):
                badges.append("[LUKS]")
            if d["ro"]:
                badges.append("[RO]")
            bstr = "".join(badges)
            bpad = f"{bstr} " if bstr else ""
            lbl = f" '{d['label']}'" if d["label"] else ""
            items.append((f"dev:{i}", f"{bpad}{d['name']:<9} {d['size']:>8} [{d['fstype']}]{lbl}"))
        am_on = read_automount_enabled()
        saf_count = len(read_saf_roots())
        items += [
            ("sep_sync", "Auto-Mount, LUKS2 & SAF"),
            ("automount", f"Auto-Mount: [{'ON' if am_on else 'OFF'}] (state.json)"),
            ("luks", f"Encrypted (LUKS2) Drives ({len(luks_states)} open)"),
            ("saf", f"SAF Directories ({saf_count} exposed)"),
            ("amlog", "View Auto-Mount log"),
            ("sep_net", "Network & Tools"),
            ("cifs", "Mount CIFS / SMB share"),
            ("nfs", "Mount NFS export"),
            ("umount", "Unmount external / network mount"),
            ("helpers", "Check helper packages"),
        ]
        sub = f"{len(devs)} drive(s) │ Auto-Mount: {'ON' if am_on else 'OFF'} │ {DEFAULT_MNT_ROOT}"
        sel = ui.menu("Drives & Filesystems", items, subtitle=sub)
        if sel is None:
            return
        if sel == "__REFRESH__":
            continue
        if sel == "automount":
            ok, err = write_automount_enabled(not am_on)
            if ok:
                ui.message("Auto-Mount", f"[OK] Shared Auto-Mount set to {'ON' if not am_on else 'OFF'}\n({STATE_JSON})", "ok")
            else:
                ui.message("Auto-Mount Error", f"[ERR] {err}", "err")
        elif sel == "luks":
            menu_luks(ui)
        elif sel == "saf":
            menu_saf_roots(ui)
        elif sel == "amlog":
            show_automount_log(ui)
        elif sel == "cifs":
            mount_cifs_flow(ui)
        elif sel == "nfs":
            mount_nfs_flow(ui)
        elif sel == "umount":
            unmount_flow(ui)
        elif sel == "helpers":
            check_helpers(ui)
        elif sel.startswith("dev:"):
            dev = devs[int(sel.split(":")[1])]
            if is_luks_fstype(dev["fstype"]):
                matched = next(
                    (
                        s for s in luks_states
                        if s["device"] == dev["path"] or (dev.get("uuid") and s["uuid"] == dev["uuid"])
                    ),
                    None,
                )
                act_items = [
                    ("lock" if matched else "unlock", "Lock & Eject (LUKS2)" if matched else "Unlock & Mount (LUKS2)"),
                    ("info", "Show details"),
                ]
            else:
                matched = None
                act_items = [
                    ("mount", "Mount device"),
                    ("fsck", "Check filesystem (fsck, read-only)"),
                    ("fstrim", "TRIM mounted drive (fstrim -v)"),
                    ("format", "Format device (DESTRUCTIVE)"),
                    ("info", "Show details"),
                ]
            act = ui.menu(
                f"{dev['name']} ({dev['size']})",
                act_items,
                subtitle=f"{dev['path']} │ {dev['fstype']} │ {', '.join(dev['mounts']) or 'unmounted'}",
                allow_refresh=False,
            )
            if act == "unlock":
                luks_unlock_and_mount(ui, dev)
            elif act == "lock" and matched:
                luks_lock_and_eject(ui, matched)
            elif act == "mount":
                mount_block_flow(ui, dev)
            elif act == "fsck":
                fsck_block_flow(ui, dev)
            elif act == "fstrim":
                fstrim_block_flow(ui, dev)
            elif act == "format":
                format_block_flow(ui, dev)
            elif act == "info":
                ro_tag = "[RO]" if dev["ro"] else "[RW]"
                lines = [
                    f"Path      : {dev['path']}",
                    f"Size      : {dev['size']} ({dev['size_bytes']} bytes)",
                    f"Partition : {'yes' if dev['is_part'] else 'no (whole disk)'}",
                    f"Mode      : {ro_tag}",
                    f"FS Type   : {dev['fstype']}",
                    f"UUID      : {dev.get('uuid') or '(none)'}",
                    f"Label     : {dev['label'] or '(none)'}",
                    f"Mounts    : {', '.join(dev['mounts']) or '(not mounted)'}",
                ]
                ui.show_text(f"Info: {dev['name']}", lines)


# --------------------------------------------------------------------------
# Menu 2: USB HID Gadget (configfs)
# --------------------------------------------------------------------------

def get_udc_name() -> str:
    udc_dir = Path("/sys/class/udc")
    if not udc_dir.is_dir():
        return ""
    entries = [p.name for p in safe_iterdir(udc_dir)]
    return entries[0] if entries else ""


def find_target_gadget() -> tuple[Optional[Path], bool]:
    """Return (gadget_dir, is_standalone_hyperion)."""
    v = GADGET_ROOT / HYPERION_GADGET_NAME
    if v.is_dir():
        return v, True
    g1 = GADGET_ROOT / "g1"
    if g1.is_dir():
        return g1, False
    if GADGET_ROOT.is_dir():
        others = [p for p in safe_iterdir(GADGET_ROOT) if p.is_dir()]
        if others:
            return others[0], False
    return None, True


def hid_status_lines() -> list[str]:
    cfg_mounted = any(t == str(CONFIGFS_ROOT) and fs == "configfs" for _, t, fs, _ in get_mounts())
    gadget, standalone = find_target_gadget()
    udc_avail = get_udc_name()
    lines = [
        f"configfs mounted : {'yes' if cfg_mounted else 'no'} ({CONFIGFS_ROOT})",
        f"Available UDC    : {udc_avail or '(none)'}",
        f"Active gadget    : {gadget if gadget else '(none)'}" + (" [standalone]" if gadget and standalone else " [Android g1]" if gadget else ""),
    ]
    if gadget:
        lines.append(f"Bound UDC        : {read_text(gadget / 'UDC') or '(unbound)'}")
        funcs = [p.name for p in safe_iterdir(gadget / "functions")] if (gadget / "functions").is_dir() else []
        lines.append(f"Functions        : {', '.join(funcs) if funcs else '(none)'}")
    lines.append(f"/dev/hidg0 (kbd) : {'present' if Path('/dev/hidg0').exists() else 'absent'}")
    lines.append(f"/dev/hidg1 (mse) : {'present' if Path('/dev/hidg1').exists() else 'absent'}")
    return lines


def enable_hid(ui: TUI, keyboard: bool, mouse: bool) -> None:
    if not GADGET_ROOT.is_dir():
        ui.message("configfs Unavailable", f"{GADGET_ROOT} does not exist.\nEnsure configfs is mounted and CONFIG_USB_CONFIGFS_F_HID=y.", "err")
        return
    udc = get_udc_name()
    if not udc:
        ui.message("No UDC Found", "No USB Device Controller found under /sys/class/udc.", "err")
        return

    gadget, standalone = find_target_gadget()
    if gadget is None:
        gadget = GADGET_ROOT / HYPERION_GADGET_NAME
        standalone = True
        try:
            gadget.mkdir(parents=True, exist_ok=True)
            write_text(gadget / "idVendor", "0x1d6b")
            write_text(gadget / "idProduct", "0x0104")
            write_text(gadget / "bcdDevice", "0x0100")
            write_text(gadget / "bcdUSB", "0x0200")
            sdir = gadget / "strings/0x409"
            sdir.mkdir(parents=True, exist_ok=True)
            write_text(sdir / "serialnumber", "hyperion-hid-01")
            write_text(sdir / "manufacturer", "Hyperion Kernel")
            write_text(sdir / "product", "Hyperion USB HID")
            cdir = gadget / "configs/b.1"
            cdir.mkdir(parents=True, exist_ok=True)
            csdir = cdir / "strings/0x409"
            csdir.mkdir(parents=True, exist_ok=True)
            write_text(csdir / "configuration", "HID Config")
            write_text(cdir / "MaxPower", "250")
        except Exception as exc:
            ui.message("Gadget Create Failed", str(exc), "err")
            return

    if not ui.confirm(
        "Enable USB HID Gadget",
        f"Gadget: {gadget}\nUDC   : {udc}\nEnable: "
        + ", ".join([x for x in ["Keyboard (hid.usb0)" if keyboard else "", "Mouse (hid.usb1)" if mouse else ""] if x])
        + "\n\nNote: USB will briefly disconnect/re-enumerate.",
    ):
        return

    cfg_dir = gadget / "configs/b.1"
    if not cfg_dir.is_dir():
        cfgs = sorted(p for p in (gadget / "configs").iterdir() if p.is_dir()) if (gadget / "configs").is_dir() else []
        if not cfgs:
            ui.message("No Config Dir", f"No config directory found inside {gadget}/configs", "err")
            return
        cfg_dir = cfgs[0]

    prev_udc = read_text(gadget / "UDC")
    if prev_udc:
        write_text(gadget / "UDC", "")

    errors: list[str] = []
    specs = []
    if keyboard:
        specs.append(("hid.usb0", "1", "1", "8", HID_KBD_DESC))
    if mouse:
        specs.append(("hid.usb1", "1", "2", "4", HID_MOUSE_DESC))

    for fname, subclass, proto, rlen, desc in specs:
        fdir = gadget / "functions" / fname
        try:
            fdir.mkdir(parents=True, exist_ok=True)
            write_text(fdir / "protocol", proto)
            write_text(fdir / "subclass", subclass)
            write_text(fdir / "report_length", rlen)
            (fdir / "report_desc").write_bytes(desc)
            link = cfg_dir / fname
            if not link.exists() and not link.is_symlink():
                os.symlink(fdir, link)
        except Exception as exc:
            errors.append(f"{fname}: {exc}")

    ok, err = write_text(gadget / "UDC", udc)
    if not ok:
        errors.append(f"UDC bind ({udc}): {err}")

    if errors:
        ui.message("HID Enable Errors", "\n".join(errors), "err")
    else:
        ui.message("HID Enabled", "\n".join(hid_status_lines()), "ok")


def disable_hid(ui: TUI) -> None:
    gadget, standalone = find_target_gadget()
    if gadget is None:
        ui.message("HID Gadget", "No active USB gadget found.", "info")
        return
    if not ui.confirm("Disable USB HID Gadget", f"Remove hid.usb0 / hid.usb1 from {gadget}?\nUSB will briefly re-enumerate."):
        return

    udc = get_udc_name()
    prev_udc = read_text(gadget / "UDC")
    if prev_udc:
        write_text(gadget / "UDC", "")

    errors: list[str] = []
    for cdir in (gadget / "configs").iterdir() if (gadget / "configs").is_dir() else []:
        if not cdir.is_dir():
            continue
        for fname in ("hid.usb0", "hid.usb1"):
            link = cdir / fname
            if link.is_symlink() or link.exists():
                try:
                    link.unlink()
                except Exception as exc:
                    errors.append(f"unlink {link}: {exc}")
    for fname in ("hid.usb0", "hid.usb1"):
        fdir = gadget / "functions" / fname
        if fdir.is_dir():
            try:
                fdir.rmdir()
            except Exception as exc:
                errors.append(f"rmdir {fdir}: {exc}")

    if standalone:
        # Remove empty standalone hyperion_hid tree cleanly.
        for sub in ("configs/b.1/strings/0x409", "configs/b.1", "strings/0x409"):
            p = gadget / sub
            if p.is_dir():
                try:
                    p.rmdir()
                except Exception:
                    pass
        try:
            gadget.rmdir()
        except Exception:
            pass
    elif prev_udc or udc:
        write_text(gadget / "UDC", prev_udc or udc)

    if errors:
        ui.message("HID Cleanup Warnings", "\n".join(errors), "warn")
    else:
        ui.message("HID Disabled", "Removed Hyperion HID functions cleanly.", "ok")


def menu_hid(ui: TUI) -> None:
    while True:
        status = " | ".join(hid_status_lines()[-2:])
        sel = ui.menu(
            "USB HID Gadget (configfs)",
            [
                ("status", "Show full gadget status"),
                ("kbd", "Enable virtual Keyboard (hid.usb0)"),
                ("mouse", "Enable virtual Mouse (hid.usb1)"),
                ("both", "Enable Keyboard + Mouse"),
                ("off", "Disable & clean up HID gadget"),
            ],
            subtitle=status,
        )
        if sel is None:
            return
        if sel == "__REFRESH__":
            continue
        if sel == "status":
            ui.show_text("USB HID Gadget Status", hid_status_lines())
        elif sel == "kbd":
            enable_hid(ui, True, False)
        elif sel == "mouse":
            enable_hid(ui, False, True)
        elif sel == "both":
            enable_hid(ui, True, True)
        elif sel == "off":
            disable_hid(ui)


# --------------------------------------------------------------------------
# Menu 3: Kernel Feature & Hardware Diagnostics
# --------------------------------------------------------------------------

def build_kernel_feature_lines(cfg: dict[str, str], err: str) -> list[str]:
    _, uname, _ = run_cmd(["uname", "-r"])
    lines = [f"Kernel: {uname or '(unknown)'}"]
    if err:
        lines.append(f"[ERR] {err}")
        return lines

    lines.append("")
    lines.append("── Live Runtime Nodes ──")
    boeffla = Path("/sys/class/misc/boeffla_wakelock_blocker/wakelock_blocker").exists()
    idler = Path("/sys/module/adreno_idler/parameters/adreno_idler_active")
    tcp_avail = read_text(Path("/proc/sys/net/ipv4/tcp_available_congestion_control"), "(unavailable)")
    lines.append(f"  [{'ON' if boeffla else 'OFF'}] Boeffla Wakelock Blocker")
    lines.append(f"  [{'ON' if idler.exists() else 'OFF'}] Adreno Idler active={read_text(idler, 'n/a')}")
    lines.append(f"  [OK] TCP algos: {tcp_avail}")

    for group, keys in HYPERION_CONFIG_GROUPS:
        lines.append("")
        lines.append(f"── {group} ──")
        for k in keys:
            val = cfg.get(k, "missing")
            tag = "ON" if val == "y" else "MOD" if val == "m" else "OFF"
            lines.append(f"  [{tag:<3}] {k}={val}")
    return lines


def build_hardware_diag_lines() -> list[str]:
    lines: list[str] = ["── USB Devices (/sys/bus/usb/devices) ──"]
    usb_root = Path("/sys/bus/usb/devices")
    unbound: list[str] = []
    if usb_root.is_dir():
        for dev in safe_iterdir(usb_root):
            vid = read_text(dev / "idVendor")
            pid = read_text(dev / "idProduct")
            if not vid or not pid:
                continue
            prod = read_text(dev / "product", "(unknown)")
            mfg = read_text(dev / "manufacturer", "")
            ifaces = []
            for ch in safe_iterdir(dev):
                if ch.name.startswith(dev.name + ":"):
                    drv = os.path.basename(os.path.realpath(ch / "driver")) if (ch / "driver").is_symlink() else "NONE"
                    if drv == "NONE":
                        unbound.append(f"{vid}:{pid} {prod}")
                    ifaces.append(f"{ch.name.split(':')[-1]}={drv}")
            label = f"{mfg} {prod}".strip()
            lines.append(f"  {dev.name:<6} {vid}:{pid}  {label}")
            if ifaces:
                lines.append(f"         drv: {', '.join(ifaces)}")
    else:
        lines.append("  (sysfs USB directory not present)")

    lines.append("")
    lines.append("── Network Interfaces ──")
    net_root = Path("/sys/class/net")
    if net_root.is_dir():
        for iface in safe_iterdir(net_root):
            n = iface.name
            if n in ("lo", "dummy0", "sit0", "ip6tnl0", "ip_vti0", "ip6_vti0"):
                continue
            state = read_text(iface / "operstate", "?")
            drv = os.path.basename(os.path.realpath(iface / "device/driver")) if (iface / "device/driver").is_symlink() else ""
            tag = " [WIFI]" if (iface / "wireless").exists() else ""
            lines.append(f"  {n:<10} {state:<7} drv={drv or '-'}{tag}")

    lines.append("")
    lines.append("── ACM Serial (/dev/ttyACM*) ──")
    acms = sorted(str(p) for p in Path("/dev").glob("ttyACM*"))
    lines.extend([f"  [OK] {a}" for a in acms] if acms else ["  (none connected)"])

    lines.append("")
    lines.append("── Gamepads (/dev/input/js*) ──")
    jss = sorted(str(p) for p in Path("/dev/input").glob("js*"))
    lines.extend([f"  [OK] {j}" for j in jss] if jss else ["  (none connected)"])

    if unbound:
        lines.append("")
        lines.append("── Unbound USB Interfaces ──")
        for u in sorted(set(unbound)):
            lines.append(f"  [WARN] No driver: {u}")

    _, dmsg, _ = run_cmd(["dmesg"], timeout=10)
    fw_lines = [
        ln for ln in dmsg.splitlines()
        if any(k in ln.lower() for k in ("direct-loading", "failed to load firmware", "firmware:"))
    ][-10:]
    if fw_lines:
        lines.append("")
        lines.append("── Firmware Messages (dmesg) ──")
        for fw in fw_lines:
            low = fw.lower()
            is_err = any(k in low for k in ("failed", "error", "missing", "not found", "cannot"))
            tag = "[WARN]" if is_err else "[OK]  "
            lines.append(f"  {tag} {fw}")
    return lines


def _diag_color(ui: TUI, ln: str) -> int:
    if "[WARN]" in ln or "[MOD]" in ln or "NONE" in ln:
        return ui.cp(4)
    if "[OFF]" in ln or "[ERR]" in ln or "[NO]" in ln:
        return ui.cp(5)
    if "[ON" in ln or "[OK]" in ln or "[WIFI]" in ln:
        return ui.cp(3)
    if ln.startswith("──"):
        return ui.cp(2) | curses.A_BOLD
    return 0


def show_kernel_features(ui: TUI) -> None:
    cfg, err = parse_kernel_config()
    lines = build_kernel_feature_lines(cfg, err)
    act = ui.show_text(
        "Kernel Features",
        lines,
        lambda ln: _diag_color(ui, ln),
        extra_buttons=[("search", "Search")] if not err else None,
    )
    if act == "search":
        search_kernel_config(ui, cfg)


def search_kernel_config(ui: TUI, cfg: Optional[dict[str, str]] = None) -> None:
    if cfg is None:
        cfg, err = parse_kernel_config()
        if err:
            ui.message("Config Error", f"[ERR] {err}", "err")
            return
    query = ""
    while True:
        query = ui.prompt("Search /proc/config.gz", "Substring (e.g. exfat, usb_net, bbr):", query)
        if not query:
            return
        q = query.strip().lower()
        matches = sorted((k, v) for k, v in cfg.items() if q in k.lower())
        if not matches:
            lines = [f"[WARN] No config keys matched '{query}'."]
        else:
            shown = matches[:400]
            lines = [f"── {len(matches)} match(es) for '{query}' ──", ""]
            for k, v in shown:
                tag = "ON " if v == "y" else "MOD" if v == "m" else "OFF"
                lines.append(f"  [{tag}] {k}={v}")
            if len(matches) > len(shown):
                lines.append(f"\n... truncated to {len(shown)} entries; refine your query.")
        act = ui.show_text(
            f"Config Search: {query}",
            lines,
            lambda ln: _diag_color(ui, ln),
            extra_buttons=[("search", "Search")],
        )
        if act != "search":
            return


def build_diag_report() -> str:
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cfg, err = parse_kernel_config()
    sections = [
        f"Hyperion Diagnostics Report — {ts}",
        "=" * 48,
        "",
        *build_kernel_feature_lines(cfg, err),
        "",
        "── Shared State (/data/adb/hyperion-ctl/state.json) ──",
        f"  automount : {'ON' if read_automount_enabled() else 'OFF'}",
        f"  saf_roots : {', '.join(read_saf_roots()) or '(none)'}",
        "",
        "── External & Network Mounts ──",
    ]
    ext_mounts = [
        f"  {tgt} <- {src} [{fs}] ({opts})"
        for src, tgt, fs, opts in get_mounts()
        if tgt.startswith("/mnt/") or tgt.startswith("/storage/") or fs in NETWORK_FS
    ]
    sections.extend(ext_mounts or ["  (none)"])
    sections += ["", *build_hardware_diag_lines(), ""]
    return "\n".join(sections)


def export_diag_report(ui: TUI) -> None:
    try:
        DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
        fname = f"hyperion-diag-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
        out_path = DOWNLOAD_DIR / fname
        report = build_diag_report()
        out_path.write_text(report, encoding="utf-8")
        ui.message(
            "Report Exported",
            f"[OK] Saved diagnostics report:\n  {out_path}\n  Size: {human_size(out_path.stat().st_size)}",
            "ok",
        )
    except Exception as exc:
        ui.message("Export Failed", f"[ERR] {exc}", "err")


def show_hardware_diag(ui: TUI) -> None:
    lines = build_hardware_diag_lines()
    ui.show_text("Hardware Diagnostics", lines, lambda ln: _diag_color(ui, ln))


def menu_diagnostics(ui: TUI) -> None:
    while True:
        sel = ui.menu(
            "Diagnostics",
            [
                ("features", "Hyperion kernel features (/proc/config.gz)"),
                ("search", "Search /proc/config.gz keys"),
                ("hw", "Scan USB / Net / ACM / Gamepads"),
                ("export", "Export report to /sdcard/Download/"),
            ],
            allow_refresh=False,
        )
        if sel is None:
            return
        if sel == "features":
            show_kernel_features(ui)
        elif sel == "search":
            search_kernel_config(ui)
        elif sel == "hw":
            show_hardware_diag(ui)
        elif sel == "export":
            export_diag_report(ui)


# --------------------------------------------------------------------------
# Menu 4: Quick sysctl view & presets
# --------------------------------------------------------------------------

def apply_sysctl_map(ui: TUI, label: str, values: dict[str, str]) -> None:
    preview = "\n".join(f"  {Path(p).name}: {read_text(Path(p), '?')} -> {v}" for p, v in values.items())
    if not ui.confirm(f"Apply Preset: {label}", preview):
        return
    errs = []
    for p, v in values.items():
        ok, err = write_text(Path(p), v)
        if not ok:
            errs.append(f"{p}: {err}")
    if errs:
        ui.message("Sysctl Partial Failure", "\n".join(errs), "err")
    else:
        ui.message("Sysctl Applied", f"Applied '{label}'.\n\n(Runtime only — resets on reboot.)", "ok")


def menu_sysctl(ui: TUI) -> None:
    while True:
        items: list[tuple[str, str]] = []
        sub_parts = []
        for name, path, _desc in SYSCTL_KEYS:
            cur = read_text(Path(path), "n/a")
            sub_parts.append(f"{name.split('.')[-1]}={cur}")
        for i, (label, desc, _vals) in enumerate(SYSCTL_PRESETS):
            items.append((f"preset:{i}", f"Preset: {label} ({desc})"))
        items.append(("sep", "── Edit Individual Parameter ──"))
        for i, (name, path, desc) in enumerate(SYSCTL_KEYS):
            items.append((f"key:{i}", f"{name} = {read_text(Path(path), 'n/a')}  — {desc}"))

        sel = ui.menu("Quick Sysctl View & Presets", items, subtitle=" | ".join(sub_parts))
        if sel is None:
            return
        if sel == "__REFRESH__":
            continue
        if sel.startswith("preset:"):
            label, _desc, vals = SYSCTL_PRESETS[int(sel.split(":")[1])]
            apply_sysctl_map(ui, label, vals)
        elif sel.startswith("key:"):
            name, path, desc = SYSCTL_KEYS[int(sel.split(":")[1])]
            if name == "net.ipv4.tcp_congestion_control":
                avail = read_text(Path("/proc/sys/net/ipv4/tcp_available_congestion_control")).split()
                if not avail:
                    ui.message("Unavailable", "tcp_available_congestion_control not readable.", "err")
                    continue
                pick = ui.menu("Select TCP Congestion Algorithm", [(a, a) for a in avail])
                if pick and pick != "__REFRESH__":
                    ok, err = write_text(Path(path), pick)
                    ui.message("TCP Algo", f"Set to {pick}" if ok else err, "ok" if ok else "err")
            else:
                cur = read_text(Path(path), "")
                val = ui.prompt(name, f"{desc}\nCurrent value: {cur}", cur)
                if val is not None and val != "":
                    if not val.isdigit():
                        ui.message("Invalid Value", "Please enter a non-negative integer.", "err")
                        continue
                    ok, err = write_text(Path(path), val)
                    ui.message(name, f"Set to {val}" if ok else err, "ok" if ok else "err")


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main_loop(stdscr: curses.window) -> None:
    ui = TUI(stdscr)
    _, uname, _ = run_cmd(["uname", "-r"])
    while True:
        sel = ui.menu(
            "Main Menu",
            [
                ("drives", "1. Drives, SAF & Auto-Mount"),
                ("hid", "2. USB HID Gadget (configfs)"),
                ("diag", "3. Diagnostics, Search & Export"),
                ("sysctl", "4. Quick Sysctl View & Presets"),
            ],
            subtitle=f"Kernel: {uname or 'unknown'} │ root",
            is_root_menu=True,
            allow_refresh=False,
        )
        if sel is None:
            return
        if sel == "drives":
            menu_drives(ui)
        elif sel == "hid":
            menu_hid(ui)
        elif sel == "diag":
            menu_diagnostics(ui)
        elif sel == "sysctl":
            menu_sysctl(ui)


def main() -> int:
    if os.geteuid() != 0:
        script = os.path.abspath(__file__)
        print("Error: hyperion_ctl.py requires root privileges.", file=sys.stderr)
        print(f'Run in Termux with:\n  su -c "python3 {script}"', file=sys.stderr)
        return 1
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Error: hyperion_ctl.py must be run in an interactive terminal.", file=sys.stderr)
        return 1
    try:
        curses.wrapper(main_loop)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
