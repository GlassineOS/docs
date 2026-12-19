# 0002 — Licenses

## Context

Code needs to flow in several directions: into the kernel one day, into apps that use our
libraries, and back to the upstream projects we fork.

The system also carries trained models: the handwriting recognizer's, and a multimodal
language model for the assistant. Their licences are set by whoever made the data and the
base model, not by us, and some of them limit use (no commercial use, or none above a
company size). Such a licence keeps applying to a model we derive from it, so we can't put
a free licence on the result.

## Decision

| Code | License |
|---|---|
| Our daemons, shell, settings, tools, the e-ink engine | GPL-2.0-or-later |
| Client libraries that apps link | LGPL-2.1-or-later or MIT |
| Wayland protocol files | MIT |
| Commits in forks | the upstream project's license |
| Android-side repositories, if any | Apache-2.0 |
| Documentation | CC-BY-SA-4.0 |

**Models** are not code and get no licence of ours:

- A model we train or change keeps the licence of what it comes from: the base model's,
  and the training data's when that is stricter. We never relabel it with a free licence.
- A model may carry a licence that is not free (one that limits commercial use, for
  example) when GlassineOS meets its terms. GlassineOS is non-commercial.
- Each model is its own package, apart from the code that uses it. The package carries the
  licence text and the notices it requires, says what we changed, and is marked non-free
  when its licence is. A person sees the licence before installing it.
- Code never depends on one model's licence: a program that uses a model also works with
  another the person installs, so a model can be replaced without changing the code.
- The assistant's model is derived from LFM3-Omni-2B under the LFM Open License v1.0
  (free use below a company revenue threshold, the licence passed on with every copy). It
  ships under that licence.

## Consequences

- GPL-2.0-or-later keeps the engine compatible with the kernel (GPL-2.0-only) should
  parts move there.
- Every release must point to the exact sources of the GPL binaries it contains.
- The system as a whole is free software only without its non-free model packages. Anyone
  who builds a product on GlassineOS must check the model packages' licences themselves;
  the LFM Open License, for one, does not allow commercial use by companies above its
  revenue threshold.

## Status

Accepted 2026-10-03, revised 2026-12-19 (models).
