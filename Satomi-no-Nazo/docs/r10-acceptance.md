# r10 Targeted Acceptance

## Release

- Final experimental candidate: `release9/satomi-cn-r10.bin`
- BIN SHA-256: `c0594706a0e337f5cebd913fd2f9a96079838caed202f32f316a45ac01c0ae61`
- Xdelta round-trip is exact; 228 sectors changed from the original. Track 2 is byte-identical.
- Cold booted the final candidate through PCSX-ReARMed for 10,400 frames; 106 snapshots, process exit 0. This is a startup/early-game smoke test, not complete-game acceptance.

## New reviewed content

- Revised early BG00 town introduction, disaster/Nunu exchange and prophecy wording, plus BG01 opening question. Text span detail is in `release9/text-map.csv` and patch provenance in `release9/whitelist.csv`.
- Translated 37 spell names at EXE offset `0x833c4`, stride 24. Only each 12-byte name field was changed; following binary parameters remain untouched. Source/target list: `release9/spell-map.csv`.
- Spell labels use the existing small-font renderer and verified blank atlas cells. Font/translation artifacts are in `release9/glyph-map.csv` and `release9/glyph-check.csv`.

## Opening audio investigation

- `xa.py` decodes the user-provided XA locally with separate channel predictor state. The actual cold-boot audio callback aligns with XA channel 1 at four independent points (normalized correlation about 0.93-0.97). Frame/sample clock and output audio are under `coldfinal/`.
- The configured `range.bin` is not Japanese-capable: Whisper.cpp 1.8.2 defines multilingual as `n_vocab >= 51865`, while this model reports 51864. Local ASR outputs English and was rejected as evidence. No Japanese spoken-word transcript or verified speech timings are claimed.
- EXE inspection located XA launch at `0x8001713c`, per-frame DrawSync at `0x80016270`, and scene timer at RAM `0x801c737c`. No subtitle hook is in the final binary. The attempted GPU transfer implementation was disabled before final build because its display-buffer/transfer ABI was not verified.
- No provisional transcript file was shipped; existing BG00 script text is not treated as speech evidence.

## Integrity and limits

- Final BIN matches revision manifest and xdelta decoded hash. XA/STR payload ranges were not modified by the builder; original payload digests are recorded in `../r9_followup/media/inventory.json`.
- r7/r8/r9, original BIN/CDI and source XA were only read.
- Spell meanings are experimental semantic labels based on the five-element/healing table organization; no battle-menu screenshot verification was completed for the translated spell page.
- Full enemy table, techniques, remaining story proofreading, spoken opening subtitle, all routes/endings and GUI-emulator acceptance remain open.
