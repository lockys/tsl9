# R68 necessary additional code admission:9312

The admitted935C body is44B/17instructions. It unconditionally calls already-reconstructed config reader9D9E at9362, then calls9312 at936E, compares the saved16-bit field with the returned value and writes the exact equality result toGP+175. No result is to be replaced with constant success; caller/runtime checks remain unchanged.

Admit only complete executable CFG rooted9312, capped strictly before935C (74B maximum,128instructions). This direct callee is necessary to preserve the observed initialization comparison. Calls/transfers outside this body remain opaque. Body9298 is not yet admitted by this file. Do not read referenced identity/license/initialized payloads, actual hardware/fuse values or ROM. No identity/activation bypass or substitute values; all original branches and failure behavior must be preserved.

The original offline/no-execution/no-hardware/no-network boundaries in scope-admission.md remain in force.

