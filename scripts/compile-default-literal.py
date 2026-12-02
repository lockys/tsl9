"""Compile the four observed default bytes for full-image assembly."""
from pathlib import Path
import subprocess


def compile_literal(clang, out, mode, reader):
    source = Path(__file__).resolve().parents[1] / "experiments/tsl9-default-payload-literal/literal.c"
    obj = out / ("default-literal-" + mode + ".o")
    language = {"c": "c", "cpp": "c++"}[mode]
    subprocess.run([clang, "--target=riscv32-unknown-elf", "-march=rv32imac", "-mabi=ilp32",
                    "-ffreestanding", "-x", language, "-c", source, "-o", obj], check=True)
    elf = reader(obj)
    section = elf.byname[".literal_1a69c"]
    if section["size"] != 4 or section["type"] != 1 or section["flags"] & 7 != 2 or elf.relocations:
        raise ValueError("Unexpected default literal section")
    return elf.data(section)
