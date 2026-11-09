#!/usr/bin/env python3
"""Camera profile rejection, metadata selection, and preservation checks."""
import copy
import unittest

from camera_profile import camera_metadata, change_locals, generate, locals_by_name, sizes_for


def static_camera(camera_id, facing, focal, jpeg, min_zoom=None):
    zoom = "" if min_zoom is None else f"""      samsung.android.scaler.availableMinDigitalZoom (80040010): float[1]
        [{min_zoom} ]
      samsung.android.scaler.availableMinDigitalZoomList (80040012): float[2]
        [{min_zoom} 9.0 ]
"""
    rows = "".join(f"        [33 {w} {h} OUTPUT ]\n" for w, h in jpeg)
    return f"""== Camera HAL device device@3.5/legacy/{camera_id} (v3.5) static information: ==
      android.lens.facing (80005): byte[1]
        [{facing} ]
      android.lens.info.availableFocalLengths (90002): float[1]
        [{focal} ]
{zoom}      android.scaler.availableStreamConfigurations (d000a): int32[{4 * (len(jpeg) + 1)}]
{rows}        [34 1920 1080 OUTPUT ]
== Camera HAL device device@3.5/legacy/{camera_id} (v3.5) dumpState: ==
"""


BACK = [(4000, 3000), (4000, 2250), (2992, 2992), (4000, 1844)]
FRONT = [(3824, 2868), (3824, 2152), (2864, 2864), (3824, 1764)]
UW = [(3264, 2448), (3264, 1836), (2448, 2448), (3264, 1504)]


def fixture():
    dump = static_camera("0", "BACK", 4.6, BACK, 1.0) + static_camera("1", "FRONT", 3.4, FRONT)
    dump += static_camera("2", "FRONT", 3.4, FRONT) + static_camera("50", "BACK", 1.42, UW, 1.0)
    rows = ['    <!-- keep this comment verbatim -->', '    <local name="UNRELATED" value="true" other="preserve" />']
    for prefix in ("BACK_CAMERA", "FRONT_CAMERA", "BACK_WIDE_CAMERA"):
        for suffix in ("4BY3_LARGE", "16BY9_LARGE", "1BY1_LARGE", "FULL_RATIO"):
            rows.append(f'    <local name="{prefix}_RESOLUTION_{suffix}" value="4080x3060" />')
        if prefix != "BACK_WIDE_CAMERA":
            rows.append(f'    <local name="{prefix}_PICTURE_DEFAULT_RESOLUTION" value="4080x3060" />')
    rows += ['    <local name="BACK_CAMERA_RESOLUTION_SUPER_RESOLUTION" value="8160x6120" />',
             '    <local name="BACK_CAMERA_RESOLUTION_HIGH_RESOLUTION_16BY9" value="8160x4592" />',
             '    <local name="FRONT_CAMERA_SENSOR_CROP_RESOLUTION_4BY3_LARGE" value="3408x2556" />',
             '    <local name="BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_1920X1080" value="true" snapshot-size="4080x2296" />',
             '    <local name="FRONT_CAMCORDER_RESOLUTION_FEATURE_MAP_1440X1440" value="true" snapshot-size="3088x3088" />',
             '    <local name="SHOOTING_MODE_MACRO" back="MACRO" enable="true" />']
    for name, value in (("BACK_WIDE_CAMERA_ID", "58"), ("BACK_MACRO_CAMERA_ID", "60"),
                        ("SUPPORT_FRONT_CAMERA_DYNAMIC_FOV", "true"), ("SUPPORT_SENSOR_CROP", "true"),
                        ("SUPPORT_MACRO_NUDGE", "true"), ("SUPPORT_RECORDING_LENS_CHANGE", "true")):
        rows.append(f'    <local name="{name}" value="{value}" />')
    camera = ("<resources>\n" + "\n".join(rows) + "\n</resources>\n").encode()
    floating = b'\xef\xbb\xbf<SecFloatingFeatureSet>\n<!-- retained -->\n<UNRELATED>unchanged</UNRELATED>\n'
    for name, value in (("WIDE", "0"), ("UW", "2"), ("MACRO", "-1")):
        key = "SEC_FLOATING_FEATURE_CAMERA_CONFIG_CAMID_" + name
        floating += f"<{key}>{value}</{key}>\n".encode()
    return camera, floating + b"</SecFloatingFeatureSet>\n", dump


class CameraProfileTests(unittest.TestCase):
    def setUp(self):
        self.camera, self.floating, self.dump = fixture()
        self.metadata = camera_metadata(self.dump)

    def test_static_sections_do_not_shift_camera_ids_after_dumpstate(self):
        self.assertEqual(self.metadata["0"]["facing"], "BACK")
        self.assertEqual(self.metadata["1"]["facing"], "FRONT")
        self.assertEqual(self.metadata["50"]["jpeg"], sorted(UW))
        self.assertEqual(set(self.metadata), {"0", "1", "2", "50"})

    def test_wrapped_stream_arrays_and_input_streams(self):
        text = self.dump.replace("[33 4000 3000 OUTPUT ]", "[33 4000 ]\n        [3000 OUTPUT ]")
        text = text.replace("[34 1920 1080 OUTPUT ]", "[34 1920 1080 OUTPUT ]\n        [33 8000 6000 INPUT ]")
        self.assertEqual(camera_metadata(text)["0"]["jpeg"], sorted(BACK))

    def test_duplicate_or_incomplete_metadata_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            camera_metadata(self.dump + static_camera("0", "BACK", 4.6, BACK))
        with self.assertRaisesRegex(ValueError, "incomplete stream"):
            camera_metadata(self.dump.replace("[33 4000 3000 OUTPUT ]", "[33 4000 3000 ]"))

    def test_missing_stream_or_lens_metadata_rejected(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            camera_metadata(self.dump.replace("android.lens.facing", "unknown.key"))

    def test_aspect_selection_uses_supported_jpeg_not_unrelated_large_size(self):
        camera = copy.deepcopy(self.metadata["0"])
        camera["jpeg"].extend([(8000, 4000), (1440, 1080)])
        self.assertEqual(sizes_for(camera)["4BY3_LARGE"], "4000x3000")
        self.assertEqual(sizes_for(camera)["FULL_RATIO"], "4000x1844")

    def test_missing_aspect_rejected(self):
        self.metadata["0"]["jpeg"] = [(4000, 3000)]
        with self.assertRaisesRegex(ValueError, "aspect"):
            generate(self.camera, self.floating, self.metadata)

    def test_front_camera_cannot_be_used_as_ultrawide(self):
        with self.assertRaisesRegex(ValueError, "must face BACK"):
            generate(self.camera, self.floating, self.metadata, ultrawide="2")

    def test_ultrawide_focal_and_preview_gates(self):
        self.metadata["50"]["focal_lengths"] = [4.6]
        with self.assertRaisesRegex(ValueError, "shorter focal"):
            generate(self.camera, self.floating, self.metadata)
        self.metadata["50"]["focal_lengths"] = [1.42]
        self.metadata["50"]["preview"] = [(640, 480)]
        with self.assertRaisesRegex(ValueError, "preview"):
            generate(self.camera, self.floating, self.metadata)

    def test_profile_and_snapshots_match_selected_camera(self):
        camera, floating, report = generate(self.camera, self.floating, self.metadata)
        rows = locals_by_name(camera)
        self.assertEqual(rows["BACK_CAMERA_PICTURE_DEFAULT_RESOLUTION"]["value"], "4000x3000")
        self.assertEqual(rows["FRONT_CAMERA_PICTURE_DEFAULT_RESOLUTION"]["value"], "3824x2868")
        self.assertEqual(rows["BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_1920X1080"]["snapshot-size"], "4000x2250")
        self.assertEqual(rows["FRONT_CAMCORDER_RESOLUTION_FEATURE_MAP_1440X1440"]["snapshot-size"], "2864x2864")
        self.assertEqual(rows["BACK_WIDE_CAMERA_ID"]["value"], "50")
        self.assertEqual(rows["FRONT_NORMAL_CAMERA_ID"]["value"], "1")
        self.assertIn(b"CAMID_UW>50<", floating)
        for role, camera_id in report["ids"].items():
            supported = {f"{w}x{h}" for w, h in self.metadata[camera_id]["jpeg"]}
            self.assertTrue(set(report["sizes"][role].values()) <= supported)

    def test_unverified_paths_are_not_advertised(self):
        camera, _, _ = generate(self.camera, self.floating, self.metadata)
        rows = locals_by_name(camera)
        self.assertNotIn("BACK_CAMERA_RESOLUTION_SUPER_RESOLUTION", rows)
        self.assertNotIn("FRONT_CAMERA_SENSOR_CROP_RESOLUTION_4BY3_LARGE", rows)
        self.assertEqual(rows["SHOOTING_MODE_MACRO"]["enable"], "false")
        self.assertEqual(rows["BACK_MACRO_CAMERA_ID"]["value"], "-1")
        self.assertEqual(rows["FRONT_WIDE_CAMERA_ID"]["value"], "-1")
        self.assertEqual(rows["SUPPORT_FRONT_CAMERA_DYNAMIC_FOV"]["value"], "false")

    def test_min_zoom_parsed_without_matching_the_list_key(self):
        self.assertEqual(self.metadata["0"]["min_zoom"], 1.0)
        self.assertEqual(self.metadata["50"]["min_zoom"], 1.0)
        self.assertIsNone(self.metadata["1"]["min_zoom"])

    def test_lens_frame_collision_recorded_and_native_frame_is_not_flagged(self):
        _, _, report = generate(self.camera, self.floating, self.metadata)
        self.assertEqual(report["lens"], {"ultrawide_min_zoom": 1.0, "back_min_zoom": 1.0, "ui_zoom_collision": True})
        self.metadata["50"]["min_zoom"] = 0.5
        self.assertFalse(generate(self.camera, self.floating, self.metadata)[2]["lens"]["ui_zoom_collision"])
        self.metadata["50"]["min_zoom"] = None
        self.assertIsNone(generate(self.camera, self.floating, self.metadata)[2]["lens"]["ui_zoom_collision"])

    def test_recording_lens_change_disabled_for_separate_physical_cameras(self):
        camera, _, report = generate(self.camera, self.floating, self.metadata)
        self.assertEqual(locals_by_name(camera)["SUPPORT_RECORDING_LENS_CHANGE"]["value"], "false")
        self.assertEqual(report["camera_changes"]["SUPPORT_RECORDING_LENS_CHANGE"], {"value": "false"})

    def test_unrelated_values_comments_and_bom_preserved(self):
        camera, floating, _ = generate(self.camera, self.floating, self.metadata)
        self.assertIn(b'    <local name="UNRELATED" value="true" other="preserve" />', camera)
        self.assertIn(b"<!-- keep this comment verbatim -->", camera)
        self.assertTrue(floating.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"<!-- retained -->\n<UNRELATED>unchanged</UNRELATED>\n", floating)

    def test_missing_duplicate_or_unknown_donor_fields_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            change_locals(b'<resources><local name="X"/><local name="X"/></resources>', {}, set())
        with self.assertRaisesRegex(ValueError, "missing donor"):
            generate(self.camera.replace(b"BACK_CAMERA_RESOLUTION_4BY3_LARGE", b"unknown"), self.floating, self.metadata)
        with self.assertRaisesRegex(ValueError, "missing/duplicate floating"):
            generate(self.camera, self.floating.replace(b"CAMID_UW", b"UNKNOWN"), self.metadata)
        with self.assertRaisesRegex(ValueError, "snapshot aspect"):
            generate(self.camera.replace(b"FEATURE_MAP_1920X1080", b"FEATURE_MAP_4000X1000"), self.floating, self.metadata)


if __name__ == "__main__":
    unittest.main()
