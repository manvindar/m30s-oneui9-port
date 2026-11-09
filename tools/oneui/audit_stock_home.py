#!/usr/bin/env python3
"""Read-only donor Home audit. Writes host evidence only; never calls a device.

Uses the existing uncompressed Samsung EROFS reader and caller-selected Android
SDK tools. Every donor APK is read to identify its actual manifest package;
only Home and Weather are retained. Output directory must not already exist.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import tempfile

from erofs import Erofs


HOME = "com.sec.android.app.launcher"
WEATHER = "com.sec.android.daemonapp"
MISSING = ("com.sec.android.app.sbrowser", "com.samsung.android.app.notes",
           "com.google.android.googlequicksearchbox")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True,
                          timeout=120).stdout


def metadata(path, inode):
    return {"path": path, "size": inode.size, "mode": oct(inode.mode),
            "uid": inode.uid, "gid": inode.gid,
            "xattrs": {k: v.decode(errors="replace")
                       for k, v in inode.xattrs.items()}}


def resource_files(resources):
    """Resolve renamed archive members from the resource table, not filenames."""
    result = {}
    current = None
    for line in resources.splitlines():
        match = re.match(r"\s*resource (0x[0-9a-f]+) (\S+)", line)
        if match:
            current = match.group(2)
        elif current:
            match = re.search(r"\(file\) (\S+) type=XML", line)
            if match:
                result.setdefault(current, []).append(match.group(1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donor", type=Path, required=True)
    parser.add_argument("--aapt2", required=True)
    parser.add_argument("--apksigner", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--providers", type=Path,
                        help="Previously saved parent widget-provider dump")
    parser.add_argument("--receipt", type=Path,
                        help="Previously saved parent image-build receipt")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    image = Erofs(args.donor)
    report = {"scope": "Host static audit; device runtime unverified",
              "donor": str(args.donor.resolve()), "apk_inventory": [],
              "selected_packages": {}, "launcher_configuration": []}
    with tempfile.TemporaryDirectory(prefix="stock-home-inventory-") as scratch:
        apk = Path(scratch) / "original.apk"
        for path, inode in image.walk():
            if not stat.S_ISREG(inode.mode):
                continue
            if path.endswith(".apk"):
                data = image.read(inode)
                if len(data) != inode.size:
                    raise ValueError(f"Incomplete donor read: {path}")
                apk.write_bytes(data)
                package = run(args.aapt2, "dump", "packagename", str(apk)).strip()
                entry = {**metadata(path, inode), "package": package,
                         "sha256": digest(data)}
                report["apk_inventory"].append(entry)
                if package not in (HOME, WEATHER):
                    continue
                if package in report["selected_packages"]:
                    raise ValueError(f"Ambiguous duplicate: {package}")
                saved = args.out / Path(path).name
                saved.write_bytes(data)
                badging = run(args.aapt2, "dump", "badging", str(saved))
                manifest = run(args.aapt2, "dump", "xmltree", str(saved),
                               "--file", "AndroidManifest.xml")
                cert = run(args.apksigner, "verify", "--print-certs", str(saved))
                resources = run(args.aapt2, "dump", "resources", str(saved))
                for kind, value in (("badging", badging), ("manifest", manifest),
                                    ("cert", cert)):
                    (args.out / f"{package}.{kind}.txt").write_text(value)
                cert_match = re.search(r"certificate SHA-256 digest: (\w+)", cert)
                report["selected_packages"][package] = {
                    **entry, "badging": badging.splitlines()[0],
                    "signature_verified": True,
                    "signer_sha256": cert_match.group(1) if cert_match else None,
                    "manifest_sha256": digest(manifest.encode()),
                    "resources_sha256": digest(resources.encode()),
                    "declared_library_blocks": re.findall(
                        r"E: uses-library[^\n]*\n(?:[^\n]*A:[^\n]*\n)+", manifest)}
                if package == HOME:
                    mappings = resource_files(resources)
                    report["workspace_resources"] = {}
                    for key in ("xml/default_workspace", "xml/default_workspace_homeonly",
                                "xml/default_front_workspace", "xml/default_land_workspace",
                                "xml/default_application_order"):
                        members = mappings.get(key, [])
                        if not members:
                            raise ValueError(f"Missing expected donor resource: {key}")
                        report["workspace_resources"][key] = []
                        for member in members:
                            text = run(args.aapt2, "dump", "xmltree", str(saved),
                                       "--file", member)
                            name = f"{key.split('/')[-1]}-{Path(member).stem}.txt"
                            (args.out / name).write_text(text)
                            report["workspace_resources"][key].append({
                                "member": member, "dump": name,
                                "dump_sha256": digest(text.encode())})
            elif path.endswith(("default-permissions-com.sec.android.app.launcher.xml",
                                "privapp-permissions-com.sec.android.app.launcher.xml")):
                data = image.read(inode)
                (args.out / Path(path).name).write_bytes(data)
                report["launcher_configuration"].append({
                    **metadata(path, inode), "sha256": digest(data)})
    if set(report["selected_packages"]) != {HOME, WEATHER}:
        raise ValueError("Required original Home/Weather missing")
    found = {x["package"] for x in report["apk_inventory"]}
    report["additional_apps_in_donor_apks"] = {p: p in found for p in MISSING}
    if args.providers:
        data = args.providers.read_bytes()
        packages = re.findall(r"cmp:ComponentInfo\{([^/]+)/", data.decode())
        report["saved_widget_providers"] = {
            "source": str(args.providers.resolve()), "sha256": digest(data),
            "package_counts": dict(sorted(Counter(packages).items()))}
    if args.receipt:
        data = args.receipt.read_bytes()
        receipt = json.loads(data)
        report["saved_image_receipt"] = {
            "source": str(args.receipt.resolve()), "sha256": digest(data),
            "image_sha256": receipt["sha256"],
            "image_free_bytes": receipt["image_free_bytes"]}
    report["apk_count"] = len(report["apk_inventory"])
    (args.out / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"apk_count": report["apk_count"],
                      "additional_apps_in_donor_apks": report["additional_apps_in_donor_apks"],
                      "output": str(args.out.resolve())}, indent=2))


if __name__ == "__main__":
    main()
