"""The review copy carries every file its front page links to."""
import re
import unittest

from tools import release

LINK = re.compile(r'\]\(([^)\s]+)\)|(?:href|src)="([^"]+)"')
EXTERNAL = ("#", "http://", "https://", "mailto:", "data:", "//")


def targets(text):
    for match in LINK.finditer(text):
        target = match.group(1) or match.group(2)
        if target and not target.startswith(EXTERNAL):
            yield target.split("#", 1)[0].split("?", 1)[0]


class ReleaseTest(unittest.TestCase):
    def test_the_front_page_links_only_to_included_files(self):
        names = {path.relative_to(release.ROOT).as_posix() for path in release.paths()}
        text = (release.ROOT / "README.md").read_text(encoding="utf-8")
        broken = sorted({target for target in targets(text) if target
                         and target not in names
                         and not any(name.startswith(target.rstrip("/") + "/") for name in names)})
        self.assertEqual(broken, [])

    def test_targets_drop_anchors_queries_and_external_links(self):
        self.assertEqual(list(targets("[a](docs/PROJECT.md#run) [b](x.png?raw=1) [c](https://e.com)")),
                         ["docs/PROJECT.md", "x.png"])


if __name__ == "__main__":
    unittest.main()
