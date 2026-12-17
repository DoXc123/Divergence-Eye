"""Reviews reason at high by default. Planning and rule preparation keep their quicker setting."""
import io
import json
import unittest
from unittest.mock import patch

from eye import project_review


class Reasoning(unittest.TestCase):
    def sent(self, client, **options):
        bodies = []

        def urlopen(request, timeout):
            bodies.append((json.loads(request.data), timeout))
            chunk = dict(choices=[dict(index=0, delta=dict(content="ok"), finish_reason="stop")])
            return io.BytesIO(f"data: {json.dumps(chunk)}\n\ndata: [DONE]\n\n".encode())

        with patch.object(project_review.urllib.request, "urlopen", urlopen):
            client([dict(role="user", content="hi")], **options)
        return bodies[0]

    def test_the_reviewer_reasons_at_high_with_room_to_answer(self):
        body, timeout = self.sent(project_review.reviewer("key"))
        self.assertEqual((body["reasoning_effort"], body["max_tokens"], timeout), ("high", 8000, 60))
        self.assertEqual(self.sent(project_review.reviewer("key", "medium"))[0]["reasoning_effort"], "medium")

    def test_other_clients_keep_their_request(self):
        body, _ = self.sent(project_review.Savant("key"))
        self.assertEqual((body["reasoning_effort"], body["max_tokens"]), ("low", 4000))
        self.assertEqual(self.sent(project_review.Savant("key"), limit=3000)[0]["max_tokens"], 3000)

    def test_an_unknown_level_is_refused(self):
        with self.assertRaisesRegex(ValueError, "low, medium, high"):
            project_review.reviewer("key", "max")


if __name__ == "__main__":
    unittest.main()
