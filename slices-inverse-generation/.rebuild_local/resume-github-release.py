"""Resume authenticated GitHub Release transfers and verify the published asset digests."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, status, message, headers, newurl):
        return None


def signed_url(asset, token):
    address = asset["url"]
    assert urlsplit(address).hostname == "api.github.com"
    headers = {
        "Accept": "application/octet-stream",
        "Authorization": f"Bearer {token}",
        "User-Agent": "MatterGPT-release-restoration",
        "X-GitHub-Api-Version": "2022-11-28",
        "Cache-Control": "no-cache",
    }
    try:
        with build_opener(NoRedirect()).open(Request(address, headers=headers), timeout=25):
            pass
    except HTTPError as error:
        if error.code in (301, 302, 303, 307, 308):
            url = error.headers["Location"]
            parts = urlsplit(url)
            if parts.scheme == "https" and parts.hostname == "release-assets.githubusercontent.com":
                return url
        raise RuntimeError(f"GitHub asset acquisition failed with HTTP {error.code} for {asset['name']}") from None
    raise RuntimeError(f"GitHub did not return an asset redirect for {asset['name']}")


def matches(path, size, digest):
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as content:
        return hashlib.file_digest(content, "sha256").hexdigest() == digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("tag")
    parser.add_argument("destination", type=Path)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("--aria2", default="aria2c")
    parser.add_argument("--connections", type=int, default=6)
    parser.add_argument("--jobs", type=int, default=5)
    args = parser.parse_args()
    destination = args.destination.resolve(strict=True)
    document = subprocess.check_output(["gh", "api", f"repos/{args.repo}/releases/tags/{args.tag}"])
    metadata = json.loads(document)
    assert metadata["tag_name"] == args.tag and not metadata["draft"]
    args.metadata.write_bytes(document)

    token = subprocess.check_output(["gh", "auth", "token", "--hostname", "github.com"], text=True).strip()
    transfers = []
    for asset in metadata["assets"]:
        name = asset["name"]
        assert name == Path(name).name and "\n" not in name and "\r" not in name
        algo, digest = asset["digest"].split(":", 1)
        assert algo == "sha256" and len(digest) == 64
        path = destination / name
        if matches(path, asset["size"], digest):
            print(f"{name}: already verified", flush=True)
            continue
        if path.exists() and path.stat().st_size >= asset["size"] and not path.with_suffix(path.suffix + ".aria2").exists():
            reserved = path.with_suffix(path.suffix + ".failed-size-or-hash")
            assert not reserved.exists()
            path.rename(reserved)
        transfers.append((signed_url(asset, token), name))
        print(f"{name}: queued ({asset['size']:,} bytes)", flush=True)
    del token

    if transfers:
        entry = "".join(f"{url}\n  dir={destination}\n  out={name}\n" for url, name in transfers)
        status = subprocess.run([
            args.aria2, "--input-file=-", "--no-conf=true", "--continue=true",
            "--file-allocation=none", "--auto-file-renaming=false", "--max-tries=10",
            "--retry-wait=4", "--connect-timeout=20", "--timeout=50",
            f"--max-concurrent-downloads={args.jobs}", f"--split={args.connections}",
            f"--max-connection-per-server={args.connections}", "--min-split-size=4M",
            "--summary-interval=0", "--console-log-level=error", "--download-result=hide",
        ], input=entry, text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    else:
        status = 0

    failed = []
    for asset in metadata["assets"]:
        name = asset["name"]
        if matches(destination / name, asset["size"], asset["digest"].split(":", 1)[1]):
            print(f"{name}: size and GitHub SHA256 match", flush=True)
        else:
            failed.append(name)
    print(f"GitHub Release {args.tag}: {len(metadata['assets'])-len(failed)}/{len(metadata['assets'])} verified")
    if failed:
        raise SystemExit(f"aria2 exit {status}; incomplete or invalid assets: {', '.join(failed)}")


if __name__ == "__main__":
    main()
