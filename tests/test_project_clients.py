import unittest

from eye import project_clients


class ProjectClientsTest(unittest.TestCase):
    def test_every_launchable_client_declares_its_capabilities(self):
        self.assertEqual(set(project_clients.EXECUTABLES), set(project_clients.CAPABILITIES))
        for client in project_clients.EXECUTABLES:
            declared = project_clients.capabilities(client)
            self.assertEqual(set(declared), set(project_clients.STAGES))
            self.assertTrue(declared["capture"])
            self.assertIn(declared["advisory"], (None, "hook", "plugin"))

    def test_delivery_is_not_counted_as_acknowledgement(self):
        self.assertEqual([client for client in project_clients.EXECUTABLES
                          if project_clients.capabilities(client)["acknowledgement"]], [])

    def test_only_clients_with_advice_take_the_steer_flag(self):
        self.assertEqual([client for client in project_clients.EXECUTABLES
                          if project_clients.supports(client, "steer_flag")], ["claude-code", "opencode"])

    def test_opencode_delivers_advice_through_its_plugin(self):
        self.assertTrue(project_clients.supports("opencode", "advisory"))
        self.assertEqual([client for client in project_clients.EXECUTABLES
                          if project_clients.supports(client, "protect")], ["claude-code"])
        self.assertFalse(project_clients.supports("codex", "advisory"))

    def test_unknown_client_is_rejected_and_the_table_is_a_copy(self):
        with self.assertRaisesRegex(ValueError, "Unsupported coding client"):
            project_clients.supports("unknown", "capture")
        table = project_clients.table()
        table["codex"]["capture"] = False
        self.assertTrue(project_clients.supports("codex", "capture"))


if __name__ == "__main__":
    unittest.main()
