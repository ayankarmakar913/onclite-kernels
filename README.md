# Hyperion Kernel — Redmi 7 / Y3 (`onclite` / `onc`)

Flashable custom **Linux 4.9** kernels for Xiaomi **Redmi 7 / Y3 (`onclite` / `onc`, Qualcomm SDM632)** compiled with **AOSP Clang**.

- **Downloads:** [Releases Page](https://github.com/ayankarmakar913/onclite-kernels/releases) *(latest builds, changelogs, SHA-256 checksums, and BakaSU manager APK)*
- **Hyperion Source (GPL-2.0):** [ayankarmakar913/hyperion_kernel_xiaomi_onclite](https://github.com/ayankarmakar913/hyperion_kernel_xiaomi_onclite)
- **Build Workflows:** [ayankarmakar913/onclite-oc](https://github.com/ayankarmakar913/onclite-oc)

## Kernel Variants

| Kernel | Android Version | Branch / Base |
| :--- | :--- | :--- |
| **Hyperion Android 17 Kernel** | Android 17 | `lineage-24.0` (Hadad) |
| **Hyperion Kernel** | Android 14–16 | `lineage-23.2` (Hadad) |
| **Hyperion Android 13 Kernel** | Android 13 | `lineage-20` (LineageOS) |

## Features

- **Root & Stealth:** BakaSU + SuSFS 4.9 + NoMount
- **Containers:** DroidSpaces (`namespaces`, `cgroups`, `overlayfs`, `netfilter`, `SYSVIPC`, `MEMCG`)
- **CPU & Scheduler:** `schedutil` default + `interactive` governor, `CONFIG_WQ_POWER_EFFICIENT_DEFAULT=y`, `CONFIG_CPU_BOOST=y`
- **Memory & VM:** `vm_swappiness=100`, `sysctl_vfs_cache_pressure=80`, RAM-based `extra_free_kbytes` (4 / 8 / 12 MB), zRAM (`lz4` default, `zstd`)
- **GPU & Display:** Adreno Idler, tuned `msm_adreno_tz` thresholds, KCAL display color control, Backlight Dimmer (default off)
- **Audio & Power:** Sound Control (`sdm660_cdc`), Boeffla Wakelock Blocker
- **Networking & Filesystems:** TCP `BBR` / `Westwood` / `HTCP`, `MAC80211` / `CFG80211`, `F2FS`, `NTFS` RW, `ISO9660`, `UDF`, `SquashFS`, `HFS` / `HFS+`, `BTRFS` (`exFAT` & `WireGuard` on `lineage-23.2` and `lineage-24.0`)
- **USB & Input:** USB HID gadget (`configfs`), ACM, RNDIS/MBIM/QMI/Ethernet adapters, `xpad`, `joydev`
- **Overhead Trim:** Debug symbols and profiling overhead disabled (`DEBUG_INFO`, `SCHEDSTATS`, `IPC_LOGGING`, `CPU_FREQ_STAT_DETAILS`, `PRINTK_TIME`, `SCHED_DEBUG`)

## Overclock Profiles

CPU is kept at **stock `1.8048 GHz` (no CPU overclock)** on both clusters across all 4 profiles (SDM632 clusters are hardware-clamped at `1804.8 MHz`). GPU overclocking targets Adreno 506 (stock `725 MHz`, corner `7`):

| Profile | CPU (`cpu0–7`) | GPU (Adreno 506) | `GPLL3` Rate | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `safe` | `1.8048 GHz` (stock) | `800 MHz` (+10.3%) | `1.60 GHz` | Recommended safe daily OC |
| `high` | `1.8048 GHz` (stock) | `825 MHz` (+13.8%) | `1.65 GHz` | Recommended max daily OC |
| `max` | `1.8048 GHz` (stock) | `840 MHz` (+15.9%) | `1.68 GHz` | Thermal / silicon-lottery sensitive |
| `ultra` | `1.8048 GHz` (stock) | `850 MHz` (+17.2%) | `1.70 GHz` | Experimental / golden-chip only |

## Installation

1. **Back up your current `boot.img`** in recovery (TWRP / OrangeFox) before flashing.
2. Download the `.zip` matching your ROM's Android version from the [Releases page](https://github.com/ayankarmakar913/onclite-kernels/releases) (start with `safe`).
3. Flash the `.zip` in recovery and reboot to system.
4. Install the matching **BakaSU manager APK** from the Releases page.

## Termux TUI — Kernel Controls (`hyperion_ctl.py`)

A lightweight root-only Python 3 (`curses`) TUI for managing drives/filesystems (bypassing `vold`), LUKS2 encrypted drives, SAF directories, USB HID gadget (`configfs`), kernel diagnostics, and quick `sysctl` tuning.

*(Now maintained alongside **Hyperion Manager** and **Hyperion AutoMount** in [ayankarmakar913/hyperion-manager](https://github.com/ayankarmakar913/hyperion-manager).)*

### Install (run as normal non-root Termux user)

```bash
curl -fsSL https://raw.githubusercontent.com/ayankarmakar913/hyperion-manager/main/tui/install-tui.sh | bash
```

Optional filesystem / LUKS helper packages (run as normal non-root Termux user):

```bash
pkg install ntfs-3g exfatprogs dosfstools e2fsprogs util-linux cifs-utils cryptsetup
```

### Usage

```bash
hyperion-ctl
```

or run directly:

```bash
su -c "python3 ~/hyperion-ctl/hyperion_ctl.py"
```

### Uninstall

```bash
rm -rf ~/hyperion-ctl "$PREFIX/bin/hyperion-ctl"
sed -i '/# Hyperion Kernel Termux TUI/d; /alias hyperion-ctl=/d' ~/.bashrc
```

## Notes & Disclaimer

- Always keep a stock `boot.img` backup in case of bootloop.
- Match the kernel variant to your ROM's Android version.
- Overclock stability and thermals vary per unit — test `safe` before `high`, `max`, or `ultra`.
- Flash at your own risk.

## Credits (GPL-2.0)

- **Hadad** for `lineage-23.2` and `lineage-24.0` kernel sources
- **LineageOS** for `lineage-20` kernel source
- **Baka-SU team** for BakaSU
- **JackA1ltman** for SuSFS 4.9 patches
- **maxsteeel** for NoMount
- **osm0sis** for AnyKernel3
