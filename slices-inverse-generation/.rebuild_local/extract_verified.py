"""Extract checksum-verified archives after checking member paths and types."""

import argparse
import posixpath
import shutil
import stat
import tarfile
import zipfile
from pathlib import Path, PurePosixPath


def safe_path(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ValueError(f"unsafe archive path {value!r}")
    return path


def zip_extract(source, destination):
    with zipfile.ZipFile(source) as archive:
        members = archive.infolist()
        files = {}
        for item in members:
            path = safe_path(item.filename)
            mode = stat.S_IFMT(item.external_attr >> 16)
            if mode not in (0, stat.S_IFREG, stat.S_IFDIR) or item.flag_bits & 1:
                raise ValueError(f"unsupported ZIP member {item.filename!r}")
            if not item.is_dir() and path in files:
                raise ValueError(f"duplicate ZIP file {item.filename!r}")
            if not item.is_dir():
                files[path] = item.file_size
        prepare(destination, sum(files.values()))
        archive.extractall(destination)
    return len(files)


def tar_extract(source, destination):
    with tarfile.open(source, "r:*") as archive:
        members = archive.getmembers()
        entries = {}
        links = set()
        for item in members:
            path = safe_path(item.name)
            if not (item.isfile() or item.isdir() or item.issym()):
                raise ValueError(f"unsupported tar member {item.name!r}: {item.type!r}")
            if path in entries:
                raise ValueError(f"duplicate tar member {item.name!r}")
            if item.issym():
                if PurePosixPath(item.linkname).is_absolute():
                    raise ValueError(f"absolute tar link {item.name!r}")
                safe_path(posixpath.normpath(str(path.parent / item.linkname)))
                links.add(path)
            entries[path] = item
        for path in entries:
            if links.intersection(path.parents):
                raise ValueError(f"tar member lies under a symlink: {path}")
        files = [item for item in entries.values() if item.isfile()]
        prepare(destination, sum(item.size for item in files))
        archive.extractall(destination, members=members, filter="data")
    return len(files)


def prepare(destination, size):
    free = shutil.disk_usage(destination.parent).free
    if size > free:
        raise OSError(f"archive requires {size:,} bytes, {free:,} bytes are free")
    destination.mkdir(mode=0o700)
    print(f"Uncompressed regular file bytes: {size:,}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    source = args.archive
    extract = zip_extract if source.suffix.lower() == ".zip" else tar_extract
    print(f"{source.name}: {extract(source, args.destination):,} regular files extracted")


if __name__ == "__main__":
    main()
