"""Fetch a pinned Zellij binary for ephemeral CI workers. Never runs at application startup."""

import argparse
import hashlib
import io
from pathlib import Path, PurePosixPath
import platform
import tarfile
import urllib.request
import zipfile

RELEASE = "https://github.com/zellij-org/zellij/releases/download/v0.44.3/"
BINARIES = {
    ("Linux", "x86_64"): ("zellij-x86_64-unknown-linux-musl.tar.gz",
                         "0f7c346788627f506c0a28296517768633cff24fc822a739f8264b640ecad751"),
    ("Linux", "arm64"): ("zellij-aarch64-unknown-linux-musl.tar.gz",
                        "15e6534d42644d66973d136c590c49739dcfd6a1a2a0d3d917973f16c81b45fb"),
    ("Darwin", "x86_64"): ("zellij-x86_64-apple-darwin.tar.gz",
                          "59f803faa32cd4e5f316f0dc2d3b7a5530a72553e38ad939286471848a418eeb"),
    ("Darwin", "arm64"): ("zellij-aarch64-apple-darwin.tar.gz",
                         "b6acf83a7739cf5f0f4e9bd47709642d4d98acbbf8c34d4a12c6e706f531da61"),
    ("Windows", "x86_64"): ("zellij-x86_64-pc-windows-msvc.zip",
                           "45f25febb588d36f499232b3ba80a9edcde3b3a2a85bebb105a82457b0ca6aef"),
}


def read_binary(asset, digest, archive):
    if hashlib.sha256(archive).hexdigest() != digest:
        raise ValueError(f"Wrong digest for {asset}")
    if asset.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
            member, = [f for f in bundle.namelist() if PurePosixPath(f).name == "zellij.exe"]
            return "zellij.exe", bundle.read(member)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as bundle:
        member, = [m for m in bundle if m.isfile() and PurePosixPath(m.name).name == "zellij"]
        return "zellij", bundle.extractfile(member).read()


def download(folder):
    arch = platform.machine().lower()
    cpu = {"amd64": "x86_64", "aarch64": "arm64"}.get(arch, arch)
    asset, digest = BINARIES[platform.system(), cpu]
    with urllib.request.urlopen(RELEASE + asset, timeout=45) as response:
        name, binary = read_binary(asset, digest, response.read(32 * 1024 * 1024))
    folder.mkdir(parents=True, exist_ok=True)
    program = folder / name
    with program.open("xb") as output:
        output.write(binary)
    program.chmod(0o755)
    print("Verified", asset, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    download(parser.parse_args().folder)
