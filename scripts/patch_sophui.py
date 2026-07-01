#!/usr/bin/env python3
"""
Patch SophUI binary: rename button "进入内嵌终端" → "aⁿ Claude Code"

Requirements:
  - upx (apt install upx-ucl)
  - SophUI binary at /bm_services/SophonHDMI/SophUI

Usage:
  python3 patch_sophui.py [--dry-run] [--name "An Claude Code"]

Backups are automatically created at:
  /bm_services/SophonHDMI/SophUI.bak  (first backup only)
  /bm_services/SophonHDMI/SophUI.bak2 (each run)
"""

import os
import shutil
import subprocess
import sys
import argparse

SOPHUI_PATH = "/bm_services/SophonHDMI/SophUI"
SOPHUI_BAK = "/bm_services/SophonHDMI/SophUI.bak"
SOPHUI_BAK2 = "/bm_services/SophonHDMI/SophUI.bak2"
UNPACKED = "/tmp/SophUI_patched"

OLD_STR = "进入内嵌终端".encode("utf-8")  # 18 bytes

# Patch definitions: (content_offset, total_space, has_length_prefix, length_offset)
PATCHES = [
    # Patch 0: simple C string, 18B content + 4B null padding = 22B total
    {"content_offset": 0x6d1b8, "total_space": 22, "has_length_prefix": False},
    # Patch 1: length-prefixed string, length at offset-2 (LE uint16)
    {"content_offset": 0x1d8178, "total_space": 25, "has_length_prefix": True, "length_offset": 0x1d8176},
]


def main():
    parser = argparse.ArgumentParser(description="Patch SophUI button text")
    parser.add_argument("--dry-run", action="store_true", help="Print what would be done")
    parser.add_argument("--name", default="aⁿ Claude Code", help="New button label (default: 'aⁿ Claude Code')")
    args = parser.parse_args()

    new_str = args.name.encode("utf-8")
    print(f"Patch: '{OLD_STR.decode()}' ({len(OLD_STR)} bytes) → '{args.name}' ({len(new_str)} bytes)")

    # Validate lengths
    for i, p in enumerate(PATCHES):
        if len(new_str) > p["total_space"]:
            print(f"ERROR: new string too long for patch {i} ({len(new_str)} > {p['total_space']})")
            sys.exit(1)

    if args.dry_run:
        print("Dry run — no changes made.")
        return

    # Step 1: Backup
    if not os.path.exists(SOPHUI_BAK):
        print(f"[1/5] Creating first backup: {SOPHUI_BAK}")
        shutil.copy2(SOPHUI_PATH, SOPHUI_BAK)
    else:
        print(f"[1/5] First backup exists: {SOPHUI_BAK}")
    print(f"      Creating run backup: {SOPHUI_BAK2}")
    shutil.copy2(SOPHUI_PATH, SOPHUI_BAK2)

    # Step 2: Copy to tmp
    print("[2/5] Copying to temp...")
    shutil.copy2(SOPHUI_PATH, UNPACKED)

    # Step 3: Unpack UPX
    print("[3/5] Unpacking UPX...")
    r = subprocess.run(["upx", "-d", UNPACKED], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"  ERROR: UPX unpack failed:\n{r.stderr}")
        sys.exit(1)
    print("  Unpacked OK")

    # Step 4: Apply patches
    print("[4/5] Applying patches...")
    with open(UNPACKED, "r+b") as f:
        for i, p in enumerate(PATCHES):
            f.seek(p["content_offset"])
            original = f.read(len(OLD_STR))
            if original != OLD_STR:
                # Check if already patched
                f.seek(p["content_offset"])
                existing = f.read(len(new_str))
                if existing == new_str:
                    print(f"  Patch {i}: already applied, skipping")
                    continue
                print(f"  WARNING patch {i}: unexpected content at 0x{p['content_offset']:x}")
                print(f"    expected: {OLD_STR.hex()}")
                print(f"    found:    {original[:min(16,len(original))].hex()}")

            pad_len = p["total_space"] - len(new_str)
            f.seek(p["content_offset"])
            f.write(new_str + b"\x00" * pad_len)
            print(f"  Patch {i}: 0x{p['content_offset']:x} — {len(new_str)}B + {pad_len}B nulls")

            if p["has_length_prefix"]:
                f.seek(p["length_offset"])
                f.write(len(new_str).to_bytes(2, "little"))
                print(f"           length prefix 0x{p['length_offset']:x}: {len(OLD_STR)} → {len(new_str)}")

    # Step 5: Repack
    print("[5/5] Repacking with UPX...")
    r = subprocess.run(["upx", UNPACKED], capture_output=True, text=True)
    shutil.copy2(UNPACKED, SOPHUI_PATH)
    if r.returncode == 0:
        print("  Repacked OK")
    else:
        print(f"  WARNING: UPX repack failed, using unpacked version ({os.path.getsize(SOPHUI_PATH)} bytes)")

    print(f"\nDone. Backup: {SOPHUI_BAK}, {SOPHUI_BAK2}")
    print("Restart with: sudo pkill -f SophUI")


if __name__ == "__main__":
    main()
