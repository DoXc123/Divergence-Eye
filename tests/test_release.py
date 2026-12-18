"""The review copy carries every file its documents link to."""
import posixpath
from pathlib import PurePosixPath
import re
import unittest
from urllib.parse import unquote

from tools import release

LINK = re.compile(r'\]\(([^)\s]+)\)|(?:href|src)="([^"]+)"')
FENCE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
# Links left out on purpose. The 17 December audit names its two missing companions in its README and leaves its own
# text unchanged; STATE.md is a working file, not part of the review copy.
KNOWN_GAPS = {
    ("docs/audit-2026-12-17/issues.md", "competition.md"),
    ("docs/audit-2026-12-17/issues.md", "../../STATE.md"),
    ("docs/audit-2026-12-17/validation.md", "baseline.md"),
}
EXTERNAL = ("#", "http://", "https://", "mailto:", "data:", "//")


def targets(text):
    for match in LINK.finditer(text):
        target = match.group(1) or match.group(2)
        if target and not target.startswith(EXTERNAL):
            yield target.split("#", 1)[0].split("?", 1)[0]


# The file list comes from git; an extracted review copy has no repository and was checked when it was built.
needs_git = unittest.skipUnless((release.ROOT / ".git").exists(), "not a git checkout (an extracted review copy)")


class ReleaseTest(unittest.TestCase):
    @needs_git
    def test_the_front_page_links_only_to_included_files(self):
        names = {path.relative_to(release.ROOT).as_posix() for path in release.paths()}
        text = (release.ROOT / "README.md").read_text(encoding="utf-8")
        broken = sorted({target for target in targets(text) if target
                         and target not in names
                         and not any(name.startswith(target.rstrip("/") + "/") for name in names)})
        self.assertEqual(broken, [])

    @needs_git
    def test_every_packaged_document_links_only_to_included_files(self):
        # A link is read relative to the document that holds it, as a Markdown viewer reads it.
        names = {path.relative_to(release.ROOT).as_posix() for path in release.paths()}
        folders = {parent.as_posix() for name in names for parent in PurePosixPath(name).parents}
        broken = []
        for name in sorted(item for item in names if item.endswith(".md")):
            text = FENCE.sub("", (release.ROOT / name).read_text(encoding="utf-8"))
            for target in targets(text):
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(target)))
                if (target and resolved not in names and resolved not in folders
                        and (name, target) not in KNOWN_GAPS):
                    broken.append(f"{name} -> {target}")
        self.assertEqual(broken, [])

    def test_targets_drop_anchors_queries_and_external_links(self):
        self.assertEqual(list(targets("[a](docs/PROJECT.md#run) [b](x.png?raw=1) [c](https://e.com)")),
                         ["docs/PROJECT.md", "x.png"])


if __name__ == "__main__":
    unittest.main()
