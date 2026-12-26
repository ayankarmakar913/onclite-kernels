# Hyperion Kernel — Redmi 7 / Y3 (`onclite` / `onc`)

Flashable custom **Linux 4.9.337** kernels for Xiaomi **Redmi 7 / Y3 (`onclite` / `onc`, SDM632)** built with **AOSP Clang `r563880c`**.

> - **Releases & Changelogs:** [ayankarmakar913/onclite-kernels/releases](https://github.com/ayankarmakar913/onclite-kernels/releases)
> - **Kernel Source (GPL-2.0):** [ayankarmakar913/hyperion_kernel_xiaomi_onclite](https://github.com/ayankarmakar913/hyperion_kernel_xiaomi_onclite) (`lineage-23.2`, `lineage-24.0`, `lineage-20`)
> - **Build Workflows & Patch Scripts:** [ayankarmakar913/onclite-oc](https://github.com/ayankarmakar913/onclite-oc)

## Variants

| Kernel | Android Version | Base Source | Files |
| :--- | :--- | :--- | :--- |
| **Hyperion Android 17 Kernel** | Android 17 | Hadad `lineage-24.0` (`onc-perf_defconfig`) | `hyperion-android17-{safe,high,max,ultra}.zip` |
| **Hyperion Kernel** | Android 14–16 | Hadad `lineage-23.2` (`onc-perf_defconfig`) | `hyperion-kernel-{safe,high,max,ultra}.zip` |
| **Hyperion Android 13 Kernel** | Android 13 | LineageOS `lineage-20` (`onclite-perf_defconfig`) | `hyperion-android13-{safe,high,max,ultra}.zip` |

## What Hyperion Offers

- **Root & Stealth:** BakaSU `v1.0.0`, SuSFS 4.9 `v2.4.0`, and **NoMount**
- **Containers:** DroidSpaces (`namespaces`, `cgroups`, `overlayfs`, `netfilter`, `SYSVIPC`, `MEMCG`)
- **Overclock & EAS:** 4 dynamic scaling profiles (`safe`, `high`, `max`, `ultra`) with `schedutil` default, `interactive` governor, and extended EAS/devfreq/CPR tables
- **Performance & Display/Audio:** Boeffla Wakelock Blocker, Adreno Idler with tuned `msm_adreno_tz`, KCAL color control, Sound Control (`sdm660_cdc`), Backlight Dimmer, and `CONFIG_WQ_POWER_EFFICIENT_DEFAULT=y`
- **Memory & Networking:** VM tuning (`swappiness=100`, `vfs_cache_pressure=80`, RAM-based `extra_free_kbytes`), zRAM (`lz4` default, `zstd`), TCP `BBR`/`Westwood`/`HTCP`, `MAC80211`/`CFG80211`, USB HID/ACM/RNDIS/MBIM/QMI/Ethernet adapters, and `xpad`/`joydev`
- **Filesystems:** `F2FS`, `NTFS` RW, `ISO9660`, `UDF`, `SquashFS`, `HFS`/`HFS+`, `BTRFS` (`EXFAT_FS` & `WIREGUARD` on Android 14–17 variants)
- **Debug Trim:** `DEBUG_INFO`, `SCHEDSTATS`, `IPC_LOGGING`, `CPU_FREQ_STAT_DETAILS`, `PRINTK_TIME`, and `SCHED_DEBUG` disabled

## Overclock Profiles

| Profile | Little (`cpu0–3`) | Big (`cpu4–7`) | GPU (Adreno 506) | Voltage Ceilings |
| :--- | :--- | :--- | :--- | :--- |
| `safe` | `1.8048 GHz` (stock) | `2.016 GHz` | `725 MHz` (stock) | Stock (`750 mV` GPU) |
| `high` | `1.8048 GHz` (stock) | `2.208 GHz` | `800 MHz` | `1.065 V` big / stock little / `750 mV` GPU |
| `max` | `2.016 GHz` | `2.208 GHz` | `825 MHz` | `1.10 V` big / stock little / `800 mV` GPU |
| `ultra` | `2.208 GHz` | `2.208 GHz` | `825 MHz` | `1.10 V` both clusters / `800 mV` GPU |

## Download & Installation

1. Download the `.zip` matching your ROM's Android version (start with `safe`) and the **BakaSU Manager APK** from the **[Releases page](https://github.com/ayankarmakar913/onclite-kernels/releases)**.
2. **Back up your current `boot.img`** in recovery (TWRP / OrangeFox).
3. Flash the `.zip` in recovery and reboot to system.
4. Install `BakaSU_v1.0.0_35341-arm64-v8a-release.apk`.

> Overclock stability and thermals vary per unit — test `safe` before `high`, `max`, or `ultra`. Flash at your own risk.

## Credits (GPL-2.0)

- **Hadad** for upstream kernel sources (`lineage-23.2`, `lineage-24.0`)
- **LineageOS** for Android 13 kernel source (`lineage-20`)
- **Baka-SU team** for BakaSU `v1.0.0`
- **JackA1ltman** for SuSFS 4.9 `v2.4.0`
- **maxsteeel** for NoMount
