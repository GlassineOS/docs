# 0016 — A Reader variant, and 32-bit ARM for it

## Context

The first device beyond the Note Air is an e-reader, the
[Tolino Vision 3 HD](../devices/tolino-vision3hd/index.md): 512 MB of memory, one 32-bit
ARM core, no 3D graphics. The full desktop, with Flatpak apps and a browser, doesn't fit.
Reading and a small sway session may.

So far everything is built for 64-bit ARM and 64-bit PCs. Each further architecture costs
build time and testing for every package.

## Decision

- **A variant called Glassine Reader** for devices like this: sway, a reading app,
  settings, Wi-Fi. No Flatpak and no browser.
- **The parts are shared, not copied.** The panel daemon, the refresh rules, sway and the
  settings are the same programs, built with fewer options. What differs between devices
  is a back end or a settings file. A second program for the same job isn't started.
- **32-bit ARM (`armv7`) is built only for what the Reader needs**, not for every package.
- **It is proven from memory first.** Packages, images and an installer for it start only
  after sway, touch and a reading app have run on the device, with memory use and page turn
  time measured. If they turn out unusable, the variant ends there.
- **Installing replaces the vendor's system.** There is no dual boot on such a device: 4 GB
  of storage is too little for two systems.

## Consequences

- Shared programs must not assume a panel size, a graphics processor or a 64-bit processor.
- Security updates for the Reader depend on Alpine keeping its `armv7` port.
- The package repository gets a third architecture, with a short list of packages.

## Status

Proposed 2026-12-26. Accepted or withdrawn after the measurements.
