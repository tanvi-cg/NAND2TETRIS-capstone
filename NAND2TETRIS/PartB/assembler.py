#!/usr/bin/env python3

import re
import sys
from pathlib import Path

PREDEFINED = {
    "SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
    "SCREEN": 16384, "KBD": 24576,
}
for i in range(16):
    PREDEFINED[f"R{i}"] = i

DEST = {
    "": "000", "M": "001", "D": "010", "MD": "011",
    "A": "100", "AM": "101", "AD": "110", "AMD": "111",
}
COMP = {
    "0": "0101010", "1": "0111111", "-1": "0111010",
    "D": "0001100", "A": "0110000", "!D": "0001101",
    "!A": "0110001", "-D": "0001111", "-A": "0110011",
    "D+1": "0011111", "A+1": "0110111", "D-1": "0001110",
    "A-1": "0110010", "D+A": "0000010", "D-A": "0010011",
    "A-D": "0000111", "D&A": "0000000", "D|A": "0010101",
    "M": "1110000", "!M": "1110001", "-M": "1110011",
    "M+1": "1110111", "M-1": "1110010", "D+M": "1000010",
    "D-M": "1010011", "M-D": "1000111", "D&M": "1000000",
    "D|M": "1010101",
}
JUMP = {
    "": "000", "JGT": "001", "JEQ": "010", "JGE": "011",
    "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111",
}
SYMBOL_RE = re.compile(r"^[A-Za-z_.$:][\w.$:]*$")

def clean_source(path):
    rows = []
    for line_no, raw in enumerate(path.read_text().splitlines(), 1):
        code = raw.split("//", 1)[0].strip()
        if code:
            rows.append((line_no, re.sub(r"\s+", "", code)))
    return rows

def assemble(source_path, output_path):
    rows = clean_source(source_path)
    symbols = dict(PREDEFINED)
    instructions = []
    rom = 0

    # Pass 1: labels point to the ROM address of the next instruction.
    for line_no, code in rows:
        if code.startswith("(") and code.endswith(")"):
            label = code[1:-1]
            if not SYMBOL_RE.match(label):
                raise ValueError(f"Line {line_no}: invalid label declaration")
            if label in symbols:
                raise ValueError(f"Line {line_no}: duplicate or reserved label '{label}'")
            symbols[label] = rom
        else:
            if code.startswith("(") or code.endswith(")"):
                raise ValueError(f"Line {line_no}: invalid label syntax")
            instructions.append((line_no, code))
            rom += 1

    # Pass 2: encode instructions; allocate variables from RAM address 16.
    next_variable = 16
    machine = []
    for line_no, code in instructions:
        try:
            if code.startswith("@"):
                value = code[1:]
                if not value:
                    raise ValueError("missing address")
                if value.isdigit():
                    number = int(value)
                else:
                    if not SYMBOL_RE.match(value):
                        raise ValueError("invalid symbol")
                    if value not in symbols:
                        symbols[value] = next_variable
                        next_variable += 1
                    number = symbols[value]
                if not 0 <= number <= 32767:
                    raise ValueError("A-instruction value must be 0..32767")
                bits = format(number, "016b")
            else:
                if code.count("=") > 1 or code.count(";") > 1:
                    raise ValueError("too many '=' or ';' separators")
                if "=" in code:
                    dest, rest = code.split("=", 1)
                else:
                    dest, rest = "", code
                if ";" in rest:
                    comp, jump = rest.split(";", 1)
                else:
                    comp, jump = rest, ""
                if dest not in DEST:
                    raise ValueError(f"invalid dest mnemonic '{dest}'")
                if comp not in COMP:
                    raise ValueError(f"invalid comp mnemonic '{comp}'")
                if jump not in JUMP:
                    raise ValueError(f"invalid jump mnemonic '{jump}'")
                bits = "111" + COMP[comp] + DEST[dest] + JUMP[jump]
            if len(bits) != 16:
                raise ValueError("instruction did not encode to 16 bits")
            machine.append(bits)
        except ValueError as exc:
            raise ValueError(f"Line {line_no}: {exc}") from None

    output_path.write_text("\n".join(machine) + ("\n" if machine else ""))
    print(f"Assembled {len(machine)} instructions -> {output_path}")
    return symbols

def main():
    if len(sys.argv) not in (2, 3):
        print("Usage: python3 assembler.py input.asm [output.hack]")
        raise SystemExit(2)
    source = Path(sys.argv[1])
    target = Path(sys.argv[2]) if len(sys.argv) == 3 else source.with_suffix(".hack")
    try:
        assemble(source, target)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(1)

if __name__ == "__main__":
    main()
