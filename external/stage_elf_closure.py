"""Stage and verify a Linux formula's ELF closure, leaving glibc to the host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("sysroot", type=Path)
parser.add_argument("preferred", type=Path, help="Built libraries, preferred over the SDK")
parser.add_argument("output", type=Path, help="Formula installation binary directory")
parser.add_argument("entry", nargs="+")
parser.add_argument("--patchelf", default="patchelf")
args = parser.parse_args()
root, preferred, output = (p.resolve() for p in (args.sysroot, args.preferred, args.output))
loader = root / "lib64/ld-linux-x86-64.so.2"
sdk_libraries = [root / d / "x86_64-linux-gnu" for d in ("lib", "usr/lib")]
glibc = {"ld-linux-x86-64.so.2", "libc.so.6", "libm.so.6", "libpthread.so.0",
         "libdl.so.2", "librt.so.1", "libresolv.so.2", "libutil.so.1"}
environment = {"LC_ALL": "C", "LD_TRACE_LOADED_OBJECTS": "1", "LD_WARN": "1", "LD_BIND_NOW": "1"}


def closure(path, search):
    report = subprocess.check_output([loader, "--inhibit-cache", "--library-path",
                                      ":".join(map(str, search)), path],
                                     env=environment, text=True, stderr=subprocess.STDOUT)
    if any(message in report for message in ("not found", "undefined symbol")):
        raise SystemExit(f"{path}: {report}")
    found = {}
    for line in report.splitlines():
        match = re.match(r"\s*(\S+) => (/.*?) \(0x", line)
        if match:
            name, provider = match.groups()
            if "/" in name:
                raise SystemExit(f"Invalid dependency name: {name}")
            found[name] = Path(provider).resolve()
    return found


output.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
    staging = Path(temporary)
    binary, glibc_only = staging / "binary", staging / "glibc"
    binary.mkdir()
    glibc_only.mkdir()
    providers = {}
    for entry in args.entry:
        source = preferred / entry
        providers[entry] = source
        for name, provider in closure(source, [preferred, *sdk_libraries]).items():
            if not (provider.is_relative_to(root) or provider.is_relative_to(preferred)):
                raise SystemExit(f"Dependency escaped the SDK or port output: {provider}")
            if name not in glibc:
                providers[name] = provider
    for name, provider in sorted(providers.items()):
        target = binary / name
        shutil.copy2(provider, target)
        subprocess.run([args.patchelf, "--set-rpath", "$ORIGIN", target], check=True)
    for name in glibc:
        for directory in sdk_libraries:
            candidate = directory / name
            if candidate.exists():
                (glibc_only / name).symlink_to(candidate)
                break
    for path in binary.iterdir():
        for name, provider in closure(path, [glibc_only]).items():
            if name not in glibc and not provider.is_relative_to(binary):
                raise SystemExit(f"Unexpected host provider for {name}: {provider}")
    metadata = {}
    for name, provider in sorted(providers.items()):
        path = binary / name
        metadata[name] = {
            "provider": ("sdk/" + str(provider.relative_to(root)) if provider.is_relative_to(root)
                         else "port/" + str(provider.relative_to(preferred))),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        os.replace(path, output / name)
    (output.parent / "elf-closure.json").write_text(json.dumps(metadata, indent=2) + "\n")
print(f"{len(providers)} ELF files staged in {output}. Verified all non-glibc libraries resolve locally.")
