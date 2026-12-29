# Roman v11 targeted experimental engineering status

Status: NOT RELEASED. The two work/v11_gateai_20261229_release images and patches are exploratory, not acceptable game builds. Do not distribute or play them as a completed v11.

## Verified

- Original v10 D1 and D2 hashes remain EF3480686F07EAD1F0F95D642927D834D4392A164A53D2C9756ED768C5D456F6 and 40FC00CE690FB99AF5CEC8188DFA7BA4016B1EA72AC4340A50DAF1131E99A6C4. The v10 ZIP remains 73239D3D5F6A79DB40EF758EA19E57C8D474436BDBE52C72D7D3EBD83856746D.
- The Japanese cold boot identifies D1 title screens as C05/TITLE.TIM and the company logo as C05/ROGO.TIM. The translated options are SLPS_011.08 strings at offsets 0x4BF8 and 0x4C04. Restoring the original TIM files in a stage is deterministic; an accepted clean title screenshot comparison is outstanding.
- The opening crawl is encoded in ZA1/INTRO.STR, beginning at LBA 137989. The local subtitle archive contains PROG.STR captions, not this opening sequence. Transcript and proposed translation are in intro.tsv.
- Attribute meanings were checked against the local detailed guide: AP physical attack, DP physical defense, QP action speed, MG magic attack, IQ magic resistance, ST critical damage multiplier, SK critical chance. Proposed labels are in build.py.

## Not Accepted

- The MPEG STR prototype handles DC/AC blocks but does not reconstruct inter-picture motion vectors, macroblock prediction and coded-block structure. Runtime screenshots showed severe corruption in later frames. No re-encoded video is accepted.
- A dialogue atlas prototype re-rendered glyph slots but did not pass visual and atlas audit. Do not use it as proof of consistent dialogue typography. The named example sentence has not passed a v11 screenshot test.
- Title restoration has not been demonstrated in a clean, skip-free runtime comparison. Equipment/status labels have not passed layout regression.
- No final xdelta, clean v11 image pair, memory-card test, or release package is accepted. Existing exploratory files in work/D1 and work/D2 are retained for diagnosis and are not release files.

## Next engineering steps

1. Extract STR with a local PS1 STR-capable decoder; identify MPEG picture types, motion vectors, macroblock layout and audio interleave. Preserve XA sectors and prove synchronization before writing video sectors.
2. Replace every dialogue glyph actually referenced by translated strings, preserving independent menu planes and all unallocated atlas pixels. Add focused RAM/VRAM glyph and pixel assertions for the named dialogue.
3. Relocate eight attribute labels into verified executable slack or proven dead text ranges; verify runtime pointers and width on status/equipment/battle screens.
4. Rebuild into new isolated work directories, audit against v10, stream-decode every patch, then run clean cold-boot/title/intro/dialogue/equipment checks before acceptance.
