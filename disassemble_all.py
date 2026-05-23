#!/usr/bin/env python3
"""Disassemble all clean .pyc files using Python 3.14's dis module."""
import dis
import marshal
import struct
import sys
import os
import pathlib
import time

EXTRACTED_DIR = "/home/home/fanrensl/extracted/fanrensl.exe_extracted"
OUTPUT_DIR = "/home/home/fanrensl/disassembly"

# PyArmor-encrypted files to skip
ENCRYPTED_FILES = {
    "run.pyc",
    "fanren.pyc",
    "__init__.pyc",  # under pyarmor_runtime_000000
}

MAGIC_3_14 = b'\x2b\x0e\x0d\x0a'  # Python 3.14 magic


def is_pyarmor_encrypted(code) -> bool:
    """Check if a code object or its constants contain PyArmor markers."""
    is_enc = any(
        (isinstance(c, tuple) and len(c) > 0 and
         (isinstance(c[0], str) and '__pyarmor__' in c[0])) or
        (isinstance(c, str) and '__pyarmor__' in c)
        for c in code.co_consts
    )
    return is_enc


def disassemble_file(pyc_path: str, out_path: str) -> bool:
    """Disassemble a single .pyc file and write output."""
    try:
        with open(pyc_path, "rb") as f:
            data = f.read()

        if len(data) < 16:
            return False

        magic = data[:4]
        if magic != MAGIC_3_14:
            return False

        # Skip header: 4 bytes magic + 4 bytes flags + 4 bytes timestamp + 4 bytes size = 16 bytes
        code = marshal.loads(data[16:])

        if is_pyarmor_encrypted(code):
            return False

        os.makedirs(os.path.dirname(out_path), exist_ok=True)

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"# Disassembly of: {pyc_path}\n")
            f.write(f"# Python 3.14 bytecode\n")
            f.write(f"# Generated: {time.ctime()}\n")
            f.write(f"# Code object: {code.co_name}\n")
            f.write(f"# File: {code.co_filename}\n\n")

            # Write constants
            f.write("# Constants:\n")
            for i, c in enumerate(code.co_consts):
                if isinstance(c, str) and len(c) > 100:
                    c = c[:100] + "..."
                f.write(f"#   {i}: {repr(c)}\n")
            f.write("\n")

            # Write names
            f.write("# Names:\n")
            for i, n in enumerate(code.co_names):
                f.write(f"#   {i}: {n}\n")
            f.write("\n")

            # Write varnames
            f.write("# Varnames:\n")
            for i, v in enumerate(code.co_varnames):
                f.write(f"#   {i}: {v}\n")
            f.write("\n")

            # Disassemble main code
            f.write("# Main bytecode:\n")
            dis.dis(code, file=f)

            # Disassemble nested code objects in constants
            for i, c in enumerate(code.co_consts):
                if hasattr(c, 'co_code'):
                    f.write(f"\n\n# --- Nested code: const[{i}] = {c.co_name} "
                            f"(file: {c.co_filename}) ---\n\n")
                    try:
                        dis.dis(c, file=f)
                    except Exception as e:
                        f.write(f"# Error disassembling: {e}\n")

        return True
    except Exception as e:
        print(f"  ERROR: {e}", file=sys.stderr)
        return False


def main():
    total = 0
    success = 0
    encrypted = 0
    failed = 0

    for root, dirs, files in os.walk(EXTRACTED_DIR):
        for fname in files:
            if not fname.endswith(".pyc"):
                continue

            # Skip encrypted files
            if fname in ENCRYPTED_FILES:
                encrypted += 1
                continue

            # Skip pyarmor runtime directory
            if "pyarmor_runtime" in root:
                encrypted += 1
                continue

            pyc_path = os.path.join(root, fname)
            rel_path = os.path.relpath(pyc_path, EXTRACTED_DIR)
            out_name = rel_path.replace(".pyc", ".pyasm")
            out_path = os.path.join(OUTPUT_DIR, out_name)

            total += 1
            if disassemble_file(pyc_path, out_path):
                success += 1
            else:
                failed += 1

    print(f"\n{'='*60}")
    print(f"Total .pyc files: {total}")
    print(f"Successfully disassembled: {success}")
    print(f"Encrypted (skipped): {encrypted}")
    print(f"Failed: {failed}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
