# r10 Targeted Progress

## Completed in this pass

- Created an isolated build pipeline at `build10.py`; final artifacts are in `release9/`.
- Added reviewed opening BPC revisions and a 37-name spell table. Table rows were taken from EXE `0x833c4 + 24*n`; only each Japanese 12-byte name field was replaced. The adjacent parameter bytes were not included in any patch.
- Added `spell-map.csv`, glyph proof files, a patch whitelist and revision manifest.
- Built the final candidate from the original tracks. Xdelta exact round trip passed. Final hash: `c0594706a0e337f5cebd913fd2f9a96079838caed202f32f316a45ac01c0ae61`. Track 2 and physical `LOGO.STR`/`SATOMI.XA` ranges compare byte-for-byte with source.
- Cold booted this exact final BIN for 10,400 frames. 106 snapshots emitted, exit 0.

## Opening audio

- `xa.py` decodes local XA coding-1 sectors with independent channel predictor state. Emulator callback audio matches channel 1 at four scene positions, correlation 0.93-0.97.
- The discovered `range.bin` is English-only by its Whisper.cpp vocabulary count, despite its earlier Japanese smoke test passing. The English output was rejected. There is no verified Japanese ASR transcript or speech timing in this pass.
- EXE evidence: opening XA launch `0x8001713c`; per-frame DrawSync `0x80016270`; scene timer `0x801c737c`. A subtitle renderer was not validated and is absent from final candidate.

## Remaining

- Obtain a Japanese-capable model already available locally and transcribe/verify opening speech against channel 1; no upload.
- Implement and visually validate a native scene subtitle using the verified renderer ABI.
- Verify translated spell labels in a battle menu and review enemy/technique tables. Continue high-frequency story proofreading. No claim of full-game completion.
