import ipaddress
import re
import sys
import time
from collections.abc import Callable
from datetime import datetime, timezone
from importlib import import_module
from typing import Any, Protocol, TypedDict, cast

import credentials
import config
import updater


__version__ = "2.1.0"
CLIENT_SEARCH_TIMESPAN: int = 31 * 24 * 60 * 60


class _OrganizationsAPI(Protocol):
    def getOrganizations(
        self,
        total_pages: int | str = 1,
        direction: str = "next",
        **kwargs: object,
    ) -> object: ...

    def getOrganizationNetworks(
        self,
        organizationId: str,
        total_pages: int | str = 1,
        direction: str = "next",
        **kwargs: object,
    ) -> object: ...


class _NetworksAPI(Protocol):
    def getNetworkClients(
        self,
        networkId: str,
        total_pages: int | str = 1,
        direction: str = "next",
        **kwargs: object,
    ) -> object: ...

    def getNetworkDevices(self, networkId: str) -> object: ...


class _ClientQueryOptions(TypedDict, total=False):
    perPage: int
    timespan: int
    ip: str
    mac: str
    description: str


class _SwitchAPI(Protocol):
    def getDeviceSwitchPorts(self, serial: str) -> object: ...

    def getDeviceSwitchRoutingInterfaces(self, serial: str, **kwargs: object) -> object: ...

    def getNetworkSwitchStacks(self, networkId: str) -> object: ...

    def getNetworkSwitchStackRoutingInterfaces(
        self, networkId: str, switchStackId: str, **kwargs: object
    ) -> object: ...

    def updateDeviceSwitchPort(
        self, serial: str, portId: str, **kwargs: object
    ) -> object: ...


class _DevicesAPI(Protocol):
    def createDeviceLiveToolsMacTable(self, serial: str, **kwargs: object) -> object: ...

    def getDeviceLiveToolsMacTable(self, serial: str, macTableId: str) -> object: ...

    def createDeviceLiveToolsPortsCycle(
        self, serial: str, ports: list[str]
    ) -> object: ...

    def getDeviceLiveToolsPortsCycle(self, serial: str, id: str) -> object: ...

    def createDeviceLiveToolsCableTest(
        self, serial: str, ports: list[str]
    ) -> object: ...

    def getDeviceLiveToolsCableTest(self, serial: str, id: str) -> object: ...


class _ApplianceAPI(Protocol):
    def getNetworkApplianceVlans(self, networkId: str) -> object: ...


class _Dashboard(Protocol):
    organizations: _OrganizationsAPI
    networks: _NetworksAPI
    devices: _DevicesAPI
    switch: _SwitchAPI
    appliance: _ApplianceAPI


class _MerakiSDK(Protocol):
    APIError: type[Exception]

    def DashboardAPI(
        self,
        api_key: str | None = None,
        *,
        suppress_logging: bool = False,
        single_request_timeout: int = 60,
        maximum_retries: int = 5,
    ) -> _Dashboard: ...


_meraki_sdk: _MerakiSDK = cast(_MerakiSDK, import_module("meraki"))


class _QuitRequested(Exception):
    pass


def prompt_input(prompt: str) -> str:
    response = input(prompt)
    if response.strip().casefold() == "q":
        raise _QuitRequested
    return response


class _MerakiAPIErrorDetails(Protocol):
    status: int | None


def _api_records(response: object, endpoint: str) -> list[dict[str, Any]]:
    if not isinstance(response, list):
        raise TypeError(f"Meraki API returned an invalid {endpoint} response.")

    records: list[dict[str, Any]] = []
    for record in cast(list[object], response):
        if not isinstance(record, dict):
            raise TypeError(f"Meraki API returned an invalid {endpoint} record.")
        records.append(cast(dict[str, Any], record))
    return records


def _api_record(response: object, endpoint: str) -> dict[str, Any]:
    if not isinstance(response, dict):
        raise TypeError(f"Meraki API returned an invalid {endpoint} response.")
    return cast(dict[str, Any], response)


def normalize_mac(mac: str) -> str:
    return "".join(character for character in mac if character.isalnum()).upper()


def full_mac_address(value: str) -> str | None:
    if not re.fullmatch(r"(?:[0-9a-fA-F]{12}|[0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5})", value):
        return None
    mac = normalize_mac(value)
    if len(mac) != 12:
        return None
    return ":".join(mac[index:index + 2] for index in range(0, 12, 2)).lower()


def mac_fragment(value: str) -> str | None:
    if not re.fullmatch(r"[0-9a-fA-F]{2}(?:[0-9a-fA-F:.-]*[0-9a-fA-F])?", value):
        return None
    fragment = normalize_mac(value)
    return fragment if 4 <= len(fragment) <= 12 else None


def is_mac_randomized(mac: str | None) -> bool:
    clean_mac = normalize_mac(mac or "")
    return len(clean_mac) >= 2 and clean_mac[1] in "26AE"


def display_mac(mac: str | None) -> str:
    if not mac:
        return "Unknown"
    mac_type = "RANDOMIZED" if is_mac_randomized(mac) else "HARDWARE"
    return f"{mac} [{mac_type}]"


def read_choice(prompt: str, choices: set[str]) -> str:
    while True:
        choice = prompt_input(prompt).strip().lower()
        if choice in choices:
            return choice
        labels = ["(blank)" if not item else item for item in sorted(choices)]
        print(f"Enter one of: {', '.join(labels)}")


def choose_network(networks: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not networks:
        print("[!] No networks are available.")
        return None

    print("\nAvailable networks:")
    for index, network in enumerate(networks, start=1):
        network_type = ", ".join(network.get("productTypes") or []) or "Unknown type"
        print(f"  {index}. {network.get('name', 'Unnamed')} [{network_type}]")
    print("  0. Exit")

    while True:
        selection = prompt_input("Select a network: ").strip()
        if selection == "0":
            return None
        if selection.isdigit() and 1 <= int(selection) <= len(networks):
            return networks[int(selection) - 1]
        print(f"Enter a number from 1 to {len(networks)}, or 0 to exit.")


class MerakiLookup:
    def __init__(
        self, dashboard: _Dashboard, network: dict[str, Any], api_key: str
    ) -> None:
        self.dashboard = dashboard
        self._live_tool_dashboard: _Dashboard | None = None
        self._api_key = api_key
        self.network = network
        self.network_id: str = network["id"]
        self._devices: list[dict[str, Any]] | None = None
        self._ports: dict[str, list[dict[str, Any]]] = {}
        self._clients: dict[tuple[str, str, int | None], list[dict[str, Any]]] = {}
        self._vlans: list[dict[str, Any]] | None = None

    def refresh_cached_data(self) -> None:
        self._devices = None
        self._ports.clear()
        self._clients.clear()
        self._vlans = None

    def get_clients(
        self,
        *,
        ip: str | None = None,
        mac: str | None = None,
        description: str | None = None,
        timespan: int | None = None,
    ) -> list[dict[str, Any]]:
        filters = [
            (name, value)
            for name, value in (
                ("ip", ip),
                ("mac", mac),
                ("description", description),
            )
            if value is not None
        ]
        if len(filters) > 1:
            raise ValueError("Client lookup accepts only one API filter at a time.")

        filter_name, filter_value = filters[0] if filters else ("all", "")
        cache_key = (filter_name, filter_value, timespan)

        if cache_key not in self._clients:
            options: _ClientQueryOptions = {"perPage": 5000}
            if filter_name == "ip":
                options["ip"] = filter_value
            elif filter_name == "mac":
                options["mac"] = filter_value
            elif filter_name == "description":
                options["description"] = filter_value
            if timespan is not None:
                options["timespan"] = timespan
            response = self.dashboard.networks.getNetworkClients(
                self.network_id, total_pages="all", **options
            )
            self._clients[cache_key] = _api_records(
                response, "network clients"
            )
        return self._clients[cache_key]

    def get_devices(self) -> list[dict[str, Any]]:
        if self._devices is None:
            self._devices = _api_records(
                self.dashboard.networks.getNetworkDevices(self.network_id),
                "network devices",
            )
        return self._devices

    def get_switches(self) -> list[dict[str, Any]]:
        return [
            device
            for device in self.get_devices()
            if "switch" in (device.get("productType") or "").lower()
        ]

    def get_ports(self, serial: str) -> list[dict[str, Any]]:
        if serial not in self._ports:
            self._ports[serial] = _api_records(
                self.dashboard.switch.getDeviceSwitchPorts(serial), "switch ports"
            )
        return self._ports[serial]

    def supports_appliance_vlans(self) -> bool:
        product_types = self.network.get("productTypes")
        return isinstance(product_types, list) and "appliance" in product_types

    def get_switch_vlans(self) -> list[dict[str, Any]]:
        switches = self.get_switches()
        stacks = _api_records(
            self.dashboard.switch.getNetworkSwitchStacks(self.network_id),
            "switch stacks",
        )
        stacked_serials: set[str] = set()
        vlans_by_id: dict[str, dict[str, Any]] = {}

        for stack in stacks:
            stack_id = stack.get("id")
            if not isinstance(stack_id, str) or not stack_id:
                continue
            serials = stack.get("serials")
            if isinstance(serials, list):
                stacked_serials.update(
                    str(serial) for serial in cast(list[object], serials)
                )
            interfaces = _api_records(
                self.dashboard.switch.getNetworkSwitchStackRoutingInterfaces(
                    self.network_id, stack_id, mode="vlan"
                ),
                "switch stack VLAN interfaces",
            )
            self._collect_switch_vlans(interfaces, vlans_by_id)

        for switch in switches:
            serial = switch.get("serial")
            if not isinstance(serial, str) or serial in stacked_serials:
                continue
            interfaces = _api_records(
                self.dashboard.switch.getDeviceSwitchRoutingInterfaces(
                    serial, mode="vlan"
                ),
                "switch VLAN interfaces",
            )
            self._collect_switch_vlans(interfaces, vlans_by_id)

        return sorted(vlans_by_id.values(), key=lambda vlan: int(vlan["id"]))

    @staticmethod
    def _collect_switch_vlans(
        interfaces: list[dict[str, Any]],
        vlans_by_id: dict[str, dict[str, Any]],
    ) -> None:
        for interface in interfaces:
            vlan_id = interface.get("vlanId")
            if vlan_id is None:
                continue
            key = str(vlan_id)
            existing = vlans_by_id.get(key)
            if existing is None:
                vlans_by_id[key] = {
                    "id": vlan_id,
                    "name": interface.get("name") or "Unnamed",
                    "subnet": interface.get("subnet") or "N/A",
                    "applianceIp": interface.get("interfaceIp") or "N/A",
                }
                continue
            if existing.get("name") == "Unnamed" and interface.get("name"):
                existing["name"] = interface["name"]
            if existing.get("subnet") == "N/A" and interface.get("subnet"):
                existing["subnet"] = interface["subnet"]
            if existing.get("applianceIp") == "N/A" and interface.get("interfaceIp"):
                existing["applianceIp"] = interface["interfaceIp"]

    def get_vlans(self) -> list[dict[str, Any]]:
        if self._vlans is None:
            if self.supports_appliance_vlans():
                self._vlans = _api_records(
                    self.dashboard.appliance.getNetworkApplianceVlans(
                        self.network_id
                    ),
                    "VLANs",
                )
            else:
                self._vlans = self.get_switch_vlans()
        return self._vlans

    def vlan_name(self, vlan_id: Any) -> str:
        if vlan_id is None:
            return "N/A"
        try:
            vlan = next(
                (item for item in self.get_vlans() if str(item.get("id")) == str(vlan_id)),
                None,
            )
        except _meraki_sdk.APIError:
            print(f"[!] Could not resolve the name for VLAN {vlan_id}.")
            return str(vlan_id)
        return f"{vlan_id} ({vlan.get('name', 'Unnamed')})" if vlan else str(vlan_id)

    def find_ports(self, query: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        needle = " ".join(query.split()).casefold()
        matches: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for switch in self.get_switches():
            for port in self.get_ports(switch["serial"]):
                port_name = port.get("name") or f"Port {port.get('portId')}"
                normalized_name = " ".join(port_name.split()).casefold()
                if needle in normalized_name:
                    matches.append((switch, port))
        return matches

    @staticmethod
    def _is_ip_fragment(query: str) -> bool:
        return "." in query and all(
            character.isdigit() or character == "." for character in query
        )

    @staticmethod
    def _parse_ip_subnet(
        query: str,
    ) -> ipaddress.IPv4Network | ipaddress.IPv6Network | None:
        if "/" not in query:
            return None
        try:
            return ipaddress.ip_network(query, strict=False)
        except ValueError:
            return None

    @staticmethod
    def _ip_in_subnet(
        value: Any, subnet: ipaddress.IPv4Network | ipaddress.IPv6Network
    ) -> bool:
        if value is None:
            return False
        try:
            address = ipaddress.ip_address(str(value))
        except ValueError:
            return False
        return address.version == subnet.version and address in subnet

    @staticmethod
    def _contains_text(value: Any, query: str) -> bool:
        if value is None:
            return False
        return query.casefold() in str(value).casefold()

    def search_clients(self, query: str) -> list[dict[str, Any]]:
        clients = self.get_clients(timespan=CLIENT_SEARCH_TIMESPAN)
        subnet = self._parse_ip_subnet(query)
        if subnet is not None:
            return [
                client
                for client in clients
                if self._ip_in_subnet(client.get("ip"), subnet)
            ]
        if self._is_ip_fragment(query):
            return [
                client
                for client in clients
                if self._contains_text(client.get("ip"), query)
            ]

        normalized_mac_query = normalize_mac(query)
        if ":" in query:
            return [
                client
                for client in clients
                if normalized_mac_query
                and normalized_mac_query in normalize_mac(client.get("mac") or "")
            ]

        text_fields = (
            "ip",
            "description",
            "dhcpHostname",
            "recentDeviceName",
            "manufacturer",
        )
        return [
            client
            for client in clients
            if any(
                self._contains_text(client.get(field), query)
                for field in text_fields
            )
            or (
                bool(normalized_mac_query)
                and normalized_mac_query in normalize_mac(client.get("mac") or "")
            )
        ]

    def search_network_devices(self, query: str) -> list[dict[str, Any]]:
        devices = self.get_devices()
        subnet = self._parse_ip_subnet(query)
        if subnet is not None:
            return [
                device
                for device in devices
                if self._ip_in_subnet(device.get("lanIp"), subnet)
            ]
        if self._is_ip_fragment(query):
            return [
                device
                for device in devices
                if self._contains_text(device.get("lanIp"), query)
            ]

        normalized_mac_query = normalize_mac(query)
        if ":" in query:
            return [
                device
                for device in devices
                if normalized_mac_query
                and normalized_mac_query in normalize_mac(device.get("mac") or "")
            ]

        text_fields = ("lanIp", "name", "model", "serial")
        return [
            device
            for device in devices
            if any(
                self._contains_text(device.get(field), query)
                for field in text_fields
            )
            or (
                bool(normalized_mac_query)
                and normalized_mac_query in normalize_mac(device.get("mac") or "")
            )
        ]

    def find_clients(self, query_type: str, query: str) -> list[dict[str, Any]]:
        if query_type == "ip":
            clients = self.get_clients(ip=query)
            return [client for client in clients if client.get("ip") == query]
        if query_type == "mac":
            clients = self.get_clients(mac=query)
            normalized_query = normalize_mac(query)
            return [
                client
                for client in clients
                if normalize_mac(client.get("mac") or "") == normalized_query
            ]
        if query_type == "description":
            needle = " ".join(query.split()).casefold()
            return [
                client
                for client in self.get_clients(description=query)
                if needle
                in " ".join(str(client.get("description") or "").split()).casefold()
            ]

        matching_ports = self.find_ports(query)
        if not matching_ports:
            return []
        clients = self.get_clients()
        port_keys = {
            (switch["serial"], str(port.get("portId")))
            for switch, port in matching_ports
        }
        return [
            client
            for client in clients
            if (client.get("recentDeviceSerial"), str(client.get("switchport")))
            in port_keys
        ]

    def find_network_devices(
        self, query_type: str, query: str
    ) -> list[dict[str, Any]]:
        if query_type == "ip":
            return [device for device in self.get_devices() if device.get("lanIp") == query]
        normalized_query = normalize_mac(query)
        return [
            device
            for device in self.get_devices()
            if normalize_mac(device.get("mac") or "") == normalized_query
        ]

    def switch_name(self, serial: str | None) -> str:
        device = next(
            (item for item in self.get_devices() if item.get("serial") == serial),
            None,
        )
        if not device:
            return serial or "Unknown switch"
        return device.get("name") or device.get("model") or serial or "Unknown switch"

    def describe_client(
        self, client: dict[str, Any], include_port_action: bool = True
    ) -> None:
        serial = client.get("recentDeviceSerial")
        port_id = client.get("switchport")
        switch_name = self.switch_name(serial) if serial else "Wireless/Unknown"
        print(
            f"  IP: {client.get('ip') or 'N/A'} | "
            f"MAC: {display_mac(client.get('mac'))} | "
            f"Name: {client.get('description') or client.get('dhcpHostname') or 'Unnamed'}"
        )
        print(
            f"  OS: {client.get('os') or 'Unknown'} | "
            f"Predicted: {client.get('deviceTypePrediction') or 'Unknown'} | "
            f"Vendor: {client.get('manufacturer') or 'Unknown'}"
        )
        lldp_data = client.get("lldp")
        if isinstance(lldp_data, list):
            lldp_description = (
                str(cast(list[object], lldp_data)[0]) if lldp_data else "N/A"
            )
        elif isinstance(lldp_data, dict):
            lldp_description = ", ".join(
                f"{key}: {value}"
                for key, value in cast(dict[str, Any], lldp_data).items()
            )
        else:
            lldp_description = str(lldp_data) if lldp_data else "N/A"
        print(f"  LLDP/CDP: {lldp_description}")
        last_seen = client.get("lastSeen")
        if isinstance(last_seen, (int, float)):
            try:
                last_seen_text = datetime.fromtimestamp(last_seen, timezone.utc).isoformat()
            except (OverflowError, OSError, ValueError):
                last_seen_text = "Unknown"
        else:
            last_seen_text = "Unknown"
        print(f"  Status: {client.get('status') or 'Unknown'} | Last seen: {last_seen_text}")
        print(f"  Last reported device: {switch_name} | Switch port: {port_id or 'N/A'}")
        if include_port_action and serial and port_id:
            self.offer_port_actions(serial, str(port_id))

    def offer_port_actions(self, serial: str, port_id: str) -> None:
        if read_choice("Open this switch port? [y/N]: ", {"y", "n", ""}) != "y":
            return
        self.port_actions(serial, port_id)

    def port_actions(self, serial: str, port_id: str) -> None:
        skip_refresh = False
        port: dict[str, Any] | None = None
        while True:
            if not skip_refresh:
                self.refresh_cached_data()
                port = next(
                    (
                        item
                        for item in self.get_ports(serial)
                        if str(item.get("portId")) == port_id
                    ),
                    None,
                )
            if not port:
                print(f"[!] Port {port_id} was not found on {self.switch_name(serial)}.")
                return
            skip_refresh = False
            switch_name = self.switch_name(serial)
            print(f"\n{switch_name} — port {port_id}: {port.get('name') or 'Unnamed'}")
            print(f"  Type: {port.get('type') or 'Unknown'}")
            print(f"  Enabled: {port.get('enabled', 'Unknown')}")
            print(f"  VLAN: {self.vlan_name(port.get('vlan'))}")
            print(f"  Link: {port.get('linkNegotiation') or 'Unknown'}")
            print("  1. View recent clients on this port")
            print("  2. Change this port's VLAN")
            print("  3. Clear this port's Sticky MAC allow list")
            print("  4. Cycle this port")
            print("  5. Run a cable test on this port")
            print("  0. Back")
            choice = read_choice(
                "Select an action: ", {"0", "1", "2", "3", "4", "5"}
            )
            if choice == "0":
                return
            if choice == "1":
                self.show_port_clients(serial, port_id)
            elif choice == "2":
                self.change_port_vlan(serial, port_id, port)
            elif choice == "3":
                self.clear_sticky_mac_allow_list(serial, port_id, port)
            elif choice == "4":
                self.cycle_port(serial, port_id)
                skip_refresh = True
            elif choice == "5":
                self.run_cable_test(serial, port_id)

            if read_choice(
                "Run another action on this port? [y/N]: ", {"y", "n", ""}
            ) != "y":
                return

    def show_port_clients(self, serial: str, port_id: str) -> None:
        clients = [
            client
            for client in self.get_clients()
            if client.get("recentDeviceSerial") == serial
            and str(client.get("switchport")) == port_id
        ]
        print(
            "\n[*] Showing recent clients reported on this port (including offline clients). "
            "This is separate from the port's Sticky MAC allow list:"
        )
        if not clients:
            print("  No recent clients were reported on this port.")
            return
        for client in clients:
            print(
                f"  {display_mac(client.get('mac'))} | "
                f"{client.get('ip') or 'No IP'} | "
                f"{client.get('description') or client.get('dhcpHostname') or 'Unnamed'} | "
                f"Status: {client.get('status') or 'Unknown'}"
            )

    def clear_sticky_mac_allow_list(
        self, serial: str, port_id: str, port: dict[str, Any]
    ) -> None:
        if port.get("accessPolicyType") != "Sticky MAC allow list":
            print(
                "[!] This port is not configured with the "
                "'Sticky MAC allow list' access policy."
            )
            return

        sticky_macs = port.get("stickyMacAllowList")
        if not isinstance(sticky_macs, list):
            print("[!] The port's Sticky MAC allow list was not returned by the API.")
            return
        sticky_macs = cast(list[object], sticky_macs)
        if not sticky_macs:
            print("[*] This port's Sticky MAC allow list is already empty.")
            return

        print(f"\nSticky MACs on {self.switch_name(serial)} port {port_id}:")
        for mac in sticky_macs:
            print(f"  {str(mac)}")
        print(
            f"This will clear {len(sticky_macs)} Sticky MAC "
            f"{'entry' if len(sticky_macs) == 1 else 'entries'} from this port."
        )
        if read_choice(
            "Clear this port's Sticky MAC allow list? [y/N]: ", {"y", "n", ""}
        ) != "y":
            print("[*] Sticky MAC allow-list change cancelled.")
            return

        try:
            self.dashboard.switch.updateDeviceSwitchPort(
                serial, port_id, stickyMacAllowList=[]
            )
        except _meraki_sdk.APIError as error:
            print(f"[!] Could not clear the port's Sticky MAC allow list: {error}")
            return

        port["stickyMacAllowList"] = []
        print(f"[*] Cleared the Sticky MAC allow list on port {port_id}.")

    def cycle_port(self, serial: str, port_id: str) -> None:
        print(
            f"Cycling {self.switch_name(serial)} port {port_id} will interrupt "
            "connected devices."
        )
        if read_choice("Cycle this port? [y/N]: ", {"y", "n", ""}) != "y":
            print("[*] Port cycle cancelled.")
            return

        try:
            self._get_live_tool_dashboard().devices.createDeviceLiveToolsPortsCycle(
                serial,
                ports=[port_id],
            )
        except _meraki_sdk.APIError as error:
            error_details = cast(_MerakiAPIErrorDetails, error)
            if error_details.status is None or error_details.status >= 500:
                print(
                    "[!] The connection was lost while submitting the cycle. "
                    "The switch may have completed it; no follow-up API request "
                    "will be made."
                )
                return
            print(f"[!] Could not start port cycle on port {port_id}: {error}")
            return

        print(
            f"[*] Port cycle request sent for {self.switch_name(serial)} "
            f"port {port_id}. Assuming the cycle completed."
        )

    def _get_live_tool_dashboard(self) -> _Dashboard:
        if self._live_tool_dashboard is None:
            self._live_tool_dashboard = _meraki_sdk.DashboardAPI(
                self._api_key,
                suppress_logging=True,
                single_request_timeout=5,
                maximum_retries=1,
            )
        return self._live_tool_dashboard

    def _wait_for_api_connection(
        self, serial: str, operation: str
    ) -> None:
        dashboard = self._get_live_tool_dashboard()
        deadline = time.monotonic() + 60
        while True:
            try:
                _api_records(
                    dashboard.switch.getDeviceSwitchPorts(serial), "switch ports"
                )
            except _meraki_sdk.APIError as error:
                error_details = cast(_MerakiAPIErrorDetails, error)
                if error_details.status is not None and error_details.status < 500:
                    print(f"[!] Could not reconnect to the Meraki API: {error}")
                    return
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    print("[!] Timed out waiting for the Meraki API connection.")
                    return
                print(
                    f"[!] Connection lost during {operation}. Retrying for up to "
                    f"{int(remaining)} more seconds..."
                )
                time.sleep(min(2, remaining))
                continue

            print("[*] Meraki API connection restored.")
            print(
                f"[!] The {operation} was not resubmitted; its result could not "
                "be confirmed."
            )
            return

    def run_cable_test(self, serial: str, port_id: str) -> None:
        if read_choice(
            f"Run a cable test on {self.switch_name(serial)} port {port_id}? [y/N]: ",
            {"y", "n", ""},
        ) != "y":
            print("[*] Cable test cancelled.")
            return

        dashboard = self._get_live_tool_dashboard()
        try:
            creation = _api_record(
                dashboard.devices.createDeviceLiveToolsCableTest(
                    serial, ports=[port_id]
                ),
                "cable test job",
            )
        except _meraki_sdk.APIError as error:
            error_details = cast(_MerakiAPIErrorDetails, error)
            if error_details.status is None or error_details.status >= 500:
                print(
                    "[!] Connection lost while submitting the cable test. "
                    "The switch may have accepted it; the request will not be "
                    "resubmitted."
                )
                self._wait_for_api_connection(serial, "cable test")
                return
            print(f"[!] Could not start cable test on port {port_id}: {error}")
            return

        job_id = creation.get("cableTestId")
        if not isinstance(job_id, str) or not job_id:
            print(
                "[!] The cable test request was accepted, but the API did not "
                "return a job ID, so its result cannot be retrieved."
            )
            return

        try:
            job = self._wait_for_live_tool_job(
                serial,
                job_id,
                dashboard.devices.getDeviceLiveToolsCableTest,
                "cable test",
            )
        except _meraki_sdk.APIError as error:
            print(
                f"[!] Could not retrieve results for cable test job {job_id}: {error}"
            )
            return
        except TimeoutError as error:
            print(f"[!] Could not confirm cable test job {job_id}: {error}")
            return

        print(f"[*] Cable test job status: {job['status']}")
        self.print_live_tool_results(job)

    @staticmethod
    def _wait_for_live_tool_job(
        serial: str,
        job_id: str,
        get_job: Callable[[str, str], object],
        job_type: str,
    ) -> dict[str, Any]:
        deadline = time.monotonic() + 60
        terminal_statuses = {"complete", "completed", "failed", "error", "cancelled"}
        while True:
            try:
                response = get_job(serial, job_id)
            except _meraki_sdk.APIError as error:
                error_details = cast(_MerakiAPIErrorDetails, error)
                if error_details.status is not None and error_details.status < 500:
                    raise
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(
                        "the API connection was not restored within 60 seconds; "
                        f"last error: {error}"
                    ) from error
                print(
                    f"[!] Connection lost while checking the {job_type} job. "
                    f"Retrying for up to {int(remaining)} more seconds..."
                )
                time.sleep(min(2, remaining))
                continue
            job = _api_record(response, f"{job_type} job")
            status = job.get("status")
            if not isinstance(status, str) or not status:
                raise TypeError(f"Meraki API returned no status for the {job_type} job.")
            if status.casefold() in terminal_statuses:
                return job
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"the job did not finish within 60 seconds; "
                    f"last reported status: {status}"
                )
            print(f"[*] {job_type.capitalize()} job status: {status}; waiting...")
            time.sleep(2)

    @staticmethod
    def print_live_tool_results(job: dict[str, Any]) -> None:
        results = job.get("results")
        if not isinstance(results, list):
            print("[!] No results were returned by the live tool job.")
            return
        if not results:
            print("[!] The cable test job completed without returning port results.")
            return

        result_records = _api_records(cast(list[object], results), "live tool results")
        for result in result_records:
            port = result.get("port", "Unknown")
            status = result.get("status", "Unknown")
            speed = result.get("speedMbps")
            summary = f"  Port {port}: {status}"
            if speed is not None:
                summary += f", {speed} Mbps"
            print(summary)

            error = result.get("error")
            if error:
                print(f"    Error: {error}")

            pairs = result.get("pairs")
            if not isinstance(pairs, list):
                continue
            pair_records = _api_records(cast(list[object], pairs), "cable pair results")
            for pair in pair_records:
                pair_index = pair.get("index")
                pair_status = str(pair.get("status") or "Unknown")
                pair_label = (
                    f"Pair {pair_index + 1}"
                    if isinstance(pair_index, int)
                    else "Pair"
                )
                pair_result = f"    {pair_label}: {pair_status}"
                length = pair.get("lengthMeters")
                if length is not None:
                    pair_result += f", {length} m"
                print(pair_result)

    def change_port_vlan(
        self, serial: str, port_id: str, port: dict[str, Any]
    ) -> None:
        if port.get("type") not in {"access", "trunk"}:
            print("[!] VLAN changes are only supported for access and trunk ports.")
            return

        vlan_ids: set[str] = set()
        try:
            vlans = self.get_vlans()
        except _meraki_sdk.APIError as error:
            print(f"[!] Could not retrieve the VLAN list: {error}")
            vlans = []
        if vlans:
            self.print_vlans(vlans)
            if self.supports_appliance_vlans():
                vlan_ids = {str(vlan.get("id")) for vlan in vlans}
        else:
            print("[*] No VLAN list is available; enter a VLAN ID to assign.")

        new_vlan_id = prompt_input(
            "Enter the target VLAN ID (or blank to cancel): "
        ).strip()
        if not new_vlan_id:
            return
        try:
            target_vlan = int(new_vlan_id)
        except ValueError:
            print("[!] VLAN IDs must be numbers from 1 to 4094.")
            return
        if not 1 <= target_vlan <= 4094:
            print("[!] VLAN IDs must be numbers from 1 to 4094.")
            return
        new_vlan_id = str(target_vlan)
        if vlan_ids and new_vlan_id not in vlan_ids:
            print("[!] Enter a VLAN ID from the list.")
            return

        current_vlan = port.get("vlan")
        if str(current_vlan) == new_vlan_id:
            print("[*] That VLAN is already assigned to this port.")
            return
        port_type = port.get("type")
        vlan_role = "native VLAN" if port_type == "trunk" else "access VLAN"
        print(
            f"Change {self.switch_name(serial)} port {port_id} {vlan_role} "
            f"from {current_vlan} to {new_vlan_id}?"
        )
        if read_choice("This can interrupt connected devices. Continue? [y/N]: ", {"y", "n", ""}) != "y":
            print("[*] VLAN change cancelled.")
            return

        try:
            self.dashboard.switch.updateDeviceSwitchPort(
                serial, port_id, vlan=target_vlan
            )
        except _meraki_sdk.APIError as error:
            print(f"[!] Could not update the switch port VLAN: {error}")
            return
        port["vlan"] = target_vlan
        print(f"[*] Port {port_id} VLAN changed to {new_vlan_id}.")

    @staticmethod
    def print_vlans(vlans: list[dict[str, Any]]) -> None:
        if not vlans:
            print("No VLANs found.")
            return
        id_width = max(8, max(len(str(vlan.get("id", "N/A"))) for vlan in vlans))
        name_width = max(
            50,
            max(len(str(vlan.get("name") or "Unnamed")) for vlan in vlans) + 2,
        )
        subnet_width = max(
            22,
            max(len(str(vlan.get("subnet") or "N/A")) for vlan in vlans) + 2,
        )
        gateway_width = max(
            18,
            max(
                len(str(vlan.get("applianceIp") or "N/A"))
                for vlan in vlans
            ),
        )
        print(
            f"\n{'ID':<{id_width}} {'Name':<{name_width}} "
            f"{'Subnet':<{subnet_width}} {'Gateway IP':<{gateway_width}}"
        )
        print("-" * (id_width + name_width + subnet_width + gateway_width + 3))
        for vlan in vlans:
            print(
                f"{str(vlan.get('id', 'N/A')):<{id_width}} "
                f"{str(vlan.get('name') or 'Unnamed'):<{name_width}} "
                f"{str(vlan.get('subnet') or 'N/A'):<{subnet_width}} "
                f"{str(vlan.get('applianceIp') or 'N/A'):<{gateway_width}}"
            )

    def search_live_mac_table(
        self, mac: str
    ) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        """Search by a full MAC (filtered by Meraki) or a partial MAC (filtered locally)."""
        full_mac = full_mac_address(mac)
        wanted = normalize_mac(mac)
        switches = self.get_switches()
        if not switches:
            print("[!] No switches are available for the live MAC-table search.")
            return []

        print(
            "[*] Checking switch MAC tables. A blocked device may not appear, "
            "and matches on uplinks may not identify its physical port."
        )
        dashboard = self._get_live_tool_dashboard()
        matches: list[tuple[dict[str, Any], dict[str, Any]]] = []
        failures = 0
        for switch in switches:
            serial = switch.get("serial")
            if not isinstance(serial, str) or not serial:
                print("[!] Cannot check a switch without a serial number.")
                failures += 1
                continue
            print(f"[*] Checking {switch.get('name') or serial} ({serial})...")
            try:
                creation = _api_record(
                    dashboard.devices.createDeviceLiveToolsMacTable(serial, mac=full_mac)
                    if full_mac else dashboard.devices.createDeviceLiveToolsMacTable(serial),
                    "MAC table job",
                )
                job_id = creation.get("macTableId")
                if not isinstance(job_id, str) or not job_id:
                    raise TypeError("MAC table job response did not contain a job ID.")
                job = self._wait_for_live_tool_job(
                    serial, job_id, dashboard.devices.getDeviceLiveToolsMacTable,
                    "MAC table",
                )
                if job["status"].casefold() not in {"complete", "completed"}:
                    print(
                        f"[!] MAC table job on {serial} {job['status']}: "
                        f"{job.get('error') or 'no error details provided'}"
                    )
                    failures += 1
                    continue
                entries = _api_records(job.get("entries"), "MAC table entries")
                for entry in entries:
                    entry_mac = entry.get("mac")
                    interface = entry.get("port")
                    if not isinstance(entry_mac, str) or not isinstance(interface, str) or not interface:
                        raise TypeError("MAC table entry is missing its MAC address or interface.")
                    if wanted in normalize_mac(entry_mac):
                        matches.append((switch, entry))
            except (_meraki_sdk.APIError, TimeoutError, TypeError) as error:
                print(f"[!] Could not check MAC table on {serial}: {error}")
                failures += 1

        if failures:
            print(f"[!] Live MAC-table search incomplete: {failures} switch(es) failed.")
        if not matches:
            print("[*] No MAC-table matches were returned; this does not prove the device is disconnected.")
        return matches

    def open_live_mac_port(
        self, switch: dict[str, Any], entry: dict[str, Any], *, direct: bool
    ) -> None:
        serial = str(switch["serial"])
        interface = str(entry["port"])
        print(
            f"\nLive MAC-table observation on {self.switch_name(serial)} "
            f"({serial}) | Interface: {interface} | "
            f"VLAN: {entry.get('vlanId', 'N/A')} | MAC: {entry['mac']}"
        )
        print("[!] This may be an uplink, not the device's physical access port.")
        try:
            matching_ports = [
                port for port in self.get_ports(serial)
                if str(port.get("portId")) == interface
            ]
        except _meraki_sdk.APIError as error:
            print(f"[!] Could not retrieve switch ports for {serial}: {error}")
            return
        if len(matching_ports) != 1:
            print(
                "[!] The interface could not be matched exactly to a switch "
                "port ID; verify it in Dashboard before taking action."
            )
            return
        if direct:
            self.port_actions(serial, interface)
        else:
            self.offer_port_actions(serial, interface)

    def locate_mac_port(self) -> None:
        while True:
            query = prompt_input(
                "\nEnter the MAC address of the device plugged into the port "
                "(full or partial, at least 4 hex digits, e.g. the last 4; "
                "blank to return): "
            ).strip()
            if not query:
                return
            mac = full_mac_address(query) or mac_fragment(query)
            if mac is None:
                print("[!] Enter at least 4 hex digits of the MAC address.")
                continue
            break

        matches = self.search_live_mac_table(mac)
        if not matches:
            return
        if len(matches) == 1:
            self.open_live_mac_port(*matches[0], direct=True)
            return

        print("\nMAC-table matches (some may be uplinks):")
        for index, (switch, entry) in enumerate(matches, start=1):
            print(
                f"  {index}. {switch.get('name') or switch['serial']} "
                f"({switch['serial']}) | Interface {entry['port']} | "
                f"VLAN {entry.get('vlanId', 'N/A')} | MAC {entry['mac']}"
            )
        choices = {"0", *(str(index) for index in range(1, len(matches) + 1))}
        selection = read_choice("Select a match, or 0 to return: ", choices)
        if selection != "0":
            self.open_live_mac_port(*matches[int(selection) - 1], direct=True)

    def lookup(self) -> None:
        while True:
            query = prompt_input(
                "\nSearch by IP, MAC, switch port name, or client description "
                "(blank to return to the network menu): "
            ).strip()
            if not query:
                return
            self.refresh_cached_data()
            if not self._lookup_once(query):
                return

    def _lookup_once(self, query: str) -> bool:
        subnet = self._parse_ip_subnet(query)
        ip_fragment = self._is_ip_fragment(query)
        mac_fragment = ":" in query
        mac = full_mac_address(query)
        ports = [] if subnet is not None or ip_fragment or mac_fragment or mac else self.find_ports(query)
        clients = self.search_clients(query)
        devices = self.search_network_devices(query)
        live_matches: list[tuple[dict[str, Any], dict[str, Any]]] = []
        if mac and read_choice(
            "Search live switch MAC tables too? This may take time. [y/N]: ",
            {"y", "n", ""},
        ) == "y":
            live_matches = self.search_live_mac_table(mac)
        port_keys = {
            (switch["serial"], str(port.get("portId")))
            for switch, port in ports
        }
        clients_on_matching_ports = (
            [
                client
                for client in self.get_clients(timespan=CLIENT_SEARCH_TIMESPAN)
                if (
                    client.get("recentDeviceSerial"),
                    str(client.get("switchport")),
                )
                in port_keys
            ]
            if port_keys
            else []
        )

        all_clients: list[dict[str, Any]] = []
        seen_clients: set[tuple[str, str, str, str]] = set()
        for client in clients + clients_on_matching_ports:
            identity = (
                str(client.get("mac") or ""),
                str(client.get("ip") or ""),
                str(client.get("recentDeviceSerial") or ""),
                str(client.get("switchport") or ""),
            )
            if identity not in seen_clients:
                seen_clients.add(identity)
                all_clients.append(client)

        if not ports and not all_clients and not devices and not live_matches:
            print("[*] No clients, devices, or switch ports matched that search.")
            return (
                read_choice(
                    "\nPress Enter to search again, or 0 to return to the network menu: ",
                    {"", "0"},
                )
                == ""
            )

        results: list[
            tuple[str, dict[str, Any], dict[str, Any] | None]
        ] = []
        results.extend(("port", switch, port) for switch, port in ports)
        results.extend(("client", client, None) for client in all_clients)
        results.extend(("device", device, None) for device in devices)
        results.extend(("mac_table", switch, entry) for switch, entry in live_matches)

        if len(results) == 1 and results[0][0] == "client":
            self.describe_client(results[0][1])
            return True

        def result_label(
            result: tuple[str, dict[str, Any], dict[str, Any] | None]
        ) -> str:
            kind, record, detail = result
            if kind == "port" and detail is not None:
                return (
                    f"Switch port | {record.get('name') or record.get('model')} | "
                    f"Port {detail.get('portId')} | {detail.get('name') or 'Unnamed'} | "
                    f"VLAN {detail.get('vlan', 'N/A')}"
                )
            if kind == "client":
                return (
                    f"Client | {record.get('description') or record.get('dhcpHostname') or 'Unnamed'} | "
                    f"IP {record.get('ip') or 'N/A'} | MAC {record.get('mac') or 'N/A'} | "
                    f"Status {record.get('status') or 'Unknown'}"
                )
            if kind == "mac_table" and detail is not None:
                return (
                    f"Live MAC table | {record.get('name') or record.get('serial')} | "
                    f"Interface {detail.get('port')} | VLAN {detail.get('vlanId', 'N/A')} | "
                    f"MAC {detail.get('mac')}"
                )
            return (
                f"Meraki device | {record.get('name') or record.get('model') or 'Unnamed'} | "
                f"IP {record.get('lanIp') or 'N/A'} | MAC {record.get('mac') or 'N/A'}"
            )

        while True:
            print("\nSearch results:")
            for index, result in enumerate(results, start=1):
                print(f"  {index}. {result_label(result)}")
            print("  0. Return to the network menu")
            choices = {"", "0", *(str(index) for index in range(1, len(results) + 1))}
            selection = read_choice(
                f"Select a result (1-{len(results)}), Enter to search again, or 0 to return: ",
                choices,
            )
            if selection == "":
                return True
            if selection == "0":
                return False
            selected_index = int(selection) - 1

            kind, record, detail = results[selected_index]
            if kind == "client":
                self.describe_client(record)
            elif kind == "device":
                print(
                    f"\n{record.get('name') or record.get('model') or 'Unnamed'} | "
                    f"IP: {record.get('lanIp') or 'N/A'} | "
                    f"MAC: {display_mac(record.get('mac'))} | "
                    f"Serial: {record.get('serial') or 'N/A'}"
                )
            elif kind == "mac_table" and detail is not None:
                self.open_live_mac_port(record, detail, direct=False)
            elif detail is not None:
                serial = str(record["serial"])
                port_id = str(detail.get("portId"))
                print(
                    f"\n{self.switch_name(serial)} | Port {port_id} | "
                    f"{detail.get('name') or 'Unnamed'} | "
                    f"VLAN {detail.get('vlan', 'N/A')}"
                )
                self.offer_port_actions(serial, port_id)

    def bulk_ip_lookup(self) -> None:
        print(
            "Enter IP addresses one per line. Enter a blank line to search, "
            "or 0 to cancel."
        )
        addresses: list[str] = []
        while True:
            address = prompt_input("IP (blank to finish, 0 to cancel): ").strip()
            if address == "0":
                return
            if not address:
                break
            addresses.append(address)
        if not addresses:
            print("[*] No IPs entered.")
            return

        for address in addresses:
            clients = self.find_clients("ip", address)
            if clients:
                for client in clients:
                    print(
                        f"{address}: {client.get('description') or client.get('dhcpHostname') or 'Unnamed'} | "
                        f"{display_mac(client.get('mac'))} | "
                        f"{client.get('os') or 'Unknown OS'} | "
                        f"{client.get('recentDeviceName') or 'Wireless/Unknown'} "
                        f"(Port {client.get('switchport') or 'N/A'})"
                    )
                continue
            devices = self.find_network_devices("ip", address)
            if devices:
                device = devices[0]
                print(
                    f"{address}: {device.get('name') or device.get('model') or 'Meraki device'} | "
                    f"{device.get('serial') or 'N/A'} | Cisco Systems"
                )
            else:
                print(f"{address}: Not found in this network")

    def list_vlans(self) -> None:
        try:
            vlans = self.get_vlans()
        except _meraki_sdk.APIError as error:
            print(f"[!] Could not retrieve VLANs from the Dashboard API: {error}")
            return
        vlan_filter = prompt_input(
            "Filter VLANs by ID, name, subnet, or gateway (blank for all): "
        ).strip().casefold()
        if vlan_filter:
            searchable_fields = (
                "id",
                "name",
                "subnet",
                "applianceIp",
                "interfaceIp",
                "gateway",
            )
            vlans = [
                vlan
                for vlan in vlans
                if any(
                    vlan_filter in str(vlan.get(field) or "").casefold()
                    for field in searchable_fields
                )
            ]
        self.print_vlans(vlans)


def run_network_menu(
    dashboard: _Dashboard, network: dict[str, Any], api_key: str
) -> bool:
    lookup = MerakiLookup(dashboard, network, api_key)
    while True:
        print(f"\nSelected network: {network.get('name', 'Unnamed')}")
        print("1. Look up a client or switch port")
        print("2. Bulk IP lookup")
        print("3. View/filter VLANs")
        print("4. Select another network")
        print("5. Locate a switch port by MAC address")
        print("0. Exit")
        choice = read_choice(
            "Select an action: ", {"0", "1", "2", "3", "4", "5"}
        )
        if choice == "0":
            return False
        if choice == "4":
            return True
        lookup.refresh_cached_data()
        if choice == "1":
            lookup.lookup()
        elif choice == "2":
            lookup.bulk_ip_lookup()
        elif choice == "3":
            lookup.list_vlans()
        elif choice == "5":
            lookup.locate_mac_port()


def choose_port_action(lookup: MerakiLookup, action: str) -> None:
    switches = lookup.get_switches()
    if not switches:
        print("[!] No switches were found in this network.")
        return
    print("\nSwitches:")
    for index, switch in enumerate(switches, start=1):
        print(f"  {index}. {switch.get('name') or switch.get('model')} ({switch['serial']})")
    selection = prompt_input("Select a switch (or blank to cancel): ").strip()
    if not selection:
        return
    if not selection.isdigit() or not 1 <= int(selection) <= len(switches):
        print("[!] Invalid switch selection.")
        return
    switch = switches[int(selection) - 1]
    ports = lookup.get_ports(switch["serial"])
    if not ports:
        print("[!] No ports were returned for this switch.")
        return
    for port in ports:
        sticky_mac_count: int | None = None
        sticky_macs = port.get("stickyMacAllowList")
        if (
            port.get("accessPolicyType") == "Sticky MAC allow list"
            and isinstance(sticky_macs, list)
        ):
            sticky_mac_count = len(cast(list[object], sticky_macs))
        sticky_mac_summary = (
            f", {sticky_mac_count} sticky MACs"
            if sticky_mac_count is not None
            else ""
        )
        print(
            f"  Port {port.get('portId')}: {port.get('name') or 'Unnamed'} "
            f"(VLAN {port.get('vlan', 'N/A')}, {port.get('type') or 'unknown'}"
            f"{sticky_mac_summary})"
        )
    port_id = prompt_input("Enter the port ID (or blank to cancel): ").strip()
    if not port_id:
        return
    port = next((item for item in ports if str(item.get("portId")) == port_id), None)
    if not port:
        print("[!] Port ID was not found on that switch.")
        return
    if action == "1":
        lookup.show_port_clients(switch["serial"], port_id)
    elif action == "2":
        lookup.change_port_vlan(switch["serial"], port_id, port)
    else:
        lookup.clear_sticky_mac_allow_list(switch["serial"], port_id, port)


def main() -> int:
    if sys.argv[1:] == ["--version"]:
        print(f"Meraki Lookup {__version__}")
        return 0

    if "--no-update-check" not in sys.argv[1:] and updater.check_for_update(__version__):
        return 0

    try:
        # Try to get organization name from config
        org_name = config.get_organization_name()
        
        # If not configured, run setup
        if not org_name:
            print("[*] No organization configured. Running setup...")
            if not config.setup_config():
                return 1
            org_name = config.get_organization_name()
            if not org_name:
                return 1
        
        # Get API key from saved credentials or prompt user
        api_key = credentials.get_or_prompt_api_key(allow_unsaved=True)
        if not api_key:
            print("[!] An API key is required to continue.")
            return 1

        print("[*] Connecting to Cisco Meraki Dashboard...")
        dashboard = _meraki_sdk.DashboardAPI(api_key, suppress_logging=True)
        organizations = _api_records(
            dashboard.organizations.getOrganizations(), "organizations"
        )

        organization = next(
            (item for item in organizations if item.get("name") == org_name), None
        )
        if organization is None:
            print(f"[!] Organization '{org_name}' was not found.")
            print(
                "Available organizations:",
                [item.get("name", "Unnamed") for item in organizations],
            )
            print("[*] Update your configuration to use a valid organization name.")
            return 1

        networks = _api_records(
            dashboard.organizations.getOrganizationNetworks(
                organization["id"], total_pages="all"
            ),
            "organization networks",
        )
        while True:
            network = choose_network(networks)
            if network is None:
                return 0
            if not run_network_menu(dashboard, network, api_key):
                return 0
    except _meraki_sdk.APIError as error:
        print(f"[!] Meraki API Error: {error}")
        return 1
    except (_QuitRequested, EOFError, KeyboardInterrupt):
        print("\n[*] Exiting.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
