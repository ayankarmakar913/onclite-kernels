# Hyperion & Vortex Kernels — Redmi 7 / Y3 (`onclite` / `onc`)

Flashable custom **Linux 4.9** kernels for Xiaomi **Redmi 7 / Y3 (`onclite` / `onc`, SDM632)** built with **AOSP Clang `r563880c`**.

> Build workflows and patch scripts live in [ayankarmakar913/onclite-oc](https://github.com/ayankarmakar913/onclite-oc). This repository hosts releases and download instructions only.

## Downloads

Download the files from the **[Releases page (v1.0.0)](https://github.com/ayankarmakar913/onclite-kernels/releases/tag/v1.0.0)**.

### Kernel Variants

| Kernel | Android Version | Base Source | Files |
| --- | --- | --- | --- |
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

- Download **`BakaSU_v4.2.0-rc3_35309-arm64-v8a-release.apk`** from the same [v1.0.0 release](https://github.com/ayankarmakar913/onclite-kernels/releases/tag/v1.0.0).
- Upstream: [Baka-SU/BakaSU](https://github.com/Baka-SU/BakaSU) (built from CI run [49481745458](https://github.com/Baka-SU/BakaSU/actions/runs/49481745458)).

## Features

- **BakaSU** (`v4.2.0-rc3`, commit `de80463b`) integrated in-kernel
- **SuSFS v2.4.0** (JackA1ltman non-GKI 4.9 patches)
- **DroidSpaces** container support (namespaces, cgroups, netfilter, overlayfs, SYSVIPC)
- **CPU & GPU overclocking** (`safe`, `high`, `max`)
- **AnyKernel3** flashable zip (auto-detects and flashes the `boot` partition)

## Direct Download Links (`v1.0.0`)

- Hyperion Kernel (Android 14–16)
  - [hyperion-kernel-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/hyperion-kernel-safe.zip)
  - [hyperion-kernel-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/hyperion-kernel-high.zip)
  - [hyperion-kernel-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/hyperion-kernel-max.zip)
- Hyperion Android 13 Kernel (Android 13)
  - [hyperion-android13-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/hyperion-android13-safe.zip)
  - [hyperion-android13-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/hyperion-android13-high.zip)
  - [hyperion-android13-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/hyperion-android13-max.zip)
- Vortex Kernel (Waffle base)
  - [vortex-kernel-safe.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/vortex-kernel-safe.zip)
  - [vortex-kernel-high.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/vortex-kernel-high.zip)
  - [vortex-kernel-max.zip](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/vortex-kernel-max.zip)
- Manager APK
  - [BakaSU_v4.2.0-rc3_35309-arm64-v8a-release.apk](https://github.com/ayankarmakar913/onclite-kernels/releases/download/v1.0.0/BakaSU_v4.2.0-rc3_35309-arm64-v8a-release.apk)

## Installation

1. **Back up your current `boot.img`** in recovery (TWRP / OrangeFox) before flashing.
2. Download the `.zip` matching your ROM's Android version (start with `safe`).
3. Boot into recovery and flash the `.zip`.
4. Reboot to system.
5. Install `BakaSU_v4.2.0-rc3_35309-arm64-v8a-release.apk`.

## SHA-256 Checksums

```text
63633efa74d01515230e9b6481bd4256f7bc8201139c00281610164ed6e63af3  hyperion-kernel-safe.zip
1425add75df32f04f007928c0c2b0329d31b25f8b116c00094a3d1ae3e0e8107  hyperion-kernel-high.zip
506a7724cbd4bf987a34a47cf65cf7ef077b18fe49ca91e54d1cf30616be0411  hyperion-kernel-max.zip
effdb039260f225aa36d294046e0d9f622a6f2baf13f2a0143e6a2a40f9ad219  hyperion-android13-safe.zip
b6bb8e7801007aab699c0589db42e06cb6ec91c00a649d679e2fb2e8f59b77e8  hyperion-android13-high.zip
e1d78ccc0bddd22bbcb037f9fb0a819e50a824c0e1225be7b757bc8bcffd3b51  hyperion-android13-max.zip
2f47e5ab12f954727d53984d0d686eb3286e114e707a43ada91725835f182b34  vortex-kernel-safe.zip
0ff1c0ef645ae0ad573d270d30bf07468939b8f143fb517bf32c10eb5971a412  vortex-kernel-high.zip
74bf2e7424d76797d12a930ad97e0d14d98547afa1cd159e71d87cab51122501  vortex-kernel-max.zip
bb3cf8cd3b9ffad000143c87f521074d675672ba0c803c444c50262e26c2fd69  BakaSU_v4.2.0-rc3_35309-arm64-v8a-release.apk
```

## Notes & Disclaimer

- Always keep a stock `boot.img` backup in case of bootloop.
- Do not flash an Android 14–16 build on an Android 13 ROM (or vice versa).
- Overclock stability and thermals vary per device — test `safe` before `high` or `max`.
- Flash at your own risk.

## Credits

- **Hadad** for `lineage-23.2` kernel source
- **LineageOS** for `lineage-20` kernel source
- **aosp-onclite** for Waffle kernel source
- **Baka-SU** team for BakaSU
- **JackA1ltman** for SuSFS 4.9 patches (`NonGKI_Kernel_Build_2nd`)
- **osm0sis** for AnyKernel3
