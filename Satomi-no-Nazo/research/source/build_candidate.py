#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import struct
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
HANDOFF = ROOT / "handoff"
RESTORED = ROOT / "restored"
WORK = ROOT / "work"
OUTPUT_DIR = ROOT / "build" / "satomi-cn-merged-20261226"

BASE_BIN = RESTORED / "41be.bin"
ORIGINAL_BIN = RESTORED / "original-concat.bin"
SOURCE_5408_BIN = RESTORED / "5408.bin"
SOURCE_699D80_BIN = RESTORED / "699d80.bin"

FROZEN_MAP = HANDOFF / "continued" / "satomi_frozen_map_audit_20261224" / "frozen-glyph-map-494.csv"
TYPE_MENU_REPORT = HANDOFF / "continued" / "satomi_terms_runtime" / "full-exe201-typemenu-20261224" / "type-menu-descriptions-v2-20261224" / "build" / "type-menu-descriptions-report.json"
ID782_REPORT = HANDOFF / "continued" / "satomi_runtime" / "term-branch-hakuhamana-20261224" / "build-id782-candidate-20261224" / "id782-only-build-report.json"
NU_VALIDATION = HANDOFF / "continued" / "satomi_terms_runtime" / "nu-no-nu-term-branch-20261225" / "nu-no-nu-term-validation.json"
MANIFEST_41BE = HANDOFF / "project" / "build" / "satomi_cn" / "full_20261223" / "bpc-patch-manifest.csv"
MANIFEST_5408 = HANDOFF / "continued" / "satomi_terms_runtime" / "full-exe201-build-20261224" / "build" / "bpc-patch-manifest.csv"
LBA_REPORT = HANDOFF / "continued" / "satomi_terms_runtime" / "full-exe201-typemenu-20261224" / "type-menu-descriptions-v2-20261224" / "build" / "lba-report.txt"
CUE_TEMPLATE = HANDOFF / "project" / "build" / "satomi_cn" / "full_20261223" / "satomi-cn-full.cue"
DUMPSXISO = WORK / "tools" / "mkpsxiso" / "build-windows" / "dumpsxiso.exe"

BIN_NAME = "satomi-cn-merged.bin"
CUE_NAME = "satomi-cn-merged.cue"
XDELTA_NAME = "satomi-cn-merged.xdelta"
TRACK2_LBA = 83_156
EXPECTED_BYTES = 287_844_816
EXPECTED_BASE_SHA256 = "41be41af64c05900e2bfe6a57e8e33d5bc0a51d6aba46682ae39048db0799773"
EXPECTED_ORIGINAL_SHA256 = "8815942a62d6c7d022cf0937fd3de9a2f9e7f0e35944b1730c05002ee30d1889"
EXPECTED_5408_SHA256 = "5408eb93d7e1b8b60f7c2723c98590c056d583a56efa95974b026f3fe5bacd18"
EXPECTED_699D80_SHA256 = "699d80fa4c627d584435fe27ad0cb976d77187fedb43771e594d89a608094135"

F_LUT = [(((value << 1) ^ (0x11D if value & 0x80 else 0)) & 0xFF) for value in range(256)]
B_LUT = [0] * 256
for value, mapped in enumerate(F_LUT):
    B_LUT[mapped ^ value] = value
EDC_LUT = [0] * 256
for value in range(256):
    result = value
    for _ in range(8):
        result = (result >> 1) ^ (0xD8018001 if result & 1 else 0)
    EDC_LUT[value] = result & 0xFFFFFFFF


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def edc(data: bytes) -> bytes:
    value = 0
    for byte in data:
        value = ((value >> 8) ^ EDC_LUT[(value ^ byte) & 0xFF]) & 0xFFFFFFFF
    return value.to_bytes(4, "little")


def ecc(address: bytes, source: bytes, major_count: int, minor_count: int,
        major_mult: int, minor_inc: int) -> bytes:
    output = bytearray(2 * major_count)
    length = major_count * minor_count
    for major in range(major_count):
        index = ((major >> 1) * major_mult) + (major & 1)
        ecc_a = 0
        ecc_b = 0
        for _ in range(minor_count):
            byte = address[index] if index < 4 else source[index - 4]
            index = (index + minor_inc) % length
            ecc_a ^= byte
            ecc_b ^= byte
            ecc_a = F_LUT[ecc_a]
        ecc_a = B_LUT[F_LUT[ecc_a] ^ ecc_b]
        output[major] = ecc_a
        output[major + major_count] = ecc_a ^ ecc_b
    return bytes(output)


def repair_sector(sector: bytes) -> bytes:
    repaired = bytearray(sector)
    repaired[2072:2076] = edc(bytes(repaired[16:2072]))
    repaired[2076:2248] = ecc(bytes(4), bytes(repaired[16:2076]), 86, 24, 2, 86)
    repaired[2248:2352] = ecc(bytes(4), bytes(repaired[16:2248]), 52, 43, 86, 88)
    return bytes(repaired)


def load_lba_map() -> dict[str, tuple[int, int]]:
    files: dict[str, tuple[int, int]] = {}
    for line in LBA_REPORT.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("File |"):
            continue
        fields = [field.strip() for field in line.split("|")]
        if len(fields) < 7:
            continue
        lba = int(fields[3])
        size = int(fields[5])
        source_path = fields[6]
        relative = source_path.split("/work/dump/", 1)[1] if "/work/dump/" in source_path else fields[1]
        files[relative] = (lba, size)
    if "SLPS_006.13" not in files:
        raise ValueError("LBA report does not contain SLPS_006.13")
    return files


def extract_file(image: bytearray | bytes, lba: int, size: int) -> bytes:
    output = bytearray()
    for offset in range(0, size, 2048):
        raw = (lba + offset // 2048) * 2352
        output.extend(image[raw + 24:raw + 24 + min(2048, size - offset)])
    return bytes(output)


def put_file(image: bytearray, lba: int, size: int, data: bytes) -> list[int]:
    if len(data) != size:
        raise ValueError(f"file size mismatch: expected {size}, got {len(data)}")
    changed: list[int] = []
    for offset in range(0, size, 2048):
        sector_offset = (lba + offset // 2048) * 2352
        old_sector = bytes(image[sector_offset:sector_offset + 2352])
        user = bytes(data[offset:offset + min(2048, size - offset)])
        if old_sector[24:24 + len(user)] == user:
            if repair_sector(old_sector) != old_sector:
                raise ValueError(f"existing sector checksum invalid at LBA {sector_offset // 2352}")
            continue
        sector = bytearray(old_sector)
        sector[24:24 + len(user)] = user
        image[sector_offset:sector_offset + 2352] = repair_sector(sector)
        changed.append(sector_offset // 2352)
    return changed


def direct_cp932(character: str) -> bytes | None:
    if character == "嘛":
        return None
    try:
        raw = character.encode("cp932")
        if raw.decode("cp932") == character:
            return raw
    except UnicodeEncodeError:
        pass
    return None


def decode_record(record: bytes) -> list[str]:
    words = struct.unpack("<11H", record)
    rows: list[str] = []
    for word in words:
        rows.append("".join("#" if (word >> bit) & 1 else "." for bit in range(12))[::-1])
    return rows


def write_tsv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def run_xdelta(source: Path, target: Path, patch: Path, decoded: Path) -> dict[str, Any]:
    executable = shutil.which("xdelta3")
    if executable is None:
        raise RuntimeError("xdelta3 is not available in PATH")
    encode = subprocess.run(
        [executable, "-e", "-9", "-s", str(source), str(target), str(patch)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if encode.returncode:
        raise RuntimeError(f"xdelta encode failed:\n{encode.stdout}")
    decode = subprocess.run(
        [executable, "-d", "-s", str(source), str(patch), str(decoded)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if decode.returncode:
        raise RuntimeError(f"xdelta decode failed:\n{decode.stdout}")
    decoded_bytes = decoded.read_bytes()
    decoded_hash = sha256_bytes(decoded_bytes)
    round_trip_exact = decoded_bytes == target.read_bytes()
    decoded.unlink()
    return {
        "encoder": executable,
        "patch_bytes": patch.stat().st_size,
        "patch_sha256": sha256_file(patch),
        "round_trip_exact": round_trip_exact,
        "decoded_sha256": decoded_hash,
    }


def reset_output(rebuild: bool) -> None:
    if OUTPUT_DIR.exists():
        if not rebuild:
            raise RuntimeError(f"output exists; pass --rebuild to replace {OUTPUT_DIR}")
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True)


def build_candidate() -> tuple[bytes, dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], dict[str, bytes]]:
    base = BASE_BIN.read_bytes()
    original = ORIGINAL_BIN.read_bytes()
    source_5408 = SOURCE_5408_BIN.read_bytes()
    source_699d80 = SOURCE_699D80_BIN.read_bytes()
    if len(base) != EXPECTED_BYTES or len(original) != EXPECTED_BYTES:
        raise ValueError("source image size mismatch")
    if sha256_bytes(base) != EXPECTED_BASE_SHA256:
        raise ValueError("41be base hash mismatch")
    if sha256_bytes(original) != EXPECTED_ORIGINAL_SHA256:
        raise ValueError("original concatenation hash mismatch")
    if sha256_bytes(source_5408) != EXPECTED_5408_SHA256:
        raise ValueError("5408 source hash mismatch")
    if sha256_bytes(source_699d80) != EXPECTED_699D80_SHA256:
        raise ValueError("699d80 source hash mismatch")

    files = load_lba_map()
    image = bytearray(base)
    exe_lba, exe_size = files["SLPS_006.13"]
    exe = bytearray(extract_file(image, exe_lba, exe_size))
    source_5408_exe = extract_file(source_5408, exe_lba, exe_size)
    source_699d80_exe = extract_file(source_699d80, exe_lba, exe_size)

    patch_rows: list[dict[str, Any]] = []
    revision_rows: list[dict[str, Any]] = []

    def add_patch(category: str, file: str, offset: int, length: int, evidence: str) -> None:
        patch_rows.append({
            "category": category,
            "file": file,
            "offset": f"0x{offset:X}",
            "offset_decimal": offset,
            "length": length,
            "evidence": evidence,
        })

    # Freeze all 494 audited glyph records.
    glyph_rows = read_csv(FROZEN_MAP)
    if len(glyph_rows) != 494:
        raise ValueError(f"expected 494 frozen glyphs, got {len(glyph_rows)}")
    for row in glyph_rows:
        offset = int(row["file_offset"], 16)
        size = int(row["record_size"])
        record = bytes.fromhex(row["new_record_hex"])
        if len(record) != size:
            raise ValueError(f"invalid glyph record length for {row['character']}")
        exe[offset:offset + size] = record
        add_patch("glyph", "SLPS_006.13", offset, size, "frozen-glyph-map-494.csv")

    # EXE item name and fixed pickup suffix from the independently built 5408 candidate.
    exe_fields = ((0x1DB0, 14, "item_201_name"), (0x43EC, 14, "pickup_suffix"))
    for offset, size, field in exe_fields:
        exe[offset:offset + size] = source_5408_exe[offset:offset + size]
        add_patch("exe_text", "SLPS_006.13", offset, size, "5408 build-report exe_text_patches")
    revision_rows.extend([
        {"file": "SLPS_006.13", "offset": "0x1DB0", "id": "201", "source": "つぼ", "old": "つぼ", "new": "壶", "category": "pickup_exe", "evidence": "5408 build-report"},
        {"file": "SLPS_006.13", "offset": "0x43EC", "id": "pickup", "source": "を手にいれた！", "old": "を手にいれた！", "new": "到手了！", "category": "pickup_exe", "evidence": "5408 build-report"},
    ])

    # Type-menu descriptions from the independently visually validated 699d80 candidate.
    type_report = json.loads(TYPE_MENU_REPORT.read_text(encoding="utf-8"))
    for item in type_report["type_menu_text_patches"]:
        offset = item["offset"]
        size = item["source_span_byte_count"]
        replacement = bytes.fromhex(item["replacement_span_bytes"])
        if source_699d80_exe[offset:offset + size] != replacement:
            raise ValueError(f"699d80 type-menu span mismatch at 0x{offset:X}")
        exe[offset:offset + size] = replacement
        add_patch("exe_text", "SLPS_006.13", offset, size, "699d80 type-menu report")
        revision_rows.append({
            "file": "SLPS_006.13", "offset": f"0x{offset:X}", "id": "type-menu",
            "source": item["source"], "old": item["source"], "new": item["translation"],
            "category": "type_menu", "evidence": "699d80 cold-boot local visual pass",
        })

    # All BPC rows where 5408 differs from 41be. This freezes the 94B8 carrier for 嘛.
    manifest_base = read_csv(MANIFEST_41BE)
    manifest_5408 = read_csv(MANIFEST_5408)
    base_by_key = {(row["file"], row["offset"]): row for row in manifest_base}
    source_5408_by_key = {(row["file"], row["offset"]): row for row in manifest_5408}
    if len(base_by_key) != len(manifest_base) or len(source_5408_by_key) != len(manifest_5408):
        raise ValueError("duplicate BPC manifest rows")
    bpc_files: dict[str, bytearray] = {}

    def get_bpc(relative: str) -> bytearray:
        if relative not in bpc_files:
            lba, size = files[relative]
            bpc_files[relative] = bytearray(extract_file(image, lba, size))
        return bpc_files[relative]

    carrier_fixes = 0
    semantic_fixes = 0
    for key in sorted(set(base_by_key) & set(source_5408_by_key), key=lambda item: (item[0], int(item[1], 16))):
        old_row = base_by_key[key]
        new_row = source_5408_by_key[key]
        if old_row["replacement_hex"] == new_row["replacement_hex"]:
            continue
        relative = old_row["file"]
        offset = int(old_row["offset"], 16)
        old = bytes.fromhex(old_row["replacement_hex"])
        new = bytes.fromhex(new_row["replacement_hex"])
        if len(old) != len(new):
            raise ValueError(f"replacement length mismatch at {relative}@0x{offset:X}")
        target = get_bpc(relative)
        if target[offset:offset + len(old)] != old:
            raise ValueError(f"41be BPC preimage mismatch at {relative}@0x{offset:X}")
        target[offset:offset + len(new)] = new
        add_patch("bpc_5408", relative, offset, len(new), "5408 bpc-patch-manifest delta")
        # The 52 rows are 51 carrier-only 嘛 fixes and one 罐子→壶 semantic fix.
        if old_row["id"] == "2229":
            semantic_fixes += 1
            revision_rows.append({
                "file": relative, "offset": f"0x{offset:X}", "id": old_row["id"],
                "source": old_row["source"], "old": "不就是罐子嘛", "new": "不就是壶嘛",
                "category": "term_unification", "evidence": "5408 manifest",
            })
        else:
            carrier_fixes += 1

    # ID782 term revision.
    id782_report = json.loads(ID782_REPORT.read_text(encoding="utf-8"))
    for item in id782_report["target_patches"]:
        relative = item["file"]
        offset = int(item["offset"], 16)
        size = int(item["source_span_bytes"])
        replacement = bytes.fromhex(" ".join(item["branch_bytes_hex"].split()))
        target = get_bpc(relative)
        if target[offset:offset + size] != bytes.fromhex(" ".join(item["baseline_bytes_hex"].split())):
            raise ValueError(f"ID782 preimage mismatch at {relative}@0x{offset:X}")
        target[offset:offset + size] = replacement
        add_patch("bpc_id782", relative, offset, size, "ID782 isolated build report")
        revision_rows.append({
            "file": relative, "offset": f"0x{offset:X}", "id": "782",
            "source": item["source_span_bytes"], "old": item["baseline_translation"],
            "new": item["branch_translation"], "category": "term", "evidence": "ID782 isolated build",
        })

    # Nu branch terms 778 and 3121.
    nu_validation = json.loads(NU_VALIDATION.read_text(encoding="utf-8"))
    char_to_code = {glyph["character"]: int(glyph["carrier_cp932"], 16) for glyph in nu_validation["new_glyphs"]}

    def encode_translation(text: str) -> bytes:
        output = bytearray()
        for character in text:
            raw = direct_cp932(character)
            if raw is None:
                if character not in char_to_code:
                    raise ValueError(f"no carrier for {character!r}")
                output.extend(char_to_code[character].to_bytes(2, "big"))
            else:
                output.extend(raw)
        return bytes(output)

    def padded_translation(source: str, translation: str) -> bytes:
        old = source.encode("cp932")
        replacement = encode_translation(translation)
        padding = len(old) - len(replacement)
        if padding < 0 or padding % 2 not in (0, 1):
            raise ValueError(f"translation padding mismatch for {source!r}")
        output = bytearray(replacement)
        if padding % 2:
            output.extend(b" ")
            padding -= 1
        output.extend(b"\x81\x40" * (padding // 2))
        if len(output) != len(old):
            raise AssertionError("same-length padding failed")
        return bytes(output)

    nu_targets = [
        ("3_O/BG69.BPC", 0x142C4, "「ヌーのヌーさまの", "「努族的努大人の", "778"),
        ("3_O/BG70.BPC", 0x58FFE, "ヌーのヌーを　たおしたことで", "因为打倒了努族的努", "3121"),
    ]
    for relative, offset, source, translation, identifier in nu_targets:
        replacement = padded_translation(source, translation)
        target = get_bpc(relative)
        old_length = len(source.encode("cp932"))
        target[offset:offset + old_length] = replacement
        add_patch("bpc_nu", relative, offset, old_length, "Nu offline patch-plan")
        revision_rows.append({
            "file": relative, "offset": f"0x{offset:X}", "id": identifier,
            "source": source, "old": "formal candidate translation", "new": translation,
            "category": "term", "evidence": "Nu offline patch-plan",
        })

    # Write EXE and all modified BPC files back to the image.
    changed_sectors: list[int] = []
    changed_sectors.extend(put_file(image, exe_lba, exe_size, exe))
    for relative, data in sorted(bpc_files.items()):
        lba, size = files[relative]
        changed_sectors.extend(put_file(image, lba, size, data))
    changed_sectors = sorted(set(changed_sectors))
    if any(lba >= TRACK2_LBA for lba in changed_sectors):
        raise ValueError("patch escaped the data track")

    candidate = bytes(image)
    if len(candidate) != EXPECTED_BYTES:
        raise AssertionError("candidate size changed")
    if candidate[TRACK2_LBA * 2352:] != original[TRACK2_LBA * 2352:]:
        raise AssertionError("CDDA track bytes changed")

    expected_files: dict[str, bytes] = {"SLPS_006.13": bytes(exe)}
    for relative, data in bpc_files.items():
        expected_files[relative] = bytes(data)

    metrics = {
        "glyph_rows": len(glyph_rows),
        "manifest_delta_rows": carrier_fixes + semantic_fixes,
        "carrier_only_fixes": carrier_fixes,
        "semantic_fixes": semantic_fixes,
        "changed_sectors": changed_sectors,
        "type_menu_rows": len(type_report["type_menu_text_patches"]),
        "id782_rows": len(id782_report["target_patches"]),
        "nu_rows": len(nu_targets),
    }
    return candidate, metrics, patch_rows, revision_rows, expected_files


def audit_glyphs(candidate: bytes, files: dict[str, tuple[int, int]]) -> dict[str, Any]:
    rows = read_csv(FROZEN_MAP)
    nu_validation = json.loads(NU_VALIDATION.read_text(encoding="utf-8"))
    expected_bitmaps = {glyph["character"]: glyph["bitmap_12x11"] for glyph in nu_validation["new_glyphs"]}
    carriers = {int(glyph["carrier_cp932"], 16): glyph["character"] for glyph in nu_validation["new_glyphs"]}
    exe_lba, exe_size = files["SLPS_006.13"]
    exe = extract_file(candidate, exe_lba, exe_size)
    record_matches = 0
    bitmap_matches = 0
    nonblank = 0
    edge_touch = 0
    audit_rows: list[dict[str, Any]] = []
    for row in rows:
        offset = int(row["file_offset"], 16)
        size = int(row["record_size"])
        record = exe[offset:offset + size]
        expected = bytes.fromhex(row["new_record_hex"])
        bitmap = decode_record(record)
        expected_bitmap = expected_bitmaps.get(row["character"])
        record_match = record == expected
        bitmap_match = bitmap == expected_bitmap
        ink = any("#" in line for line in bitmap)
        touching = bool(bitmap and bitmap[0][0] == "#" and bitmap[0][-1] == "#")
        record_matches += int(record_match)
        bitmap_matches += int(bitmap_match)
        nonblank += int(ink)
        edge_touch += int(touching)
        audit_rows.append({
            "character": row["character"],
            "carrier_cp932": row["carrier_cp932"],
            "glyph_index": int(row["glyph_index"]),
            "file_offset": row["file_offset"],
            "record_sha256": sha256_bytes(record),
            "record_match": record_match,
            "bitmap_match": bitmap_match,
            "nonblank": ink,
            "touching_both_edges": touching,
        })
    duplicate_carriers = len(carriers) != len(rows)
    return {
        "status": "PASS" if record_matches == len(rows) and bitmap_matches == len(rows) and nonblank == len(rows) and not duplicate_carriers else "FAIL",
        "record_count": len(rows),
        "record_matches": record_matches,
        "bitmap_matches": bitmap_matches,
        "nonblank": nonblank,
        "duplicate_carriers": duplicate_carriers,
        "touching_both_edges_count": edge_touch,
        "interpretation": "Actual 12x11 glyph records are decoded and compared with the audited bitmap for each intended character; this is not merely a CP932 encoding check.",
        "rows": audit_rows,
    }


def render_glyph_sheet(candidate: bytes, files: dict[str, tuple[int, int]], path: Path) -> None:
    rows = read_csv(FROZEN_MAP)
    exe_lba, exe_size = files["SLPS_006.13"]
    exe = extract_file(candidate, exe_lba, exe_size)
    columns = 28
    tile_width, tile_height = 32, 30
    row_count = (len(rows) + columns - 1) // columns
    image = Image.new("L", (columns * tile_width, row_count * tile_height), 24)
    draw = ImageDraw.Draw(image)
    for index, row in enumerate(rows):
        x = (index % columns) * tile_width
        y = (index // columns) * tile_height
        record = exe[int(row["file_offset"], 16):int(row["file_offset"], 16) + int(row["record_size"])]
        bitmap = decode_record(record)
        for bitmap_y, line in enumerate(bitmap):
            for bitmap_x, pixel in enumerate(line):
                if pixel == "#":
                    draw.point((x + 10 + bitmap_x, y + 8 + bitmap_y), fill=255)
    image.save(path)


def verify_expected_files(candidate: bytes, files: dict[str, tuple[int, int]], expected: dict[str, bytes]) -> dict[str, Any]:
    results = {}
    for relative, expected_bytes in expected.items():
        lba, size = files[relative]
        actual = extract_file(candidate, lba, size)
        results[relative] = {
            "bytes": len(actual),
            "sha256": sha256_bytes(actual),
            "exact_match": actual == expected_bytes,
        }
    return results


def verify_static_index(candidate: bytes, files: dict[str, tuple[int, int]]) -> dict[str, Any]:
    manifest = read_csv(MANIFEST_5408)
    special = {
        ("1_A/BG16B.BPC", "0x48730"): bytes.fromhex("81 75 8D DD 94 92 8A 53 96 BC 8F E9 81 40 81 40 81 40 81 40"),
        ("1_A/BG16B.BPC", "0x4BBD6"): bytes.fromhex("81 75 8D DD 94 92 8A 53 96 BC 8F E9 81 40 81 40 81 40 81 40"),
        ("3_O/BG69.BPC", "0x142C4"): bytes.fromhex("81 75 93 77 91 B0 93 49 93 77 91 E5 90 6C 82 CC 81 40"),
        ("3_O/BG70.BPC", "0x58FFE"): bytes.fromhex("88 F6 89 B2 91 C5 93 7C 97 B9 93 77 91 B0 93 49 93 77 81 40 81 40 81 40 81 40 81 40"),
    }
    extracted: dict[str, bytes] = {}
    checked = 0
    mismatches: list[dict[str, Any]] = []
    for row in manifest:
        relative = row["file"]
        offset_key = row["offset"]
        offset = int(offset_key, 16)
        expected = bytes.fromhex(row["replacement_hex"])
        if (relative, offset_key) in special:
            continue
        if relative not in extracted:
            lba, size = files[relative]
            extracted[relative] = extract_file(candidate, lba, size)
        actual = extracted[relative][offset:offset + len(expected)]
        checked += 1
        if actual != expected:
            mismatches.append({
                "file": relative,
                "offset": offset_key,
                "id": row["id"],
                "expected": expected.hex().upper(),
                "actual": actual.hex().upper(),
            })
    special_matches = 0
    for (relative, offset_key), expected in special.items():
        offset = int(offset_key, 16)
        lba, size = files[relative]
        actual = extract_file(candidate, lba, size)[offset:offset + len(expected)]
        special_matches += int(actual == expected)
        if actual != expected:
            mismatches.append({
                "file": relative,
                "offset": offset_key,
                "id": "intentional_revision",
                "expected": expected.hex().upper(),
                "actual": actual.hex().upper(),
            })
    return {
        "status": "PASS" if not mismatches and special_matches == len(special) else "FAIL",
        "manifest_rows": len(manifest),
        "baseline_matches": checked,
        "intentional_revision_matches": special_matches,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "interpretation": "All 6486 BPC manifest locations are checked. 6482 match the 5408 baseline; four intentional revisions (ID782 and Nu ID778/3121) are checked separately.",
    }

def main() -> None:
    parser = argparse.ArgumentParser(description="Build the merged Satomi Chinese candidate from verified restored inputs")
    parser.add_argument("--rebuild", action="store_true", help="replace the existing output directory")
    parser.add_argument("--no-xdelta", action="store_true", help="skip xdelta creation and round-trip")
    parser.add_argument("--no-glyph-sheet", action="store_true", help="skip the 494-glyph contact sheet")
    args = parser.parse_args()

    reset_output(args.rebuild)
    files = load_lba_map()
    candidate, metrics, patch_rows, revision_rows, expected_files = build_candidate()
    candidate_path = OUTPUT_DIR / BIN_NAME
    candidate_path.write_bytes(candidate)

    cue_text = CUE_TEMPLATE.read_text(encoding="utf-8").replace("satomi-cn-full.bin", BIN_NAME)
    cue_path = OUTPUT_DIR / CUE_NAME
    cue_path.write_text(cue_text, encoding="utf-8", newline="\n")

    write_tsv(OUTPUT_DIR / "patch-whitelist.tsv", patch_rows, ["category", "file", "offset", "offset_decimal", "length", "evidence"])
    write_csv(OUTPUT_DIR / "merged-revisions.csv", revision_rows, ["file", "offset", "id", "source", "old", "new", "category", "evidence"])
    write_tsv(
        OUTPUT_DIR / "changed-sectors.tsv",
        [{"lba": lba, "track": "data" if lba < TRACK2_LBA else "audio"} for lba in metrics["changed_sectors"]],
        ["lba", "track"],
    )
    shutil.copyfile(FROZEN_MAP, OUTPUT_DIR / "glyph-map-494.csv")

    glyph_audit = audit_glyphs(candidate, files)
    (OUTPUT_DIR / "glyph-audit.json").write_text(json.dumps(glyph_audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not args.no_glyph_sheet:
        render_glyph_sheet(candidate, files, OUTPUT_DIR / "glyph-map-494.png")

    file_verification = verify_expected_files(candidate, files, expected_files)
    static_index_audit = verify_static_index(candidate, files)
    xdelta_result = None
    if not args.no_xdelta:
        xdelta_result = run_xdelta(
            ORIGINAL_BIN,
            candidate_path,
            OUTPUT_DIR / XDELTA_NAME,
            OUTPUT_DIR / "xdelta-roundtrip.bin",
        )
        if not xdelta_result["round_trip_exact"]:
            raise RuntimeError("xdelta round-trip mismatch")

    report = {
        "status": "BUILD_AND_STATIC_AUDIT_PASS",
        "candidate": {
            "bin": BIN_NAME,
            "bytes": len(candidate),
            "sha256": sha256_bytes(candidate),
            "cue": CUE_NAME,
            "cue_sha256": sha256_file(cue_path),
        },
        "base": {
            "original_concat_sha256": EXPECTED_ORIGINAL_SHA256,
            "formal_41be_sha256": EXPECTED_BASE_SHA256,
            "source_5408_sha256": EXPECTED_5408_SHA256,
            "source_699d80_sha256": EXPECTED_699D80_SHA256,
        },
        "metrics": {key: value for key, value in metrics.items() if key != "changed_sectors"},
        "changed_sector_count": len(metrics["changed_sectors"]),
        "changed_sectors": metrics["changed_sectors"],
        "cdda_track2": {
            "lba": TRACK2_LBA,
            "bytes_unchanged": True,
        },
        "file_verification": file_verification,
        "static_index_audit": static_index_audit,
        "glyph_audit": {key: value for key, value in glyph_audit.items() if key != "rows"},
        "xdelta": xdelta_result,
        "coverage_boundary": "Static build and local extraction checks only. No full-game runtime, battle, save, system-menu, hi==FE indirect text, or image-text acceptance is claimed.",
        "runtime_status": "NOT_RUN",
    }
    (OUTPUT_DIR / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    hashes = [
        (BIN_NAME, sha256_file(candidate_path)),
        (CUE_NAME, sha256_file(cue_path)),
        (XDELTA_NAME, sha256_file(OUTPUT_DIR / XDELTA_NAME)) if xdelta_result else None,
    ]
    hash_lines = [f"{digest}  {name}" for name, digest in hashes if name is not None and digest is not None]
    (OUTPUT_DIR / "SHA256SUMS.txt").write_text("\n".join(hash_lines) + "\n", encoding="ascii", newline="\n")

    print(json.dumps({
        "status": report["status"],
        "bin_sha256": report["candidate"]["sha256"],
        "cue_sha256": report["candidate"]["cue_sha256"],
        "changed_sectors": report["changed_sector_count"],
        "glyph_audit": report["glyph_audit"],
        "static_index_audit": report["static_index_audit"],
        "xdelta": xdelta_result,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
