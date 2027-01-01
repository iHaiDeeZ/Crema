# List an RPX/RPL's imported functions per library (.fimport_<lib>/.dimport_<lib> sections via the symbol table).
# usage: python scripts/rpx-imports.py <file.rpx> [library, e.g. padscore]  (Pro Controller support = padscore WPADEnableURCC)
import struct, sys, zlib

def sections(data):
    shoff, = struct.unpack_from(">I", data, 0x20)
    shentsize, shnum, shstrndx = struct.unpack_from(">HHH", data, 0x2E)
    out = []
    for i in range(shnum):
        name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from(">IIIIIIIIII", data, shoff + i * shentsize)
        raw = data[off:off + size] if typ != 8 else b""  # SHT_NOBITS
        if flags & 0x08000000 and raw:  # SHF_RPL_ZLIB
            raw = zlib.decompress(raw[4:])
        out.append(dict(name=name, type=typ, flags=flags, addr=addr, data=raw, link=link, entsize=entsize))
    strtab = out[shstrndx]["data"]
    for s in out:
        s["sname"] = strtab[s["name"]:strtab.index(b"\0", s["name"])].decode()
    return out

def imports(path):
    data = open(path, "rb").read()
    secs = sections(data)
    result = {}
    for s in secs:
        if s["type"] != 2:  # SHT_SYMTAB
            continue
        names = secs[s["link"]]["data"]
        for k in range(0, len(s["data"]), 16):
            st_name, value, size, info, other, shndx = struct.unpack_from(">IIIBBH", s["data"], k)
            if shndx == 0 or shndx >= len(secs):
                continue
            target = secs[shndx]["sname"]
            if target.startswith(".fimport_") or target.startswith(".dimport_"):
                sym = names[st_name:names.index(b"\0", st_name)].decode()
                result.setdefault(target, set()).add(sym)
    return result

imp = imports(sys.argv[1])
flt = sys.argv[2] if len(sys.argv) > 2 else None
for lib in sorted(imp):
    syms = sorted(imp[lib])
    if flt:
        if not lib.endswith(flt):
            continue
    print(f"{lib} ({len(syms)}): {' '.join(syms)}")
