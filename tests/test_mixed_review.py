import json
import unittest

from tools import mixed_review


class MixedReview(unittest.TestCase):
    def test_a_packet_hides_the_arms_and_the_answer(self):
        item = next(mixed_review.lifecycle())
        case, letters, sent = mixed_review.packet(*item)
        self.assertEqual(sorted(letters.values()), ["search", "whole"])
        self.assertEqual(set(sent), {"topics", "messages", "registers"})
        shown = json.dumps(sent)
        for hidden in ("reverted-late", "whole", "big-big", "small-small", "outcome"):
            self.assertNotIn(hidden, shown)
        self.assertEqual(len(sent["topics"]), len(case["rules"]))

    def test_an_incomplete_review_is_refused(self):
        row = dict(topic="fee", in_force="50", verdicts=[dict(register="A", verdict="right")])
        self.assertEqual(mixed_review.checked(dict(topics=[row]), "A", ["fee"]), {"fee": {"A": "right"}})
        for letters, topics in (("AB", ["fee"]), ("A", ["fee", "limit"])):
            with self.assertRaises(ValueError):
                mixed_review.checked(dict(topics=[row]), letters, topics)


if __name__ == "__main__":
    unittest.main()
