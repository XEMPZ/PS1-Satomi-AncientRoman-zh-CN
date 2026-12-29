# r12 final progress

## Result

- The native opening subtitle was not implemented. This is a bounded technical handoff, not a subtitle-complete release.
- `satomi-cn-r12.bin` is byte-for-byte the r10 experimental image, renamed only. SHA-256: `c0594706a0e337f5cebd913fd2f9a96079838caed202f32f316a45ac01c0ae61`.
- Opening transcript and timestamped ASR candidates from r11 are preserved locally. Transcript wording is contextual/experimental, not certified by a human listening pass; timestamps are XA-relative, not frame-calibrated.
- Original audio was not changed. No model, image, or audio was uploaded. No model was run in this pass.

## Renderer evidence and stop point

- Existing analysis identifies `sub_8001C3C4` (small text), `sub_8001FA4C` (large text), XA launch `0x8001713c`, per-frame `DrawSync` `0x80016270`, and scene timer RAM `0x801c737c`.
- `BUILD_NOTES.md` / `build10.py` establish that translated text fields use the existing small/large renderer paths and that existing glyph data can be reused. They do not specify a stable callable ABI, argument/register contract, display-buffer selection, primitive lifetime, OT insertion point, or upload synchronization contract for an injected per-frame draw.
- Available r10 cold-boot snapshots are not a captured actual Chinese story-dialogue state paired with renderer-entry/downstream primitive traces. No paired RAM/VRAM capture or trace here proves the ABI needed by a hook.
- The earlier unverified GPU-transfer experiment remains rejected. No speculative upload or primitive code was added. First reliable route stopped at the missing runtime ABI evidence; no final-image code path was claimed or built.

## Bounded follow-up

1. In an isolated diagnostic copy, replay to a known translated Chinese story-dialogue frame (for example the documented 9,900-frame dialogue route only after confirming its scene/state).
2. Break at the existing large-text entry `0x8001FA4C`; record MIPS registers, stack, return address, caller, and scene timer. Step downstream to the primitive submission and capture the exact GPU packet bytes, ordering-table linkage, display/draw environment, and both alternating frame buffers. Repeat for a second frame and compare.
3. Only after that evidence, test a no-upload re-call of the original renderer using its captured argument contract. Require actual emulator screenshots showing the subtitle and line changes before building a release image. If that call cannot use a stable Chinese string buffer, prototype texture upload separately and prove transfer timing/CLUT/TPAGE and buffer ownership before integration.

Do not reuse any unverified prototype as release evidence. r10 remains the runnable experimental baseline.
