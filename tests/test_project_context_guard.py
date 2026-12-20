import tempfile
import unittest
from pathlib import Path

from scripts.validate_project_maya_context import REQUIRED_FILES, validate


class TestProjectContextGuard(unittest.TestCase):
    def test_current_repository_context_is_valid(self):
        self.assertEqual(validate(Path.cwd()), [])

    def test_missing_product_spec_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for required in REQUIRED_FILES:
                path = root / required.path
                path.parent.mkdir(parents=True, exist_ok=True)
                if required.path.endswith("project-maya-product-specification-v3.md"):
                    continue
                path.write_text("\n".join(required.anchors), encoding="utf-8")

            errors = validate(root)

        self.assertIn(
            "missing required product-context file: "
            "docs/product/project-maya-product-specification-v3.md",
            errors,
        )

    def test_stale_agent_guidance_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for required in REQUIRED_FILES:
                path = root / required.path
                path.parent.mkdir(parents=True, exist_ok=True)
                content = "\n".join(required.anchors)
                if required.path == "AGENTS.md":
                    content = "# Old guidance\nRead PROJECT_MAYA.md\n"
                path.write_text(content, encoding="utf-8")

            errors = validate(root)

        self.assertTrue(
            any(
                error.startswith(
                    "AGENTS.md is missing required V3 context anchor:"
                )
                for error in errors
            )
        )

    def test_trust_and_release_limits_are_required_in_coupled_context(self):
        coupled = (
            "AGENTS.md", "PROJECT_MAYA.md",
            "docs/product/project-maya-product-specification-v3.md",
        )
        for target in coupled:
            for removed in (
                "compromised Hermes, dependencies or same-user code",
                "Production activation remains blocked.",
            ):
                with self.subTest(target=target, removed=removed):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        for required in REQUIRED_FILES:
                            path = root / required.path
                            path.parent.mkdir(parents=True, exist_ok=True)
                            anchors = [a for a in required.anchors
                                       if required.path != target or a != removed]
                            path.write_text("\n".join(anchors), encoding="utf-8")
                        errors = validate(root)
                    self.assertTrue(any(target in e and removed in e for e in errors))

    def test_v2_must_remain_explicitly_historical(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for required in REQUIRED_FILES:
                path = root / required.path
                path.parent.mkdir(parents=True, exist_ok=True)
                content = "\n".join(required.anchors)
                if required.path.endswith("specification-v2.md"):
                    content = "# Old approved specification\n"
                path.write_text(content, encoding="utf-8")
            errors = validate(root)
        self.assertTrue(any("specification-v2.md" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
