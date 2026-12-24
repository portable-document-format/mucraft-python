"""Makes the wheel: the package with the shared library in it.

MUCRAFT_LIB names the library; without it, that is the one built in ../MuCraft.
The wheel is for this computer.

    python backend.py FOLDER ARCHIVE...

makes wheels in the folder from the archives of a release of MuCraft, one for
each platform. Needs nothing but Python.
"""

import base64
import hashlib
import os
import pathlib
import re
import sys
import sysconfig
import tarfile
import zipfile

HERE = pathlib.Path(__file__).resolve().parent


def _of(name):
    """What pyproject.toml says of the project."""
    return re.search(rf'^{name} = "(.*)"$', (HERE / "pyproject.toml").read_text("utf-8"), re.M).group(1)


def _metadata():
    lines = [
        "Metadata-Version: 2.4",
        f"Name: {_of('name')}",
        f"Version: {_of('version')}",
        f"Summary: {_of('description')}",
        "Author: Nodirbek Abdulaxadov",
        "License-Expression: MIT",
        "License-File: LICENSE",
        "License-File: THIRD_PARTY.md",
        "Project-URL: Source, https://github.com/portable-document-format/mucraft-python",
        "Project-URL: MuCraft, https://github.com/portable-document-format/MuCraft",
        f"Requires-Python: {_of('requires-python')}",
        "Description-Content-Type: text/markdown",
        "",
        (HERE / "README.md").read_text("utf-8"),
    ]
    return "\n".join(lines).encode()


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    name = {"win32": "mucraft.dll", "darwin": "libmucraft.dylib"}.get(sys.platform, "libmucraft.so")
    lib = pathlib.Path(os.environ.get("MUCRAFT_LIB") or HERE.parent / "MuCraft" / "target" / "release" / name)
    if not lib.is_file():
        raise SystemExit(f"no {lib}: cargo build --release -p mucraft-capi, in MuCraft")
    return _wheel(wheel_directory, re.sub(r"[-.]", "_", sysconfig.get_platform()), lib.name, lib.read_bytes())


def _wheel(folder, platform, name, lib):
    version = _of("version")
    tag, info = f"py3-none-{platform}", f"mucraft-{version}.dist-info"
    files = {f"mucraft/{p.name}": p.read_bytes() for p in sorted((HERE / "src" / "mucraft").iterdir()) if p.suffix == ".py" or p.name == "py.typed"}
    files[f"mucraft/{name}"] = lib
    files[f"{info}/METADATA"] = _metadata()
    files[f"{info}/WHEEL"] = f"Wheel-Version: 1.0\nGenerator: mucraft\nRoot-Is-Purelib: false\nTag: {tag}\n".encode()
    for p in ("LICENSE", "THIRD_PARTY.md"):
        files[f"{info}/licenses/{p}"] = (HERE / p).read_bytes()

    def digest(data):
        return base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()

    record = "".join(f"{n},sha256={digest(d)},{len(d)}\n" for n, d in files.items())
    files[f"{info}/RECORD"] = f"{record}{info}/RECORD,,\n".encode()
    wheel = f"mucraft-{version}-{tag}.whl"
    with zipfile.ZipFile(os.path.join(folder, wheel), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n, d in files.items():
            # The same input makes the same file.
            entry = zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0))
            entry.compress_type, entry.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(entry, d)
    return wheel


def build_sdist(sdist_directory, config_settings=None):
    raise SystemExit("there is no source distribution: the library is written in Rust, see the repository")


def _from_archive(folder, archive):
    """The wheel for the platform that an archive of a release is for."""
    name = pathlib.Path(archive).name
    platform = re.search(r"-(linux-musl|linux|win|osx)(?:-(x64|arm64))?\.(?:tar\.gz|zip)$", name)
    if not platform:
        raise SystemExit(f"{name} is not an archive of MuCraft for a platform")
    system, cpu = platform.groups()
    lib = {"win": "mucraft.dll", "osx": "libmucraft.dylib"}.get(system, "libmucraft.so")
    if name.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            data = next(z.read(n) for n in z.namelist() if n.endswith("/" + lib))
    else:
        with tarfile.open(archive) as t:
            data = next(t.extractfile(m).read() for m in t if m.name.endswith("/" + lib))
    cpu = "aarch64" if cpu == "arm64" else "x86_64"
    if system == "linux":
        # The newest version of glibc that the library asks for.
        glibc = max([17] + [int(n) for n in re.findall(rb"GLIBC_2\.(\d+)", data)])
        tag = f"manylinux_2_{glibc}_{cpu}"
    else:
        tag = {"linux-musl": f"musllinux_1_2_{cpu}", "win": "win_arm64" if cpu == "aarch64" else "win_amd64", "osx": "macosx_11_0_universal2"}[system]
    return _wheel(folder, tag, lib, data)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for made in [_from_archive(out, a) for a in sys.argv[2:]] or [build_wheel(out)]:
        print(made)
