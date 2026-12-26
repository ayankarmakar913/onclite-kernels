# Hyperion Kernel — Redmi 7 / Y3 (`onclite` / `onc`)

Flashable custom **Linux 4.9.337** kernels for Xiaomi **Redmi 7 / Y3 (`onclite` / `onc`, SDM632)** built with **AOSP Clang `r563880c`**.

> - **Kernel Source (GPL-2.0):** [ayankarmakar913/hyperion_kernel_xiaomi_onclite](https://github.com/ayankarmakar913/hyperion_kernel_xiaomi_onclite) (`lineage-23.2`, `lineage-24.0`, `lineage-20`)
> - **Build Workflows & Patch Scripts:** [ayankarmakar913/onclite-oc](https://github.com/ayankarmakar913/onclite-oc)

## Downloads

Download the latest release from the **[Releases page (v3.0.0)](https://github.com/ayankarmakar913/onclite-kernels/releases/tag/v3.0.0)**.

### Kernel Variants

| Kernel | Android Version | Base Source | Files |
| --- | --- | --- | --- |
| **Hyperion Android 17 Kernel** | Android 17 | Hadad `lineage-24.0` (`onc-perf_defconfig`) | `hyperion-android17-{safe,high,max,ultra}.zip` |
| **Hyperion Kernel** | Android 14–16 | Hadad `lineage-23.2` (`onc-perf_defconfig`) | `hyperion-kernel-{safe,high,max,ultra}.zip` |
| **Hyperion Android 13 Kernel** | Android 13 | LineageOS `lineage-20` (`onclite-perf_defconfig`) | `hyperion-android13-{safe,high,max,ultra}.zip` |

### Per-Branch Feature Table

| Feature / Stack | `lineage-23.2` (Android 14–16) | `lineage-24.0` (Android 17) | `lineage-20` (Android 13) |
| :--- | :---: | :---: | :---: |
| BakaSU `v1.0.0` + SuSFS 4.9 `v2.4.0` | Yes | Yes | Yes |
| DroidSpaces (`namespaces`, `cgroups`, `overlayfs`, `netfilter`, `SYSVIPC`, `MEMCG`) | Yes | Yes | Yes |
| NoMount | Yes | Yes | Yes |
| 4-Profile OC + EAS/devfreq/CPR (`safe`/`high`/`max`/`ultra`) | Yes | Yes | Yes |
| `schedutil` default + `interactive` governor | Yes | Yes | Yes |
| VM defaults (`swappiness=100`, `vfs_cache_pressure=80`, `extra_free_kbytes` 4/8/12 MB) | Yes | Yes | Yes |
| zRAM (`lz4` default, `zstd`), `BBR`/`Westwood`/`HTCP` | Yes | Yes | Yes |
| Tier 3 (Boeffla Wakelock Blocker, Adreno Idler, KCAL, Sound Control) | Yes | Yes | Yes |
| Performance Batch (`WQ_POWER_EFFICIENT_DEFAULT`, `msm_adreno_tz` tuning, Backlight Dimmer) | Yes | Yes | Yes |
| Extra FS (`F2FS`, `NTFS` RW, `ISO9660`, `UDF`, `SquashFS`, `HFS`/`HFS+`, `BTRFS`) | Yes | Yes | Yes |
| `EXFAT_FS` & `WIREGUARD` | Yes | Yes | No (not in `lineage-20` tree) |
| Debug trim (`DEBUG_INFO`, `SCHEDSTATS`, `IPC_LOGGING`, `CPU_FREQ_STAT_DETAILS`, `PRINTK_TIME`, `SCHED_DEBUG`) | Yes | Yes | Yes |
| Simple LMK | Skipped* | Skipped* | Skipped* |

> *`Simple LMK` (`kerneltoast/simple_lmk` `linux-4.9`) requires `!MEMCG && !PSI`, which conflicts with **DroidSpaces** (`CONFIG_MEMCG=y`) and Android 13–17 `lmkd` (`PSI`).
> `CONFIG_FTRACE` & `CONFIG_PROFILING` remain enabled because disabling them breaks `drivers/cpufreq/cpufreq_interactive.c` (`struct irq_work`).

### Overclock Profiles

| Profile | Little (`cpu0–3`) | Big (`cpu4–7`) | GPU (Adreno 506) | Voltage Ceilings |
| :--- | :--- | :--- | :--- | :--- |
| `safe` | `1.8048 GHz` (stock) | `2.016 GHz` | `725 MHz` (stock) | Stock (`750 mV` GPU) |
| `high` | `1.8048 GHz` (stock) | `2.208 GHz` | `800 MHz` | `1.065 V` big / stock little / `750 mV` GPU |
| `max` | `2.016 GHz` | `2.208 GHz` | `825 MHz` | `1.10 V` big / stock little / `800 mV` GPU |
| `ultra` | `2.208 GHz` | `2.208 GHz` | `825 MHz` | `1.10 V` both clusters / `800 mV` GPU |

### Manager App

- Download **`BakaSU_v1.0.0_35341-arm64-v8a-release.apk`** from the [v3.0.0 release](https://github.com/ayankarmakar913/onclite-kernels/releases/tag/v3.0.0).
- Upstream: [Baka-SU/BakaSU](https://github.com/Baka-SU/BakaSU/releases/tag/v1.0.0).

## Changelog — `v3.0.0` (26/12/2026)

- **BakaSU `v1.0.0` & SuSFS 4.9 `v2.4.0`** across all 3 branches
- **Full Hyperion feature parity** across `lineage-23.2` (Android 14–16), `lineage-24.0` (Android 17), and `lineage-20` (Android 13):
  - **NoMount** (`maxsteeel/nomount`)
  - **DroidSpaces** container support (namespaces, cgroups, overlayfs, netfilter, SYSVIPC, MEMCG)
  - **Tier 3 controls:** Boeffla Wakelock Blocker, Adreno Idler (`DEVFREQ_GOV_QCOM_ADRENO_TZ`), KCAL display color control, Sound Control (`sdm660_cdc`)
  - **Performance Batch:** `CONFIG_WQ_POWER_EFFICIENT_DEFAULT=y`, `msm_adreno_tz` ramp/idle tuning (`FLOOR=3000`, `MIN_BUSY=500`, `CEILING=40000`), Backlight Dimmer (`backlight_dimmer` / `backlight_min`, default off)
  - **CPU & VM tuning:** `schedutil` default + `interactive` governor, `vm_swappiness=100`, `sysctl_vfs_cache_pressure=80`, RAM-based `extra_free_kbytes` (4/8/12 MB), zRAM (`lz4` default, `zstd`), TCP `BBR`/`Westwood`/`HTCP`
  - **Filesystems & USB/Net:** `F2FS`, `NTFS` RW, `ISO9660`, `UDF`, `SquashFS`, `HFS`/`HFS+`, `BTRFS`, `MAC80211`/`CFG80211`, USB HID gadget, ACM, RNDIS/MBIM/QMI/Ethernet adapters, `xpad`/`joydev` (`EXFAT_FS` & `WIREGUARD` on `lineage-23.2` and `lineage-24.0`)
  - **Debug trim:** disabled `CONFIG_DEBUG_INFO`, `CONFIG_SCHEDSTATS`, `CONFIG_IPC_LOGGING`, `CONFIG_CPU_FREQ_STAT_DETAILS`, `CONFIG_PRINTK_TIME`, and `CONFIG_SCHED_DEBUG`
- **4-Profile Overclock (`safe`, `high`, `max`, `ultra`):** fixed `2016 MHz` speed-bin 6 cap (`clock-cpu-sdm632.c` PLL limits, `1996200 → 1996800`, extended EAS/devfreq/CPR tables)
- **Standalone GPL-2.0 source mirror:** [ayankarmakar913/hyperion_kernel_xiaomi_onclite](https://github.com/ayankarmakar913/hyperion_kernel_xiaomi_onclite)

## Direct Download Links (`v3.0.0`)

- **Hyperion Android 17 Kernel (`lineage-24.0`, Android 17)**
  - [hyperion-android17-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-android17-safe.zip)
  - [hyperion-android17-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-android17-high.zip)
  - [hyperion-android17-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-android17-max.zip)
  - [hyperion-android17-ultra.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-android17-ultra.zip)
- **Hyperion Kernel (`lineage-23.2`, Android 14–16)**
  - [hyperion-kernel-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-kernel-safe.zip)
  - [hyperion-kernel-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-kernel-high.zip)
  - [hyperion-kernel-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-kernel-max.zip)
  - [hyperion-kernel-ultra.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-kernel-ultra.zip)
- **Hyperion Android 13 Kernel (`lineage-20`, Android 13)**
  - [hyperion-android13-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-android13-safe.zip)
  - [hyperion-android13-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-android13-high.zip)
  - [hyperion-android13-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-android13-max.zip)
  - [hyperion-android13-ultra.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/hyperion-android13-ultra.zip)
- **Manager APK**
  - [BakaSU_v1.0.0_35341-arm64-v8a-release.apk](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v3.0.0/BakaSU_v1.0.0_35341-arm64-v8a-release.apk)

## Installation

1. **Back up your current `boot.img`** in recovery (TWRP / OrangeFox) before flashing.
2. Download the `.zip` matching your ROM's Android version (start with `safe`).
3. Boot into recovery and flash the `.zip`.
4. Reboot to system.
5. Install `BakaSU_v1.0.0_35341-arm64-v8a-release.apk`.

## SHA-256 Checksums (`v3.0.0`)

```text
0e1dce6da639d0cd5e5f9e48174e521e698b9270d837b3dda9499b028d259eb1  hyperion-kernel-safe.zip
aeae00c138c7443446cc90c2dd827f8a6ce21c3cbfb5788d641fbd46b54e68d3  hyperion-kernel-high.zip
56f33adf750e3094cff8134b7185c22ed08a9977c30c4a6a1e1b9951b49e9317  hyperion-kernel-max.zip
d2450d8e1fc4f068efb23b217955f12066acc26d561fa90b8c9f34bd497417fb  hyperion-kernel-ultra.zip
821d9b5cfe3b19ca16e7c3b3483834690a7a45822d7f750080000aeb1c48f9b6  hyperion-android17-safe.zip
d202f8fca5497b3b75778eded1a3daca747d8f319e4e6d5d37cf6780734731b9  hyperion-android17-high.zip
a866977ed929014be800b264f82dcd08c0f13207b291e5f39049a2c08aeffb08  hyperion-android17-max.zip
c303130ee90dfaa7c910ceac130203b912d024f7de54230b10b6e7195582cdc2  hyperion-android17-ultra.zip
1f0adcd2cf4f09959461f6e7d5e7646cbbcdd085660cc141d2981fa84fe70562  hyperion-android13-safe.zip
d571f45fc79f3c8a99fa7d9b7798df467d9b66aece8c26241841b04c520b53d1  hyperion-android13-high.zip
c36c45ddb6f7afd4c827a7c1648be5903c9194c02d64d235d80536046959fcce  hyperion-android13-max.zip
d4f99744e81cdb30d8d3fc1723f5edaf408bfe26aaac2f3dbb42c4d9b26849f0  hyperion-android13-ultra.zip
5c6bcda2f965bdefbdbb80ed4e9ebe0999c8619985beef4aee1c37bc4932a8da  BakaSU_v1.0.0_35341-arm64-v8a-release.apk
```

## Notes & Disclaimer

- Always keep a stock `boot.img` backup in case of bootloop.
- Match the kernel variant to your ROM's Android version (`lineage-20` = 13, `lineage-23.2` = 14–16, `lineage-24.0` = 17).
- `Simple LMK` was intentionally skipped across all 3 branches because it requires `!MEMCG && !PSI`, conflicting with DroidSpaces and `lmkd`.
- `EXFAT_FS` and `WIREGUARD` are absent in the `lineage-20` upstream tree.
- `IOSCHED_BFQ` does not exist in Linux 4.9 (`noop`, `deadline`, and `cfq` are included).
- Overclock stability and thermals vary per unit — test `safe` before `high`, `max`, or `ultra`.
- Flash at your own risk.

## Credits (GPL-2.0)

- **Hadad** for upstream kernel sources (`lineage-23.2`, `lineage-24.0`)
- **LineageOS** for Android 13 kernel source (`lineage-20`)
- **Baka-SU team** for BakaSU `v1.0.0`
- **JackA1ltman** for SuSFS 4.9 `v2.4.0`
- **maxsteeel** for NoMount
- **@yureixen**, **@hema00166**, **@Hilol728** for helping & testing
- **osm0sis** for AnyKernel3

## Vortex Kernel (`vortex-v3.0.0`)

Download from the **[Vortex Kernel v3.0.0 release](https://github.com/ayankarmakar913/onclite-kernels/releases/tag/vortex-v3.0.0)**:
- [vortex-kernel-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/vortex-v3.0.0/vortex-kernel-safe.zip)
- [vortex-kernel-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/vortex-v3.0.0/vortex-kernel-high.zip)
- [vortex-kernel-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/vortex-v3.0.0/vortex-kernel-max.zip)
- [vortex-kernel-ultra.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/vortex-v3.0.0/vortex-kernel-ultra.zip)

```text
f83e10579d1544fa364184eec8c3db9d7821030e052e0961d5e3b5ac840e1709  vortex-kernel-safe.zip
f0bbba801f03ad234b4859af15a6d2948147ff88264af50b11ad48d41f65e091  vortex-kernel-high.zip
9b66dd4c091cb6cf0b219ef5fb0e598d2905931085c210e106f3de600babb3af  vortex-kernel-max.zip
4c70f716e6228e3d1b87de81a9d0ea34a9eca29dc05b5b3974b9da4eff8391ae  vortex-kernel-ultra.zip
```

## Termux TUI — Kernel Controls (`vortex_ctl.py`)

A lightweight root-only Python 3 (`curses`) TUI for managing drives/filesystems, USB HID gadget, kernel diagnostics, and quick `sysctl` tuning.

### Install (run as normal non-root Termux user)

```bash
curl -fsSL https://raw.githubusercontent.com/ayankarmakar913/onclite-kernels/main/install-tui.sh | bash
```

Optional filesystem helper packages (run as normal non-root Termux user):

```bash
pkg install ntfs-3g exfatprogs dosfstools e2fsprogs util-linux cifs-utils
```

### Usage

```bash
vortex-ctl
```

or run directly:

```bash
su -c "python3 ~/vortex-ctl/vortex_ctl.py"
```

### Uninstall

```bash
rm -rf ~/vortex-ctl "$PREFIX/bin/vortex-ctl"
sed -i '/# Vortex Kernel Termux TUI/d; /alias vortex-ctl=/d' ~/.bashrc
```
