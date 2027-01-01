import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/vision"))
import patch_picture
import phone_probe as probe
import picture_service as service


class Service(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.card = Path(scratch.name).resolve()
        for folder in ("DCIM/Camera", "Download", "Documents", "Pictures/Screenshots", "llama"):
            (self.card / folder).mkdir(parents=True)
        self.projector = self.card / "llama/mmproj-F16.gguf"
        self.projector.write_bytes(b"x")
        self.events = []

        @contextlib.contextmanager
        def inference(which):
            self.events.append("lock " + which)
            yield
            self.events.append("unlock")

        self.free = 4000
        self.phone = SimpleNamespace(LOCAL=True, inference=inference, available_mib=lambda: self.free,
                                     check_thermal=lambda: self.events.append("thermal"))
        self.npu = SimpleNamespace(ROOT=self.card / "llama", release=lambda: self.events.append("release"))
        sleep = patch.object(service.time, "sleep")
        sleep.start()
        self.addCleanup(sleep.stop)

    def put(self, path, age=0, data=None):
        target = self.card / path
        target.write_bytes(data or probe.png(probe.square))
        os.utime(target, (1_790_000_000 - age,) * 2)
        return target

    def find(self, source, **more):
        try:
            return service.find(dict(source=source, question="What is it?", **more), self.projector, self.card)
        except service.Problem as exc:
            return exc.reply

    def look(self, token, connected=lambda: True):
        try:
            return service.look(token, self.projector, self.phone, self.npu, contextlib.nullcontext, connected)
        except service.Problem as exc:
            return exc.reply

    def test_newest_named_and_ambiguous(self):
        self.put("DCIM/Camera/old.jpg", 100)
        self.put("DCIM/Camera/new.png", 1)
        self.put("Pictures/Screenshots/shot.png")
        self.put("Download/menu.png")
        self.put("Documents/menu.png")
        self.assertEqual(self.find("camera")["name"], "new.png")
        self.assertEqual(self.find("screenshot")["folder"], "Pictures/Screenshots")
        self.assertEqual(self.find("file", name="menu.png")["code"], "ambiguous")
        self.assertEqual(self.find("file", name="menu.png", folder="download")["folder"], "Download")
        self.assertEqual(self.find("file", name="gone.png")["code"], "missing")
        self.assertEqual(self.find("file", name="../menu.png")["code"], "missing")

    def test_never_falls_back_to_an_older_or_linked_picture(self):
        self.put("DCIM/Camera/old.png", 100)
        self.put("DCIM/Camera/new.heic", 1)
        self.assertEqual(self.find("camera")["code"], "unsupported")
        (self.card / "Download/link.png").symlink_to(self.card / "DCIM/Camera/old.png")
        self.assertEqual(self.find("file", name="link.png")["code"], "missing")
        self.assertEqual(self.find("screenshot")["code"], "none")

    def test_missing_projector_opens_nothing(self):
        self.projector.unlink()
        with patch.object(service, "newest_photo", side_effect=AssertionError):
            self.assertEqual(self.find("camera")["code"], "not_installed")

    def test_one_look_unloads_the_35b_first_and_the_token_works_once(self):
        self.put("DCIM/Camera/a.png")
        token = self.find("camera")["token"]
        with patch.object(service.vision_look, "look", return_value="A \u202esquare.\x07") as model:
            self.assertEqual(self.look(token), dict(ok=True, answer="A square."))
            self.assertEqual(self.look(token)["code"], "expired")
        self.assertEqual(model.call_count, 1)
        self.assertEqual(self.events, ["lock 4b", "release", "thermal", "unlock"])

    def test_failures_are_named_and_not_retried(self):
        self.put("DCIM/Camera/a.png")
        for code in ("crashed", "timeout", "cancelled"):
            token = self.find("camera")["token"]
            with patch.object(service.vision_look, "look",
                              side_effect=service.vision_look.VisionError("x", code)) as model:
                self.assertEqual(self.look(token)["code"], code)
            self.assertEqual(model.call_count, 1)
        with patch.object(service.vision_look, "look", side_effect=AssertionError):
            self.free = 1499
            self.assertEqual(self.look(self.find("camera")["token"])["code"], "low_memory")
            self.free = 4000
            self.assertEqual(self.look(self.find("camera")["token"], lambda: False)["code"], "cancelled")
            token = self.find("camera")["token"]
            with patch.object(service.time, "monotonic", return_value=1e12):
                self.assertEqual(self.look(token)["code"], "expired")

    def test_a_changed_picture_is_not_read(self):
        target = self.put("DCIM/Camera/a.png")
        token = self.find("camera")["token"]
        target.write_bytes(probe.png(probe.triangle))
        with patch.object(service.vision_look.subprocess, "Popen", side_effect=AssertionError), \
                patch.dict(os.environ):
            self.assertEqual(self.look(token)["code"], "changed")

    def test_route_needs_its_header_and_this_phone(self):
        def call(body, headers=None, address="127.0.0.1"):
            out = []
            data = json.dumps(body).encode()
            handler = SimpleNamespace(
                headers={"Content-Length": str(len(data)), "X-OMP-Picture": "1", **(headers or {})},
                client_address=(address, 1), rfile=io.BytesIO(data),
                error=lambda status, _: out.append(status), reply=lambda status, obj: out.append(obj))
            service.handle(handler, self.phone, self.npu, None, self.card)
            return out[0]

        self.put("DCIM/Camera/a.png")
        body = dict(action="find", source="camera", question="q")
        with patch.object(service, "PROJECTOR", "mmproj-F16.gguf"):
            self.assertTrue(call(body)["ok"])
        self.assertEqual(call(body, {"X-OMP-Picture": "0"}), 400)
        self.assertEqual(call(body, address="10.0.0.2"), 404)
        self.assertEqual(call(dict(action="delete")), 400)


ADAPTER = b'''def required_read(data):
    args, messages = data
    if args in ({"op": "phone_review", "query": "screenshots"},
                {"op": "phone_review", "query": "screen_text"}):
        return "review"
    return None


class Handler:
    def do_POST(self):
        if self.path == "/v1/omp/battery":
            return self.omp_battery()
'''


class Patch(unittest.TestCase):
    def test_adds_two_blocks_once(self):
        result = patch_picture.patched(ADAPTER)
        scope = dict(uuid=uuid, json=json)
        exec(result, scope)
        call = scope["required_read"]((dict(op="picture_look", review="a" * 32), None))[1]
        self.assertEqual(json.loads(call["function"]["arguments"]), dict(op="picture_look", review="a" * 32))
        for args in (dict(op="picture_look", review="../x"), dict(op="picture_look", review="a" * 32, path="x")):
            self.assertIsNone(scope["required_read"]((args, None)))
        for bad in (result, b"def other(): pass\n"):
            with self.assertRaises(ValueError):
                patch_picture.patched(bad)


if __name__ == "__main__":
    unittest.main()
