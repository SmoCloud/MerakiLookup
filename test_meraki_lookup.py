import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

from meraki_lookup import (
    CLIENT_SEARCH_TIMESPAN, MerakiLookup, full_mac_address, main, run_network_menu,
)


class LookupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dashboard = MagicMock()
        self.lookup = MerakiLookup(self.dashboard, {"id": "network"}, "test-key")
        dashboard_factory = patch(
            "meraki_lookup._meraki_sdk.DashboardAPI", return_value=self.dashboard
        )
        dashboard_factory.start()
        self.addCleanup(dashboard_factory.stop)

    def test_search_includes_older_offline_client_and_shows_historical_location(self) -> None:
        self.dashboard.networks.getNetworkClients.return_value = [{
            "mac": "00:11:22:33:44:55",
            "status": "Offline",
            "lastSeen": 1700000000,
            "recentDeviceSerial": "switch-1",
            "switchport": "7",
        }]
        self.dashboard.networks.getNetworkDevices.return_value = [
            {"serial": "switch-1", "name": "Switch", "productType": "switch"}
        ]
        clients = self.lookup.search_clients("00:11:22:33:44:55")
        self.dashboard.networks.getNetworkClients.assert_called_once_with(
            "network", total_pages="all", perPage=5000, timespan=CLIENT_SEARCH_TIMESPAN
        )
        output = io.StringIO()
        with redirect_stdout(output):
            self.lookup.describe_client(clients[0], include_port_action=False)
        self.assertIn("Status: Offline", output.getvalue())
        self.assertIn("2023-11-14T22:13:20+00:00", output.getvalue())
        self.assertIn("Last reported device: Switch | Switch port: 7", output.getvalue())

    def test_mac_table_search_reports_matches_and_failed_switch(self) -> None:
        self.dashboard.networks.getNetworkDevices.return_value = [
            {"serial": "one", "productType": "switch"},
            {"serial": "two", "productType": "switch"},
        ]
        self.dashboard.devices.createDeviceLiveToolsMacTable.side_effect = [
            {"macTableId": "job1"}, {"macTableId": "job2"}
        ]
        self.dashboard.devices.getDeviceLiveToolsMacTable.side_effect = [
            {"status": "complete", "entries": [
                {"mac": "00:11:22:33:44:55", "port": "7", "vlanId": 10}
            ]},
            {"status": "failed", "error": "device unreachable"},
        ]
        output = io.StringIO()
        with redirect_stdout(output):
            matches = self.lookup.search_live_mac_table("00:11:22:33:44:55")
        self.assertEqual([(switch["serial"], entry["port"]) for switch, entry in matches], [("one", "7")])
        self.assertIn("device unreachable", output.getvalue())
        self.assertIn("search incomplete", output.getvalue())

    def test_missing_mac_table_job_id_is_reported_as_incomplete(self) -> None:
        self.dashboard.networks.getNetworkDevices.return_value = [
            {"serial": "one", "productType": "switch"}
        ]
        self.dashboard.devices.createDeviceLiveToolsMacTable.return_value = {}
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(self.lookup.search_live_mac_table("00:11:22:33:44:55"), [])
        self.assertIn("did not contain a job ID", output.getvalue())
        self.assertIn("search incomplete", output.getvalue())
        self.dashboard.devices.getDeviceLiveToolsMacTable.assert_not_called()

    def test_declining_live_search_still_displays_offline_client(self) -> None:
        self.dashboard.networks.getNetworkClients.return_value = [
            {"mac": "00:11:22:33:44:55", "status": "Offline"}
        ]
        self.dashboard.networks.getNetworkDevices.return_value = []
        output = io.StringIO()
        with patch("meraki_lookup.prompt_input", side_effect=["00:11:22:33:44:55", ""]), \
             patch("meraki_lookup.read_choice", return_value="n"), redirect_stdout(output):
            self.lookup.lookup()
        self.assertIn("Status: Offline", output.getvalue())
        self.dashboard.devices.createDeviceLiveToolsMacTable.assert_not_called()

    def test_client_cache_separates_default_and_extended_lookback(self) -> None:
        self.dashboard.networks.getNetworkClients.side_effect = [[], [{"mac": "00:11:22:33:44:55"}]]
        self.assertEqual(self.lookup.get_clients(), [])
        self.assertEqual(len(self.lookup.get_clients(timespan=CLIENT_SEARCH_TIMESPAN)), 1)
        self.assertEqual(len(self.lookup.get_clients(timespan=CLIENT_SEARCH_TIMESPAN)), 1)
        self.assertEqual(self.dashboard.networks.getNetworkClients.call_count, 2)

    def test_live_only_match_offers_action_only_for_exact_port_id(self) -> None:
        self.dashboard.networks.getNetworkClients.return_value = []
        self.dashboard.networks.getNetworkDevices.return_value = [
            {"serial": "one", "name": "Switch", "productType": "switch"}
        ]
        self.dashboard.devices.createDeviceLiveToolsMacTable.return_value = {"macTableId": "job"}
        self.dashboard.devices.getDeviceLiveToolsMacTable.return_value = {
            "status": "complete",
            "entries": [{"mac": "00:11:22:33:44:55", "port": "Tw1/0/9", "vlanId": 10}],
        }
        for port_id, should_offer in [("9", False), ("Tw1/0/9", True)]:
            with self.subTest(port_id=port_id):
                self.lookup.refresh_cached_data()
                self.dashboard.switch.getDeviceSwitchPorts.return_value = [{"portId": port_id}]
                output = io.StringIO()
                with patch("meraki_lookup.prompt_input", return_value="00-11-22-33-44-55"), \
                     patch("meraki_lookup.read_choice", side_effect=["y", "1", "0"]), \
                     patch.object(self.lookup, "offer_port_actions") as offer, \
                     redirect_stdout(output):
                    self.lookup.lookup()
                if should_offer:
                    offer.assert_called_once_with("one", "Tw1/0/9")
                else:
                    offer.assert_not_called()
                    self.assertIn("could not be matched exactly", output.getvalue())
                self.assertIn("Live MAC table", output.getvalue())

    def test_full_mac_detection_does_not_treat_ip_as_mac(self) -> None:
        self.assertEqual(full_mac_address("001122334455"), "00:11:22:33:44:55")
        self.assertIsNone(full_mac_address("192.168.10.100"))
        self.assertIsNone(full_mac_address("00:11:22"))

    def test_version_does_not_require_configuration_or_credentials(self) -> None:
        output = io.StringIO()
        with patch("sys.argv", ["meraki_lookup.py", "--version"]), \
             patch("meraki_lookup.config.get_organization_name") as config, \
             patch("meraki_lookup.credentials.get_or_prompt_api_key") as credentials, \
             redirect_stdout(output):
            self.assertEqual(main(), 0)
        self.assertEqual(output.getvalue().strip(), "Meraki Lookup 2.0.0")
        config.assert_not_called()
        credentials.assert_not_called()

    def test_mac_port_menu_opens_single_live_match_without_client_lookup(self) -> None:
        self.dashboard.networks.getNetworkDevices.return_value = [
            {"serial": "one", "name": "Switch", "productType": "switch"}
        ]
        self.dashboard.devices.createDeviceLiveToolsMacTable.return_value = {"macTableId": "job"}
        self.dashboard.devices.getDeviceLiveToolsMacTable.return_value = {
            "status": "complete",
            "entries": [{"mac": "00:11:22:33:44:55", "port": "7", "vlanId": 10}],
        }
        self.dashboard.switch.getDeviceSwitchPorts.return_value = [{"portId": "7"}]
        output = io.StringIO()
        with patch("meraki_lookup.prompt_input", side_effect=["invalid", "001122334455"]), \
             patch.object(MerakiLookup, "port_actions") as actions, \
             patch("meraki_lookup.read_choice", side_effect=["5", "0"]), redirect_stdout(output):
            self.assertFalse(run_network_menu(self.dashboard, {"id": "network"}, "test-key"))
        actions.assert_called_once_with("one", "7")
        self.dashboard.devices.createDeviceLiveToolsMacTable.assert_called_once_with(
            "one", mac="00:11:22:33:44:55"
        )
        self.dashboard.networks.getNetworkClients.assert_not_called()
        self.assertIn("Enter at least 4 hex digits", output.getvalue())
        self.assertIn("may be an uplink", output.getvalue())

    def test_mac_port_lookup_matches_partial_mac_locally(self) -> None:
        self.dashboard.networks.getNetworkDevices.return_value = [
            {"serial": "one", "productType": "switch"}
        ]
        self.dashboard.devices.createDeviceLiveToolsMacTable.return_value = {"macTableId": "job"}
        self.dashboard.devices.getDeviceLiveToolsMacTable.return_value = {
            "status": "complete",
            "entries": [
                {"mac": "00:11:22:33:44:55", "port": "7"},
                {"mac": "00:11:22:33:99:99", "port": "8"},
            ],
        }
        self.dashboard.switch.getDeviceSwitchPorts.return_value = [{"portId": "7"}]
        with patch("meraki_lookup.prompt_input", side_effect=["44", "44:55"]), \
             patch.object(self.lookup, "port_actions") as actions, redirect_stdout(io.StringIO()):
            self.lookup.locate_mac_port()
        actions.assert_called_once_with("one", "7")
        self.dashboard.devices.createDeviceLiveToolsMacTable.assert_called_once_with("one")

    def test_mac_port_lookup_requires_selection_for_multiple_matches(self) -> None:
        self.dashboard.networks.getNetworkDevices.return_value = [
            {"serial": "one", "productType": "switch"},
            {"serial": "two", "productType": "switch"},
        ]
        self.dashboard.devices.createDeviceLiveToolsMacTable.side_effect = [
            {"macTableId": "job1"}, {"macTableId": "job2"}
        ]
        self.dashboard.devices.getDeviceLiveToolsMacTable.side_effect = [
            {"status": "complete", "entries": [{"mac": "00:11:22:33:44:55", "port": "1"}]},
            {"status": "complete", "entries": [{"mac": "00:11:22:33:44:55", "port": "2"}]},
        ]
        self.dashboard.switch.getDeviceSwitchPorts.return_value = [{"portId": "2"}]
        output = io.StringIO()
        with patch("meraki_lookup.prompt_input", return_value="00:11:22:33:44:55"), \
             patch("meraki_lookup.read_choice", return_value="2"), \
             patch.object(self.lookup, "port_actions") as actions, redirect_stdout(output):
            self.lookup.locate_mac_port()
        actions.assert_called_once_with("two", "2")
        self.assertIn("MAC-table matches", output.getvalue())
        self.assertIn("some may be uplinks", output.getvalue())

    def test_mac_port_lookup_does_not_guess_interface_or_open_on_no_match(self) -> None:
        self.dashboard.networks.getNetworkDevices.return_value = [
            {"serial": "one", "productType": "switch"}
        ]
        self.dashboard.devices.createDeviceLiveToolsMacTable.return_value = {"macTableId": "job"}
        self.dashboard.switch.getDeviceSwitchPorts.return_value = [{"portId": "9"}]
        for entries in [
            [{"mac": "00:11:22:33:44:55", "port": "Tw1/0/9"}],
            [],
        ]:
            with self.subTest(entries=entries):
                self.lookup.refresh_cached_data()
                self.dashboard.devices.getDeviceLiveToolsMacTable.return_value = {
                    "status": "complete", "entries": entries,
                }
                output = io.StringIO()
                with patch("meraki_lookup.prompt_input", return_value="00:11:22:33:44:55"), \
                     patch.object(self.lookup, "port_actions") as actions, redirect_stdout(output):
                    self.lookup.locate_mac_port()
                actions.assert_not_called()
                expected = "could not be matched exactly" if entries else "No MAC-table matches"
                self.assertIn(expected, output.getvalue())


if __name__ == "__main__":
    unittest.main()
