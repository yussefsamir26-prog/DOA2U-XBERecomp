#!/usr/bin/env python3
"""Write the headers the recompiler normally generates, so the host code can be compile checked
without the game's XBE.

The real build runs xbe_recomp on assets/<xbe>, which writes image_symbols.h, x86_recomp_shared.h
and hook_exports.h from the XBE and the config. Nothing in those headers needs the XBE itself: the
addresses come from config/game.toml (xbe_symbols wrote them there) and the layouts from
sdk/xdk/<build>/layout.toml. This writes equivalents of them with the same macro shapes as
sdk/tools/recomp/codegen_emit.cpp, so clang can type check the runtime and the game's src.

The addresses here are only as good as the config, and a symbol left at 0 gets the same placeholder
the recompiler gives it. That is fine for a syntax check and is NOT a build: no recompiled code
exists, and the exe still needs the real XBE.
"""

import argparse
import os
import re
import sys


def read_toml_tables(path):
    """The small subset of TOML these configs use: [section] headers and key = value lines."""
    tables = {}
    current = tables
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            m = re.fullmatch(r"\[([A-Za-z0-9_.]+)\]", line)
            if m:
                current = tables.setdefault(m.group(1), {})
                continue
            m = re.fullmatch(r"([A-Za-z0-9_]+)\s*=\s*(.+)", line)
            if not m:
                continue
            value = m.group(2).strip()
            if value.startswith('"') or value.startswith("'"):
                current[m.group(1)] = value.strip("\"'")
            elif value.startswith("["):
                current[m.group(1)] = value
            else:
                try:
                    current[m.group(1)] = int(value, 0)
                except ValueError:
                    current[m.group(1)] = value
    return tables


def sub_names(*roots):
    """Every sub_XXXXXXXX the sources name, so the shared header declares what they call."""
    found = set()
    pattern = re.compile(r"\bsub_[0-9A-Fa-f]{8}\b")
    for root in roots:
        for base, _dirs, files in os.walk(root):
            for name in files:
                if not name.endswith((".cpp", ".h")):
                    continue
                with open(os.path.join(base, name), encoding="utf-8", errors="replace") as f:
                    found.update(pattern.findall(f.read()))
    return sorted(found)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.dirname(os.path.dirname(here))
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(repo, "build-check", "generated"))
    ap.add_argument("--config", default=os.path.join(repo, "config", "game.toml"))
    ap.add_argument("--xdk", default=os.path.join(repo, "sdk", "xdk"))
    args = ap.parse_args()

    config = read_toml_tables(args.config)
    xbe = config.get("xbe", {})
    build = xbe.get("xdk")
    layout = {}
    if build is not None:
        layout_path = os.path.join(args.xdk, str(build), "layout.toml")
        if not os.path.exists(layout_path):
            sys.exit("xdk %s: %s does not exist" % (build, layout_path))
        layout.update(read_toml_tables(layout_path).get("layout", {}))
    layout.update(config.get("layout", {}))

    os.makedirs(args.out, exist_ok=True)

    # image_symbols.h, as codegen_emit.cpp writes it
    symbols = "#pragma once\n"
    symbols += '#define IMAGE_XBE "%s"\n' % os.path.basename(str(xbe.get("path", "game.xbe")))
    absent = 0
    named = {}
    for section in ("symbols", "data"):
        for name, va in sorted(config.get(section, {}).items()):
            if not isinstance(va, int):
                continue
            if va:
                named[name] = va
                symbols += "#define SYM_%s %08X\n#define HAS_%s 1\n" % (name, va, name)
            else:
                named[name] = 0xFFFF0000 + absent
                symbols += "#define SYM_%s %08X\n#define HAS_%s 0\n" % (name, 0xFFFF0000 + absent, name)
                absent += 1
    for name, value in sorted(layout.items()):
        if isinstance(value, int):
            symbols += "#define XDK_%s 0x%X\n" % (name, value)
    abi = config.get("abi", {})
    if abi:
        rows = ""
        for name in sorted(abi):
            locs = abi[name]
            locs = locs.strip("[]").replace('"', "").replace("'", "")
            rows += " \\\n\tX(%s%s)" % (name, "".join(", " + l.strip() for l in locs.split(",") if l.strip()))
        symbols += "#define IMAGE_ABI(X)" + rows + "\n"
    with open(os.path.join(args.out, "image_symbols.h"), "w", encoding="utf-8") as f:
        f.write(symbols)

    # x86_recomp_shared.h: the recompiler lists every function of the image; for a syntax check the
    # ones the sources name are enough
    shared = '#pragma once\n#include "cpu/x86_ops.h"\n\n'
    for name in sub_names(os.path.join(repo, "src"), os.path.join(repo, "sdk", "runtime")):
        shared += "X86_EXTERN_FUNC(%s);\n" % name
    with open(os.path.join(args.out, "x86_recomp_shared.h"), "w", encoding="utf-8") as f:
        f.write(shared)

    # hook_exports.h holds linker pragmas for the hooks, nothing a compile needs
    with open(os.path.join(args.out, "hook_exports.h"), "w", encoding="utf-8") as f:
        f.write("#pragma once\n")

    print("wrote image_symbols.h (%d symbols, %d layouts), x86_recomp_shared.h, hook_exports.h to %s"
          % (len(named), len(layout), args.out))


if __name__ == "__main__":
    main()
