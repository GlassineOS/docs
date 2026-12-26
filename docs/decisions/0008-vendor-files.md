# 0008 — Vendor files come from the person's own device

## Context

GlassineOS needs some files that belong to a device's vendor, such as firmware and the
panel's waveform. Their owners never published them for others to pass on, so we may not
distribute them.

## Decision

A vendor file is read from the person's own device, or supplied by the person. It stays on
the device and on their computer, and temporary copies are deleted. Nothing is uploaded,
cached or shipped. An unknown version of a file is refused, or used only after a clear
warning.

GlassineOS runs only on kernels built from source. There is no image for a vendor's
kernel.

## Consequences

- No vendor binary passes through GlassineOS infrastructure.
- A device without a kernel we can build isn't supported.
- Programs carry no code for a vendor kernel's own interfaces.

## Status

Accepted 2026-10-03. Revised 2026-12-26: the image for the vendor's own kernel is dropped,
the rule for vendor files stays.
