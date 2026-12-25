# Hyperion & Vortex Kernels — Redmi 7 / Y3 (`onclite` / `onc`)

Flashable custom **Linux 4.9** kernels for Xiaomi **Redmi 7 / Y3 (`onclite` / `onc`, SDM632)** built with **AOSP Clang `r563880c`**.

> Build workflows and patch scripts live in [ayankarmakar913/onclite-oc](https://github.com/ayankarmakar913/onclite-oc). This repository hosts releases and download instructions only.

## Downloads

Download the latest files from the **[Releases page (v2.0.0)](https://github.com/ayankarmakar913/onclite-kernels/releases/tag/v2.0.0)**.

### Kernel Variants

| Kernel | Android Version | Base Source | Files |
| --- | --- | --- | --- |
| **Hyperion Android 17 Kernel** | Android 17 | LineageOS 24.0 (`hadad`, Linux `4.9.337`) | `hyperion-android17-{safe,high,max}.zip` |
| **Hyperion Kernel** | Android 14–16 | LineageOS 23.2 (`hadad`, Linux `4.9.337`) | `hyperion-kernel-{safe,high,max}.zip` |
| **Hyperion Android 13 Kernel** | Android 13 | LineageOS 20 (Linux `4.9.337`) | `hyperion-android13-{safe,high,max}.zip` |
| **Vortex Kernel** | Android 14–16 | Waffle (`sixteen-qpr2`) | `vortex-kernel-{safe,high,max}.zip` |

### Overclock Profiles

| Profile | CPU Max | GPU Max | Notes |
| --- | --- | --- | --- |
| `safe` | 2.016 GHz | 725 MHz | Recommended starting point / daily driver |
| `high` | 2.208 GHz | 800 MHz | Higher clocks; monitor thermals & stability |
| `max` | 2.208 GHz @1.10V | 825 MHz | Highest OC; depends on silicon quality |

### Manager App

- Download **`BakaSU_v1.0.0_35341-arm64-v8a-release.apk`** from the same [v2.0.0 release](https://github.com/ayankarmakar913/onclite-kernels/releases/tag/v2.0.0).
- Upstream: [Baka-SU/BakaSU](https://github.com/Baka-SU/BakaSU/releases/tag/v1.0.0) (stable `v1.0.0`).

## What's New in `v2.0.0` (24/12/2026)

- Upgraded **BakaSU** to stable release **`v1.0.0`** (`5a0e8dd6`) across all kernels
- Updated **SuSFS 4.9** patches (`JackA1ltman/NonGKI_Kernel_Build_2nd` @ `9cf4a5cf`, `v2.4.0`)
- Added **Hyperion Android 17 Kernel** (`lineage-24.0` / `hadad` source)
- **DroidSpaces** container support (namespaces, cgroups, netfilter, overlayfs, SYSVIPC)
- **CPU & GPU overclocking** (`safe`, `high`, `max`)
- **AnyKernel3** flashable zip (auto-detects and flashes the `boot` partition)

## Direct Download Links (`v2.0.0`)

- **Hyperion Android 17 Kernel (Android 17)**
  - [hyperion-android17-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-android17-safe.zip)
  - [hyperion-android17-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-android17-high.zip)
  - [hyperion-android17-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-android17-max.zip)
- **Hyperion Kernel (Android 14–16)**
  - [hyperion-kernel-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-kernel-safe.zip)
  - [hyperion-kernel-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-kernel-high.zip)
  - [hyperion-kernel-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-kernel-max.zip)
- **Hyperion Android 13 Kernel (Android 13)**
  - [hyperion-android13-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-android13-safe.zip)
  - [hyperion-android13-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-android13-high.zip)
  - [hyperion-android13-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/hyperion-android13-max.zip)
- **Vortex Kernel (Waffle base)**
  - [vortex-kernel-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/vortex-kernel-safe.zip)
  - [vortex-kernel-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/vortex-kernel-high.zip)
  - [vortex-kernel-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/vortex-kernel-max.zip)
- **Manager APK**
  - [BakaSU_v1.0.0_35341-arm64-v8a-release.apk](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v2.0.0/BakaSU_v1.0.0_35341-arm64-v8a-release.apk)

## Installation

1. **Back up your current `boot.img`** in recovery (TWRP / OrangeFox) before flashing.
2. Download the `.zip` matching your ROM's Android version (start with `safe`).
3. Boot into recovery and flash the `.zip`.
4. Reboot to system.
5. Install `BakaSU_v1.0.0_35341-arm64-v8a-release.apk`.

## SHA-256 Checksums (`v2.0.0`)

```text
ef4eb94fe1fa983dde9bfa38e472177e73b53b5e26ad61f56f453ef598555260  hyperion-android17-safe.zip
f7ebf4198033edc74a66b10966eb93a41d76ccfc04c421e7286c40a8493cba30  hyperion-android17-high.zip
a01424870d255ede71d45f9733cfc1e67748ba55ecd2e81fd8a926dc1bbaf49f  hyperion-android17-max.zip
a49bf533883caa6ff9342b36f36ac1650df30a3cb09c80249e2fd66b1bd2f632  hyperion-kernel-safe.zip
f755d8c173b8baecfaaf4306f7eb6ed9e9ec2b9515f7b6f3f535778d49424ecf  hyperion-kernel-high.zip
b535eabac9e6a88543415fc49b0747ea45bb577cb1b6801d11ae05a776b117dd  hyperion-kernel-max.zip
50cdffd02adfe69ded0ee98fd639d11e4e3dda59069b95c9c602c0e06475ae39  hyperion-android13-safe.zip
10b18dbd737d2b9c694c05a5b617b4f9b7f4ccbdf41b96f4a7034f4bc2e8e90c  hyperion-android13-high.zip
8e8f0a0fb3d393e86b7a4497e57eb440aed4e475ddadfb49fc389b1e1394fb11  hyperion-android13-max.zip
31362785f13687d2af914a786498449ba415296bfe3d6a1fc369e4a2a3955083  vortex-kernel-safe.zip
32d813b5a1358111f8a288086545c1e3b50a0409cccfe45443ed19994442b7d3  vortex-kernel-high.zip
af59612b13475d0e9c9af604716c6ca62f961a420ed866dee95365a0388005da  vortex-kernel-max.zip
5c6bcda2f965bdefbdbb80ed4e9ebe0999c8619985beef4aee1c37bc4932a8da  BakaSU_v1.0.0_35341-arm64-v8a-release.apk
```

## Vortex Termux TUI

A lightweight, root-only Python 3 (`curses`) TUI (`vortex_ctl.py`) for Vortex Kernel features not covered by Android Settings or standard kernel managers:

- **Drives & Filesystems (bypass `vold`):** auto-detect SD/OTG devices (internal `mmcblk0*` blocked for safety), mount / unmount / format (`exFAT`, `NTFS`, `BTRFS`, `HFS`/`HFS+`, `ISO9660`, `UDF`, `ext4`, `vfat`), `CIFS`/`SMB` & `NFS` shares, and helper package check
- **USB HID Gadget (`configfs`):** enable / disable virtual keyboard (`hid.usb0`) & mouse (`hid.usb1`)
- **Kernel Feature & Hardware Diagnostics:** inspect `/proc/config.gz`, live sysfs nodes, USB/Ethernet/ACM/Wi-Fi/gamepad devices, and `dmesg` firmware messages
- **Quick `sysctl` View & Presets:** `swappiness`, `vfs_cache_pressure`, `extra_free_kbytes`, and TCP congestion control

### Auto-Install (Termux)

Run as your normal (non-root) Termux user:

```bash
curl -fsSL https://raw.githubusercontent.com/ayankarmakar913/onclite-kernels/main/install-tui.sh | bash
```

This downloads [`vortex_ctl.py`](https://raw.githubusercontent.com/ayankarmakar913/onclite-kernels/main/vortex_ctl.py) to `~/vortex-ctl/vortex_ctl.py`, verifies `python3` is available, adds a `vortex-ctl` command (launcher in `$PREFIX/bin`, or alias in `~/.bashrc`), and checks for optional filesystem helpers.

### Run

```bash
vortex-ctl
```

or directly:

```bash
su -c "python3 ~/vortex-ctl/vortex_ctl.py"
```

> If you need extra mount/format tools (such as `ntfs-3g`, `exfatprogs`, or `cifs-utils`), install them as your regular **non-root** Termux user:
> `pkg install ntfs-3g exfatprogs dosfstools e2fsprogs util-linux cifs-utils`

## Notes & Disclaimer

- Always keep a stock `boot.img` backup in case of bootloop.
- Match the kernel variant to your ROM's Android version (13 vs 14–16 vs 17).
- Overclock stability and thermals vary per device — test `safe` before `high` or `max`.
- Flash at your own risk.

## Credits

- **Hadad** for `lineage-23.2` and `lineage-24.0` kernel sources
- **LineageOS** for `lineage-20` kernel source
- **aosp-onclite** for Waffle kernel source
- **Baka-SU** team for BakaSU
- **JackA1ltman** for SuSFS 4.9 patches (`NonGKI_Kernel_Build_2nd`)
- **osm0sis** for AnyKernel3
