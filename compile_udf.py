"""Compile ANSYS Fluent UDFs using Fluent's built-in clang-cl compiler (no Visual Studio needed).

Works with Python standard library only.

Examples:
    python compile_udf.py mass_xfer_rate.c
    python compile_udf.py udf1.c udf2.c --arch 3ddp --lib myudf --headers my_header.h
    python compile_udf.py --interactive
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_FLUENT_EXE = r"I:\Program Files\ANSYS Inc\v222\fluent\ntbin\win64\fluent.exe"
VALID_ARCHES = ("2d", "2ddp", "3d", "3ddp")


def build_journal(lib_name: str, c_files: list[str], h_files: list[str], mesh_or_case: str | None) -> str:
    lines = []
    if mesh_or_case:
        lines.append(f'/file/read-case "{mesh_or_case}"')
    lines.append("/define/user-defined/use-built-in-compiler? yes")
    c_part = " ".join(f'"{f}"' for f in c_files)
    h_part = " ".join(f'"{f}"' for f in h_files) if h_files else '""'
    lines.append(f"/define/user-defined/compiled-functions compile {lib_name} yes {c_part} \"\" {h_part} \"\"")
    lines.append("/exit yes")
    return "\n".join(lines) + "\n"


def compile_udf(
    c_paths: list[Path],
    arch: str = "2ddp",
    lib_name: str = "libudf",
    h_paths: list[Path] | None = None,
    work_dir: Path | None = None,
    mesh_or_case: Path | None = None,
    fluent_exe: Path = Path(DEFAULT_FLUENT_EXE),
    keep_log: bool = True,
    clean_first: bool = False,
) -> bool:
    if not fluent_exe.exists():
        print(f"[ERROR] Fluent executable not found: {fluent_exe}")
        return False

    c_paths = [p.resolve() for p in c_paths]
    h_paths = [p.resolve() for p in (h_paths or [])]
    for p in c_paths + h_paths:
        if not p.exists():
            print(f"[ERROR] File not found: {p}")
            return False

    if work_dir is None:
        work_dir = c_paths[0].parent
    work_dir = work_dir.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)

    # Copy any external source/header files into work_dir so Fluent finds them directly
    c_names, h_names = [], []
    for p in c_paths:
        dst = work_dir / p.name
        if p != dst:
            shutil.copy2(p, dst)
        c_names.append(p.name)
    for p in h_paths:
        dst = work_dir / p.name
        if p != dst:
            shutil.copy2(p, dst)
        h_names.append(p.name)

    lib_dir = work_dir / lib_name
    if clean_first and lib_dir.exists():
        print(f"[INFO] Removing existing library folder: {lib_dir}")
        shutil.rmtree(lib_dir)

    jou_path = work_dir / f"_compile_{lib_name}.jou"
    log_path = work_dir / f"_compile_{lib_name}.log"
    mesh_str = str(mesh_or_case.resolve()) if mesh_or_case else None
    jou_path.write_text(build_journal(lib_name, c_names, h_names, mesh_str), encoding="ascii")

    print(f"[INFO] Working folder : {work_dir}")
    print(f"[INFO] Source file(s) : {', '.join(c_names)}")
    if h_names:
        print(f"[INFO] Header file(s) : {', '.join(h_names)}")
    print(f"[INFO] Solver version : {arch}")
    print(f"[INFO] Library name   : {lib_name}")
    print("[INFO] Compiling with Fluent built-in clang-cl (no Visual Studio required)...")

    cmd = [str(fluent_exe), arch, "-g", "-t1", "-i", jou_path.name, "-hidden"]
    with log_path.open("w", encoding="utf-8", errors="replace") as log_f:
        proc = subprocess.run(cmd, cwd=str(work_dir), stdout=log_f, stderr=subprocess.STDOUT)

    host_dll = lib_dir / "win64" / f"{arch}_host" / "libudf.dll"
    node_dll = lib_dir / "win64" / f"{arch}_node" / "libudf.dll"
    ok = host_dll.exists() and node_dll.exists()

    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    # Extract compiler errors/warnings (ignore harmless scons/VS probe messages)
    err_lines = [
        ln.strip() for ln in log_text.splitlines()
        if re.search(r"(: error:|: fatal error:|error C\d+|undefined reference|unresolved external)", ln, re.I)
    ]

    if jou_path.exists():
        jou_path.unlink()
    if ok and not keep_log and log_path.exists():
        log_path.unlink()

    if ok:
        print("\n[SUCCESS] UDF compiled cleanly with Fluent built-in clang-cl!")
        print(f"  Host DLL: {host_dll} ({host_dll.stat().st_size:,} bytes)")
        print(f"  Node DLL: {node_dll} ({node_dll.stat().st_size:,} bytes)")
        return True

    print(f"\n[FAILED] Compilation failed (Fluent exit code {proc.returncode}).")
    print(f"  Full log: {log_path}")
    if err_lines:
        print("\n  Key errors:")
        for ln in err_lines[:25]:
            print(f"    {ln}")
    return False


def main():
    parser = argparse.ArgumentParser(
        description="Compile ANSYS Fluent UDFs using Fluent's built-in clang-cl compiler."
    )
    parser.add_argument("sources", nargs="*", help="Path(s) to UDF .c source file(s)")
    parser.add_argument("--headers", nargs="*", default=[], help="Optional .h header file(s)")
    parser.add_argument("--arch", choices=VALID_ARCHES, default="2ddp", help="Fluent solver version (default: 2ddp)")
    parser.add_argument("--lib", default="libudf", help="Output library name (default: libudf)")
    parser.add_argument("--workdir", default=None, help="Output folder (default: folder of first .c file)")
    parser.add_argument("--case", default=None, help="Optional .msh/.cas/.cas.h5 file to load before compiling")
    parser.add_argument("--fluent", default=DEFAULT_FLUENT_EXE, help="Path to fluent.exe")
    parser.add_argument("--clean", action="store_true", help="Delete existing libudf folder before compiling")
    parser.add_argument("--interactive", action="store_true", help="Prompt interactively for inputs")
    args = parser.parse_args()

    if args.interactive or not args.sources:
        print("=== ANSYS Fluent Built-in UDF Compiler (clang-cl) ===")
        src_in = input("Path to .c file(s) (comma-separated): ").strip().strip('"')
        if not src_in:
            print("[ERROR] No source file provided.")
            sys.exit(1)
        args.sources = [s.strip().strip('"') for s in src_in.split(",") if s.strip()]
        arch_in = input(f"Solver version {VALID_ARCHES} [{args.arch}]: ").strip()
        if arch_in in VALID_ARCHES:
            args.arch = arch_in
        lib_in = input(f"Library name [{args.lib}]: ").strip()
        if lib_in:
            args.lib = lib_in

    ok = compile_udf(
        c_paths=[Path(s) for s in args.sources],
        h_paths=[Path(h) for h in args.headers],
        arch=args.arch,
        lib_name=args.lib,
        work_dir=Path(args.workdir) if args.workdir else None,
        mesh_or_case=Path(args.case) if args.case else None,
        fluent_exe=Path(args.fluent),
        clean_first=args.clean,
    )
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
