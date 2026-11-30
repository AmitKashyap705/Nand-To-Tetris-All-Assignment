import sys

COMP = {
    "0": "0101010", "1": "0111111", "-1": "0111010", "D": "0001100",
    "A": "0110000", "!D": "0001101", "!A": "0110001", "-D": "0001111",
    "-A": "0110011", "D+1": "0011111", "A+1": "0110111", "D-1": "0001110",
    "A-1": "0110010", "D+A": "0000010", "D-A": "0010011", "A-D": "0000111",
    "D&A": "0000000", "D|A": "0010101",
    "M": "1110000", "!M": "1110001", "-M": "1110011", "M+1": "1110111",
    "M-1": "1110010", "D+M": "1000010", "D-M": "1010011", "M-D": "1000111",
    "D&M": "1000000", "D|M": "1010101",
}
DEST = {"": "000", "M": "001", "D": "010", "MD": "011",
        "A": "100", "AM": "101", "AD": "110", "AMD": "111"}
JUMP = {"": "000", "JGT": "001", "JEQ": "010", "JGE": "011",
        "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111"}

SYMBOLS = {"SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
           "SCREEN": 16384, "KBD": 24576}
for i in range(16):
    SYMBOLS["R%d" % i] = i


def clean(line):
    return line.split("//")[0].replace(" ", "").replace("\t", "").strip()


def first_pass(lines, symbols, warnings):
    rom = 0
    for n, raw in enumerate(lines, 1):
        line = clean(raw)
        if not line:
            continue
        if line.startswith("("):
            if not line.endswith(")") or len(line) < 3:
                continue
            label = line[1:-1]
            if label in symbols and label not in SYMBOLS:
                warnings.append("Line %d: warning: label (%s) defined twice" % (n, label))
            symbols[label] = rom
        else:
            rom += 1


def encode_c(line):
    dest, jump = "", ""
    body = line
    if "=" in body:
        dest, body = body.split("=", 1)
    if ";" in body:
        body, jump = body.split(";", 1)
    if dest not in DEST:
        raise ValueError("invalid destination '%s'" % dest)
    if body not in COMP:
        raise ValueError("invalid computation '%s'" % body)
    if jump not in JUMP:
        raise ValueError("invalid jump '%s'" % jump)
    return "111" + COMP[body] + DEST[dest] + JUMP[jump]


def second_pass(lines, symbols, errors):
    out = []
    next_var = 16
    for n, raw in enumerate(lines, 1):
        line = clean(raw)
        if not line:
            continue
        if line.startswith("("):
            if not line.endswith(")") or len(line) < 3:
                errors.append("Line %d: invalid label" % n)
            continue
        try:
            if line.startswith("@"):
                sym = line[1:]
                if not sym:
                    raise ValueError("empty A-instruction")
                if sym.isdigit():
                    val = int(sym)
                else:
                    if sym[0].isdigit():
                        raise ValueError("invalid symbol '%s'" % sym)
                    if sym not in symbols:
                        symbols[sym] = next_var
                        next_var += 1
                    val = symbols[sym]
                if val > 32767:
                    raise ValueError("address %d out of range" % val)
                out.append(format(val, "016b"))
            else:
                out.append(encode_c(line))
        except ValueError as e:
            errors.append("Line %d: invalid instruction (%s): %s" % (n, e, raw.strip()))
    return out


def main():
    if len(sys.argv) != 2 or not sys.argv[1].endswith(".asm"):
        print("usage: python assembler.py File.asm")
        sys.exit(1)
    path = sys.argv[1]
    with open(path) as f:
        lines = f.read().splitlines()

    symbols = dict(SYMBOLS)
    warnings, errors = [], []
    first_pass(lines, symbols, warnings)
    labels = {k: v for k, v in symbols.items() if k not in SYMBOLS}
    code = second_pass(lines, symbols, errors)

    for w in warnings:
        print(w)
    if errors:
        for e in errors:
            print(e)
        print("Assembly failed: %d error(s), no .hack file written." % len(errors))
        sys.exit(1)

    out_path = path[:-4] + ".hack"
    with open(out_path, "w") as f:
        f.write("\n".join(code) + "\n")

    with open("symbols.txt", "w") as f:
        for name, addr in labels.items():
            f.write("%s %d\n" % (name, addr))
    print("Wrote %s (%d instructions) and symbols.txt" % (out_path, len(code)))


if __name__ == "__main__":
    main()
