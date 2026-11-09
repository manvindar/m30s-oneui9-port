#!/usr/bin/env python3
"""Generate Samsung Camera XML compatibility profiles from a retained camera dump.

Host-only: never talks to a phone, edits an image, or changes an APK. Inputs and
all unrelated XML bytes are preserved. See docs/oneui9/CAMERA-PROFILE.md.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET

DONOR_APK_SHA256 = "fa1b4d12272fbc8319e7b783f5b1062ca76183e945216bbe0e80c2164d3e5dbf"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def camera_metadata(text):
    """Read complete static HAL sections, never dynamic/dumpState sections."""
    cameras = {}
    header = r"^== Camera HAL device device@[^/\n]+/legacy/(\d+) [^\n]* static information: ==\n(.*?)(?=^==|\Z)"
    for match in re.finditer(header, text, re.M | re.S):
        camera_id, block = match.groups()
        if camera_id in cameras:
            raise ValueError(f"duplicate static camera {camera_id}")

        def values(key):
            found = re.search(r"^      " + re.escape(key) + r" [^\n]*\n((?:        \[[^\n]*\n)+)", block, re.M)
            if not found:
                raise ValueError(f"camera {camera_id}: missing {key}")
            return re.findall(r"\[([^\]]*)\]", found.group(1))

        streams = [item for row in values("android.scaler.availableStreamConfigurations") for item in row.split()]
        if len(streams) % 4:
            raise ValueError(f"camera {camera_id}: incomplete stream configurations")
        jpeg = []
        preview = []
        for index in range(0, len(streams), 4):
            fmt, width, height, direction = streams[index:index + 4]
            if direction != "OUTPUT":
                continue
            size = (int(width), int(height))
            if fmt == "33":  # HAL_PIXEL_FORMAT_BLOB (JPEG)
                jpeg.append(size)
            if fmt == "34":  # HAL_PIXEL_FORMAT_IMPLEMENTATION_DEFINED
                preview.append(size)
        facing = values("android.lens.facing")[0].strip()
        focal = [float(v) for row in values("android.lens.info.availableFocalLengths") for v in row.split()]
        if facing not in ("BACK", "FRONT") or not jpeg or not preview or not focal:
            raise ValueError(f"camera {camera_id}: incomplete lens/stream metadata")
        try:  # optional: absent in older dumps and test fixtures
            min_zoom = float(values("samsung.android.scaler.availableMinDigitalZoom")[0].split()[0])
        except (ValueError, IndexError):
            min_zoom = None
        cameras[camera_id] = {"facing": facing, "focal_lengths": focal, "min_zoom": min_zoom,
                              "jpeg": sorted(set(jpeg)), "preview": sorted(set(preview))}
    if not cameras:
        raise ValueError("no complete static HAL metadata")
    return cameras


def locals_by_name(data):
    root = ET.fromstring(data)
    if root.tag != "resources":
        raise ValueError("expected camera profile resources root")
    found = {}
    for node in root:
        if node.tag != "local" or not node.get("name"):
            raise ValueError("unexpected camera profile element")
        name = node.get("name")
        if name in found:
            raise ValueError(f"duplicate camera field: {name}")
        found[name] = dict(node.attrib)
    return found


def change_locals(data, changes, removals):
    """Patch only selected attributes; preserve donor formatting and other bytes."""
    before = locals_by_name(data)
    text = data.decode("utf-8")
    for name in sorted(removals):
        if name not in before:
            raise ValueError(f"missing removable camera field {name}")
        pattern = r'(?m)^[ \t]*<local\s+name="' + re.escape(name) + r'"[^>]*?/>[ \t]*\r?\n'
        text, count = re.subn(pattern, "", text)
        if count != 1:
            raise ValueError(f"ambiguous camera field {name}")
    for name, attrs in sorted(changes.items()):
        if name not in before:
            row = '    <local name="' + name + '" ' + " ".join(f'{k}="{v}"' for k, v in attrs.items()) + ' />\n'
            if text.count("</resources>") != 1:
                raise ValueError("ambiguous resources close")
            text = text.replace("</resources>", row + "</resources>")
            continue
        pattern = r'<local\s+name="' + re.escape(name) + r'"[^>]*?/>'

        def update(match):
            row = match.group()
            for key, value in attrs.items():
                if key not in before[name]:
                    raise ValueError(f"missing {name}.{key}")
                row, count = re.subn(r'\b' + re.escape(key) + r'="[^"]*"', key + '="' + value + '"', row)
                if count != 1:
                    raise ValueError(f"ambiguous {name}.{key}")
            return row

        text, count = re.subn(pattern, update, text)
        if count != 1:
            raise ValueError(f"ambiguous camera field {name}")
    result = text.encode("utf-8")
    after = locals_by_name(result)
    for name in before.keys() - changes.keys() - removals:
        if before[name] != after.get(name):
            raise ValueError(f"unrelated camera field changed: {name}")
    for name, attrs in changes.items():
        expected = dict(before.get(name, {"name": name}), **attrs)
        if after.get(name) != expected:
            raise ValueError(f"unexpected camera field change: {name}")
    return result


def sizes_for(camera):
    result = {}
    for name, ratio in (("4BY3_LARGE", 4 / 3), ("16BY9_LARGE", 16 / 9),
                        ("1BY1_LARGE", 1), ("FULL_RATIO", 19.5 / 9)):
        candidates = [s for s in camera["jpeg"] if abs(s[0] / s[1] - ratio) < 0.006]
        if not candidates:
            raise ValueError(f"missing JPEG aspect ratio {name}")
        width, height = max(candidates, key=lambda s: s[0] * s[1])
        result[name] = f"{width}x{height}"
    return result


def generate(camera_xml, floating_xml, metadata, back="0", front="1", ultrawide="50"):
    rows = locals_by_name(camera_xml)
    chosen = {}
    for role, camera_id, facing in (("back", back, "BACK"), ("front", front, "FRONT"),
                                    ("ultrawide", ultrawide, "BACK")):
        camera = metadata.get(camera_id)
        if not camera or camera["facing"] != facing:
            raise ValueError(f"{role} camera {camera_id} must face {facing}")
        if (1920, 1080) not in camera["preview"]:
            raise ValueError(f"{role} camera {camera_id} lacks 1920x1080 preview")
        chosen[role] = sizes_for(camera)
    if len({back, front, ultrawide}) != 3:
        raise ValueError("camera roles must use distinct IDs")
    if min(metadata[ultrawide]["focal_lengths"]) >= min(metadata[back]["focal_lengths"]):
        raise ValueError("ultrawide must have shorter focal length than back")

    changes = {}
    for prefix, role in (("BACK_CAMERA", "back"), ("FRONT_CAMERA", "front"), ("BACK_WIDE_CAMERA", "ultrawide")):
        for suffix, size in chosen[role].items():
            name = prefix + "_RESOLUTION_" + suffix
            if name not in rows:
                raise ValueError(f"missing donor size field {name}")
            changes[name] = {"value": size}
        default = prefix + "_PICTURE_DEFAULT_RESOLUTION"
        if default in rows:
            changes[default] = {"value": chosen[role]["4BY3_LARGE"]}

    # Apply every video snapshot size too, including disabled map entries.
    for name, attrs in rows.items():
        if "_CAMCORDER_RESOLUTION_FEATURE_MAP_" in name and "snapshot-size" in attrs:
            role = "front" if name.startswith("FRONT_") else "back"
            match = re.search(r"_(\d+)X(\d+)(?:_60FPS)?$", name)
            if not match:
                raise ValueError(f"unknown video snapshot aspect {name}")
            width, height = map(int, match.groups())
            ratios = {"4BY3_LARGE": 4 / 3, "16BY9_LARGE": 16 / 9, "1BY1_LARGE": 1, "FULL_RATIO": 19.5 / 9}
            suffix = min(ratios, key=lambda k: abs(ratios[k] - width / height))
            if abs(ratios[suffix] - width / height) > 0.006:
                raise ValueError(f"unsupported video snapshot aspect {name}")
            changes[name] = {"snapshot-size": chosen[role][suffix]}

    # Camera 50 and camera 0 both start at their own 1.0 zoom on this HAL, so the donor
    # UI builds the ultra-wide button at 1x. Recorded here; fixed by patch_camera_lens.py.
    uw_zoom, back_zoom = metadata[ultrawide]["min_zoom"], metadata[back]["min_zoom"]
    lens = {"ultrawide_min_zoom": uw_zoom, "back_min_zoom": back_zoom,
            "ui_zoom_collision": None if uw_zoom is None or back_zoom is None else uw_zoom >= back_zoom}
    # The donor flag lets a lens button swap physical cameras while recording; this
    # HAL exposes the lenses only as separate cameras, and stock M30s leaves it unset.
    changes.update({"SUPPORT_RECORDING_LENS_CHANGE": {"value": "false"},
                    "BACK_NORMAL_CAMERA_ID": {"value": back},
                    "BACK_WIDE_CAMERA_ID": {"value": ultrawide},
                    "BACK_MACRO_CAMERA_ID": {"value": "-1"},
                    "FRONT_NORMAL_CAMERA_ID": {"value": front},
                    "FRONT_WIDE_CAMERA_ID": {"value": "-1"},
                    "FRONT_CROP_FOV_CAMERA_ID": {"value": front},
                    "SUPPORT_FRONT_CAMERA_DYNAMIC_FOV": {"value": "false"},
                    "SUPPORT_SENSOR_CROP": {"value": "false"},
                    "SUPPORT_MACRO_NUDGE": {"value": "false"},
                    "SHOOTING_MODE_MACRO": {"enable": "false"}})
    # Unverified high-resolution/raw sensor paths and the donor crop profile
    # must not advertise incompatible sizes. Missing high-res key disables it
    # in c5/f.Z1; front stays on its explicitly selected normal sensor.
    removals = {n for n in rows if n.startswith("BACK_CAMERA_RESOLUTION_HIGH_RESOLUTION_")
                or n == "BACK_CAMERA_RESOLUTION_SUPER_RESOLUTION"
                or n.startswith("FRONT_CAMERA_SENSOR_CROP_RESOLUTION_")}
    patched_camera = change_locals(camera_xml, changes, removals)

    root = ET.fromstring(floating_xml)
    if root.tag != "SecFloatingFeatureSet":
        raise ValueError("expected floating feature root")
    floating_changes = {"SEC_FLOATING_FEATURE_CAMERA_CONFIG_CAMID_WIDE": back,
                        "SEC_FLOATING_FEATURE_CAMERA_CONFIG_CAMID_UW": ultrawide,
                        "SEC_FLOATING_FEATURE_CAMERA_CONFIG_CAMID_MACRO": "-1"}
    floating_text = floating_xml.decode("utf-8")
    for name, value in floating_changes.items():
        if len(root.findall(name)) != 1:
            raise ValueError(f"missing/duplicate floating feature {name}")
        pattern = r"(<" + name + r">)[^<]*(</" + name + r">)"
        floating_text, count = re.subn(pattern, lambda m: m[1] + value + m[2], floating_text)
        if count != 1:
            raise ValueError(f"ambiguous floating feature {name}")
    patched_floating = floating_text.encode("utf-8")
    other_before = [(n.tag, n.text, n.attrib) for n in root if n.tag not in floating_changes]
    other_after = [(n.tag, n.text, n.attrib) for n in ET.fromstring(patched_floating) if n.tag not in floating_changes]
    if other_before != other_after:
        raise ValueError("unrelated floating features changed")
    return patched_camera, patched_floating, {"ids": {"back": back, "front": front, "ultrawide": ultrawide},
                                              "sizes": chosen, "lens": lens, "camera_changes": changes,
                                              "camera_removals": sorted(removals), "floating_changes": floating_changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera-xml", type=Path, required=True)
    parser.add_argument("--floating-xml", type=Path, required=True)
    parser.add_argument("--camera-dump", type=Path, required=True)
    parser.add_argument("--apk", type=Path, required=True, help="original 17.0.00.85 donor APK; digest pinned")
    parser.add_argument("--decoded-apk", type=Path, required=True, help="apktool decoded original APK; verifies size enums and profile reader")
    parser.add_argument("--out-dir", type=Path, required=True, help="must not exist")
    args = parser.parse_args()
    apk_digest = sha(args.apk.read_bytes())
    if apk_digest != DONOR_APK_SHA256:
        raise ValueError("unsupported donor APK digest; inspect the new donor before adding support")
    original_camera, original_floating = args.camera_xml.read_bytes(), args.floating_xml.read_bytes()
    dump = args.camera_dump.read_bytes()
    metadata = camera_metadata(dump.decode("utf-8"))
    camera, floating, report = generate(original_camera, original_floating, metadata)
    enum = (args.decoded_apk / "smali_classes2/j9/e2.smali").read_text()
    reader = (args.decoded_apk / "smali_classes2/c5/i.smali").read_text()
    config = (args.decoded_apk / "smali_classes2/c5/f.smali").read_text()
    for token in ("/system/cameradata", "Lorg/xmlpull/v1/XmlPullParser;", 'const-string/jumbo v0, "value"'):
        if token not in reader:
            raise ValueError("donor profile reader changed: " + token)
    for token in ("BACK_CAMERA_RESOLUTION_4BY3_LARGE", "FRONT_NORMAL_CAMERA_ID", "SEC_FLOATING_FEATURE_CAMERA_SUPPORT_LOGICAL_CAMERA"):
        if token not in config:
            raise ValueError("donor camera feature reader changed: " + token)
    for role in report["sizes"].values():
        for size in role.values():
            if f"enum RESOLUTION_{size.upper()}:Lj9/e2;" not in enum:
                raise ValueError("selected size missing from donor APK enum: " + size)
    report.update({"status": "HOST_VALIDATED_RUNTIME_UNVERIFIED", "metadata": metadata,
                   "donor_apk_sha256": apk_digest,
                   "camera_dump_sha256": sha(dump),
                   "inputs": {"camera-feature.xml": sha(original_camera), "floating_feature.xml": sha(original_floating)},
                   "outputs": {"camera-feature.xml": sha(camera), "floating_feature.xml": sha(floating)}})
    args.out_dir.mkdir(parents=True, exist_ok=False)
    (args.out_dir / "camera-feature.xml").write_bytes(camera)
    (args.out_dir / "floating_feature.xml").write_bytes(floating)
    (args.out_dir / "receipt.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "ids": report["ids"], "sizes": report["sizes"], "outputs": report["outputs"]}, indent=2))


if __name__ == "__main__":
    main()
