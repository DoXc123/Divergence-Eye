"""Keep fake-client tests independent of the historical Savant service window."""
from datetime import timedelta
import unittest
from unittest.mock import patch

from eye import gate, llm


def open_fake_window():
    """Scope the test deadline and transport guard to the current unittest module."""
    unittest.enterModuleContext(patch.object(llm.Savant, "_post",
                                            side_effect=AssertionError("unexpected live request")))
    unittest.enterModuleContext(patch.object(gate, "CUTOFF", gate.now() + timedelta(days=1)))
