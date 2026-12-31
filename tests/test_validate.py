"""Tests of scripts/validate.py with a small schema and no network."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("validate", REPO / "scripts" / "validate.py")
validate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate)

ACCEPTS = {"type": "object", "required": ["reviews"]}
REFUSES = {"type": "object", "required": ["not_there"]}


class ValidateTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(root.name)
        shutil.copy(REPO / ".coderabbit.yaml", ".coderabbit.yaml")

    def run_main(self, *args, published=None):
        """Exit code, output and number of downloads; `published` is what the schema address serves."""
        def serve(url, timeout):
            self.assertEqual(url, validate.SCHEMA_URL)
            if published is None:
                raise OSError("no network")
            return io.BytesIO(json.dumps(published).encode())

        out = io.StringIO()
        with mock.patch.object(validate.urllib.request, "urlopen", side_effect=serve) as opened, \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = validate.main(list(args))
        return code, out.getvalue(), opened.call_count

    def store(self, schema):
        validate.SCHEMA_FILE.parent.mkdir()
        validate.SCHEMA_FILE.write_text(json.dumps(schema), encoding="utf-8")

    def test_stored_schema_is_used_without_network(self):
        self.store(ACCEPTS)
        self.assertEqual(self.run_main(), (0, "OK\n", 0))

    def test_stored_schema_decides(self):
        self.store(REFUSES)
        code, out, downloads = self.run_main(published=ACCEPTS)
        self.assertEqual((code, downloads), (1, 0))
        self.assertIn("'not_there' is a required property", out)

    def test_published_schema_is_used_while_none_is_stored(self):
        self.assertEqual(self.run_main(published=ACCEPTS), (0, "OK\n", 1))

    def test_quiet_setting_must_stay_off(self):
        self.store(ACCEPTS)
        config = Path(".coderabbit.yaml")
        config.write_text(config.read_text().replace("  poem: false\n", "  poem: true\n"))
        code, out, _ = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("quiet: reviews.poem must be False, got True", out)

    def test_update_stores_the_published_schema(self):
        code, out, _ = self.run_main("--update-schema", published=REFUSES)
        self.assertEqual((code, out), (0, f"{validate.SCHEMA_FILE} updated\n"))
        self.assertEqual(json.loads(validate.SCHEMA_FILE.read_text()), REFUSES)
        code, out, _ = self.run_main("--update-schema", published=REFUSES)
        self.assertEqual((code, out), (0, f"{validate.SCHEMA_FILE} is up to date\n"))

    def test_update_refuses_something_that_is_not_a_schema(self):
        self.store(ACCEPTS)
        with self.assertRaises(validate.jsonschema.SchemaError):
            self.run_main("--update-schema", published={"type": "no such type"})
        self.assertEqual(json.loads(validate.SCHEMA_FILE.read_text()), ACCEPTS)

    def test_unknown_argument(self):
        self.assertEqual(self.run_main("--update")[0], 2)


if __name__ == "__main__":
    unittest.main()
