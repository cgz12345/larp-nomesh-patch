# LARP maintenance backport

This updates the historical LARP-based branch independently of Vodka. It does not change the upstream baseline or release version.

- Port the bounded phone exposure rule on the exact clean no-ray miss shader path. Preserve ordinary low-light exposure and cap compensation at four times the original reciprocal.
- Adapt the legacy graphics PSO capability checks from lucabae's PR #144: unsupported conservative rasterization, invalid forced samples, unblendable render targets and the Polaris anisotropic point-mip sampler. Preserve supported states and keep altered pipeline identities separate.
- Preserve supported depth bounds for the emulated mesh graphics PSOs, including packed, indexed and fast variants.
- Adapt the warm-manifest checkpoint from 65tiankehan's commit 477d4fe: persist completed preload work earlier and report why a warm manifest is unavailable.

The LARP-specific Ambient role detection and topology restoration already present on this branch remain unchanged. This is not a claim of real AMD or NVIDIA gameplay validation, nor does it merge the Vodka source tree. The Windows compatibility regression workflow is enabled for this branch.
