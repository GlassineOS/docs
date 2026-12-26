# Tolino Vision 3 HD

**Tier:** testing, from memory only · **Codename:** `tolino-vision3hd`

An e-reader for a small GlassineOS variant, the Glassine Reader (see
[decision 0016](../../decisions/0016-reader-variant-and-32-bit-arm.md)). Nothing can be
installed yet. Linux has been started from memory on one device, where it drew a test
picture. The storage was not changed.

## Hardware

Status means the GlassineOS kernel for this chip family (Linux 7.1, branch
`glassine/imx6sl-7.1` of [GlassineOS/linux](https://github.com/GlassineOS/linux)). "Works"
carries the date it was last verified on hardware. "Found" means the driver recognised
the part, and nothing more was tried.

### Core

| Component | What it is | Mainline status |
|---|---|---|
| Mainboard | 60Q52, made by Netronix | |
| SoC | NXP i.MX6 SoloLite, one Cortex-A9 core at 1 GHz, 32-bit ARM | works, verified 2026-12-26 |
| CPU frequency | Regulators inside the SoC | no: their driver doesn't start, so the speed stays where the bootloader left it (2026-12-26) |
| RAM | 512 MB, about 485 MB usable under Linux | works, verified 2026-12-26 |
| Storage | eMMC, 3.7 GiB | found and read, 2026-12-26; never written |
| Power management chip | Ricoh RC5T619 family | partial: found, 2026-12-26; charging and battery level untested. A restart through this chip loses the restart reason (see [Bootloader](#bootloader)), so the kernel restarts through the SoC's watchdog instead |
| Embedded controller | Netronix, firmware version `e711` | no: the driver doesn't know this version, so the frontlight and the Home button don't work (2026-12-26) |
| Suspend | | untested |

### Display

The SoC has a **display controller for e-ink** that plays the waveforms itself. Software
says which area changes and in which mode, and the controller does the rest. This is the
main difference from the [Note Air](../onyx-noteair/index.md), where software works out
every frame.

| Component | What it is | Mainline status |
|---|---|---|
| Panel | E Ink ED060KC1, 6 inch, 1448 × 1072 | works: a test picture, verified 2026-12-26 |
| Panel power | TI TPS65185. The panel's VCOM voltage is stored in the chip and **differs from unit to unit**. | works, verified 2026-12-26 |
| Waveform | 8 modes over 14 temperature ranges, on the eMMC outside the partitions. It is a vendor file: it is read from the device and never shipped. | works, verified 2026-12-26 |
| Fast and partial refreshes | chosen per update by the driver of GlassineOS/linux | works, verified 2026-12-26; times below |

The panel is mounted turned: held upright, its **left edge is at the top**. A portrait
picture has to be rotated by a quarter turn.

How long a refresh takes, from the request until the panel has finished (2026-12-26, at
24 °C, one device, a kernel with debugging on):

| Refresh | Time |
|---|---|
| Whole panel, clean (GC16) | 754 ms |
| Small area, clean (GC16) | about 470 ms; 520 to 590 ms when the panel's supplies were off |
| Half the panel, every pixel driven (GC16, full) | 633 ms |
| Letter-sized box, black and white (DU) | 274 ms |

!!! warning "Never copy a VCOM value from another device"
    A wrong VCOM can damage the panel. The published device tree leaves the screen off and
    names no voltage. The tools read the unit's own value first.

The vendor's kernel doesn't use the stored VCOM as it is: on this mainboard it adds
−0.25 V. A replacement kernel has to do the same to get the same picture.

### Input and radio

| Component | What it is | Mainline status |
|---|---|---|
| Touch | Elan, I2C | found, 2026-12-26; untested |
| Tap on the back | NXP KL25 controller | untested |
| Motion sensor | MMA8652 | found, 2026-12-26; untested |
| Wi-Fi | SDIO | found, 2026-12-26; untested |

## Bootloader

U-Boot 2009.08 with fastboot. `fastboot boot` starts unsigned images **from memory**, so a
system can be tried without writing to the storage and without opening the case (verified
2026-12-26).

To reach it: switch the reader off and wait 10 seconds. Hold the light button, then the
power button as well, until the light of the Home button has gone on, off and on again.

!!! danger "The vendor's recovery can erase everything"
    Letting go of the power button too early starts the vendor's recovery. Its "Wipe data"
    and "Recover the system" delete books and settings. "Start the system" is safe.

- The bootloader predates device trees: the device tree is appended to the kernel. A separate
  ramdisk works at `0x84000000` (verified 2026-12-26).
- Holding the power button for 15 to 20 seconds switches a hung system off.

### Starting a second system once

Verified on one device on 2026-12-26: a running Linux can leave a restart reason in a register
of the SoC (SNVS LPGPR, `0x020CC068`). The bootloader clears it before it loads anything, so it
counts for one start only.

| Bit | What starts |
|---|---|
| 7 | the second boot partition once; the restart after that is a normal one |
| 8 | the fastboot mode, without the buttons |

The register survives a reset by the SoC's watchdog, not a restart through the power management
chip. This is what online updates with a new kernel will use: a kernel that is restarted without
having been confirmed leaves the old one in place. Not tested yet: a kernel that hangs, which
needs an armed watchdog.

### What it expects on the storage

Read from the bootloader's program, not tried:

- The partition table is an MBR; a GPT isn't understood. The boot partition is number 1, the one
  for a single start (the vendor's recovery) number 2. Their place and size are free.
- If the boot partition is missing or damaged, the fastboot mode starts.
- The kernel's command line in the boot image must stay under about 150 characters and 12 words.
  The bootloader adds its own words in a small buffer and doesn't check the length.

!!! danger "The first 38,912 sectors can't be replaced"
    Sectors 0 to 38911 hold the bootloader, the serial number, the hardware description, the
    panel's waveform and the start logo. Only the partition entries in the first sector may
    ever change. Never run `fastboot erase userdata`: the bootloader then orders a wipe.

## Repositories

- [bootstrap-tolino-vision3hd](https://github.com/GlassineOS/bootstrap-tolino-vision3hd):
  backup, starting Linux from memory, the test picture
- [linux](https://github.com/GlassineOS/linux), branch `glassine/imx6sl-7.1`: the kernel
- [epd](https://github.com/GlassineOS/epd): the panel daemon; support for this kind of
  display controller is [specified](https://github.com/GlassineOS/epd/pull/82), not built
