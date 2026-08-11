#!/usr/bin/env python3
"""
Cisco IOS-XE Configuration Scanner
Scans and matches configuration patterns across Cisco IOS-XE switches.

Version: 1.3
License: MIT
"""

import argparse
import csv
import ipaddress
import json
import logging
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
    SSHException,
)


class ConfigScanner:
    """Main scanner class for verifying configuration line removal."""

    def __init__(
        self,
        inventory_file: str,
        match_patterns: List[str],
        username: str,
        password: str,
        enable_password: Optional[str] = None,
        output_dir: str = "results",
        timeout: int = 30,
        log_level: str = "INFO",
        max_workers: int = 10,
    ):
        """
        Initialize the configuration scanner.

        Args:
            inventory_file: Path to CSV file containing device inventory
            match_patterns: List of configuration commands that should not be present
            username: SSH username for device authentication
            password: SSH password for device authentication
            enable_password: Enable password (if different from login password)
            output_dir: Directory to store results and logs
            timeout: SSH connection timeout in seconds
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
            max_workers: Maximum number of concurrent device connections (default: 10)
        """
        self.inventory_file = inventory_file
        self.match_patterns = match_patterns
        self.username = username
        self.password = password
        self.enable_password = enable_password or password
        self.output_dir = Path(output_dir)
        self.timeout = timeout
        self.log_level = log_level
        self.max_workers = max_workers

        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Setup logging
        self._setup_logging()

        # Results tracking (thread-safe)
        self.results = {
            "scan_start": datetime.now().isoformat(),
            "devices_scanned": 0,
            "devices_with_matches": 0,
            "devices_clean": 0,
            "devices_failed": 0,
            "total_matches": 0,
            "matches": [],
            "errors": [],
        }
        self.results_lock = threading.Lock()

    def _setup_logging(self) -> None:
        """Configure logging to both file and console."""
        log_file = self.output_dir / f"scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

        # Create formatter
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # File handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging.DEBUG)

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        console_handler.setLevel(getattr(logging, self.log_level))

        # Configure root logger
        self.logger = logging.getLogger("ConfigScanner")
        self.logger.setLevel(logging.DEBUG)
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

        self.logger.info(f"Logging initialized. Log file: {log_file}")

    def _validate_ip_address(self, ip: str) -> bool:
        """
        Validate IP address format.

        Args:
            ip: IP address string to validate

        Returns:
            True if valid IPv4 or IPv6 address, False otherwise
        """
        try:
            ipaddress.ip_address(ip)
            return True
        except ValueError:
            return False

    def _load_inventory(self) -> List[Dict[str, str]]:
        """
        Load and validate device inventory from CSV file.

        Expected CSV format:
        hostname,ip_address
        switch1,192.168.1.1
        switch2,192.168.1.2

        Returns:
            List of device dictionaries with 'hostname' and 'ip_address' keys

        Raises:
            FileNotFoundError: If inventory file doesn't exist
            ValueError: If CSV format is invalid
        """
        self.logger.info(f"Loading device inventory from {self.inventory_file}")

        if not os.path.exists(self.inventory_file):
            raise FileNotFoundError(f"Inventory file not found: {self.inventory_file}")

        devices = []
        invalid_count = 0

        try:
            with open(self.inventory_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)

                # Validate headers
                if not reader.fieldnames or "hostname" not in reader.fieldnames or "ip_address" not in reader.fieldnames:
                    raise ValueError(
                        "CSV must contain 'hostname' and 'ip_address' columns. "
                        f"Found columns: {reader.fieldnames}"
                    )

                for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is row 1)
                    hostname = row.get("hostname", "").strip()
                    ip_address = row.get("ip_address", "").strip()

                    # Validate row data
                    if not hostname:
                        self.logger.warning(f"Row {row_num}: Missing hostname, skipping")
                        invalid_count += 1
                        continue

                    if not ip_address:
                        self.logger.warning(f"Row {row_num}: Missing IP address for {hostname}, skipping")
                        invalid_count += 1
                        continue

                    if not self._validate_ip_address(ip_address):
                        self.logger.warning(
                            f"Row {row_num}: Invalid IP address '{ip_address}' for {hostname}, skipping"
                        )
                        invalid_count += 1
                        continue

                    devices.append({"hostname": hostname, "ip_address": ip_address})

        except csv.Error as e:
            raise ValueError(f"CSV parsing error: {e}")

        if not devices:
            raise ValueError("No valid devices found in inventory file")

        self.logger.info(
            f"Loaded {len(devices)} valid devices from inventory "
            f"({invalid_count} invalid entries skipped)"
        )

        return devices

    def _connect_to_device(self, device: Dict[str, str]) -> Optional[ConnectHandler]:
        """
        Establish SSH connection to a network device.

        Args:
            device: Device dictionary with 'hostname' and 'ip_address'

        Returns:
            ConnectHandler object if successful, None if connection fails
        """
        hostname = device["hostname"]
        ip_address = device["ip_address"]

        self.logger.info(f"Connecting to {hostname} ({ip_address})")

        device_params = {
            "device_type": "cisco_ios",
            "host": ip_address,
            "username": self.username,
            "password": self.password,
            "secret": self.enable_password,
            "timeout": self.timeout,
            "session_log": str(self.output_dir / f"{hostname}_session.log"),
        }

        try:
            connection = ConnectHandler(**device_params)
            connection.enable()
            self.logger.info(f"Successfully connected to {hostname}")
            return connection

        except NetmikoAuthenticationException:
            error_msg = f"Authentication failed for {hostname} ({ip_address})"
            self.logger.error(error_msg)
            self.results["errors"].append({"hostname": hostname, "ip": ip_address, "error": "Authentication failed"})
            return None

        except NetmikoTimeoutException:
            error_msg = f"Connection timeout for {hostname} ({ip_address})"
            self.logger.error(error_msg)
            self.results["errors"].append({"hostname": hostname, "ip": ip_address, "error": "Connection timeout"})
            return None

        except SSHException as e:
            error_msg = f"SSH error connecting to {hostname} ({ip_address}): {str(e)}"
            self.logger.error(error_msg)
            self.results["errors"].append({"hostname": hostname, "ip": ip_address, "error": f"SSH error: {str(e)}"})
            return None

        except Exception as e:
            error_msg = f"Unexpected error connecting to {hostname} ({ip_address}): {str(e)}"
            self.logger.error(error_msg)
            self.results["errors"].append(
                {"hostname": hostname, "ip": ip_address, "error": f"Unexpected error: {str(e)}"}
            )
            return None

    def _get_running_config(self, connection: ConnectHandler, hostname: str) -> Optional[str]:
        """
        Retrieve running configuration from device.

        Args:
            connection: Active Netmiko connection object
            hostname: Device hostname (for logging)

        Returns:
            Running configuration as string, or None if retrieval fails
        """
        try:
            self.logger.debug(f"Retrieving running configuration from {hostname}")
            config = connection.send_command("show running-config", read_timeout=60)
            self.logger.debug(f"Retrieved {len(config)} characters of configuration from {hostname}")
            return config

        except Exception as e:
            error_msg = f"Failed to retrieve running config from {hostname}: {str(e)}"
            self.logger.error(error_msg)
            self.results["errors"].append({"hostname": hostname, "error": f"Config retrieval failed: {str(e)}"})
            return None

    def _parse_config_sections(self, config: str) -> List[Tuple[str, List[str]]]:
        """
        Parse configuration into sections with context.

        Identifies configuration sections (interfaces, routing protocols, etc.)
        and associates child commands with their parent context.
        Global commands (no indentation, not section headers) are grouped under "global".

        Args:
            config: Full running configuration as string

        Returns:
            List of tuples: (context, [config_lines])
            Example: ("interface GigabitEthernet0/1", ["description Access Port", "switchport mode access"])
            Example: ("global", ["ip domain-name example.com", "hostname switch1"])
        """
        sections = []
        current_context = "global"
        current_lines = []
        global_commands = []

        # Known section headers that start configuration blocks
        section_keywords = [
            'interface', 'router', 'line', 'class-map', 'policy-map',
            'vlan', 'spanning-tree', 'ip dhcp', 'ipv6 dhcp', 'controller',
            'voice', 'dial-peer', 'redundancy', 'crypto', 'aaa', 'banner'
        ]

        lines = config.split("\n")

        for line in lines:
            # Skip empty lines and comments
            if not line.strip() or line.strip().startswith("!"):
                continue

            # Line with no leading whitespace
            if line and not line[0].isspace():
                line_stripped = line.strip()
                
                # Check if this is a section header
                is_section_header = any(line_stripped.startswith(keyword) for keyword in section_keywords)
                
                if is_section_header:
                    # Save previous section if it had content
                    if current_lines:
                        sections.append((current_context, current_lines))
                    
                    # Start new section
                    current_context = line_stripped
                    current_lines = []
                else:
                    # This is a global configuration command
                    global_commands.append(line_stripped)

            # Child command (has leading whitespace)
            elif line[0].isspace():
                current_lines.append(line.strip())

        # Save final section if it had content
        if current_lines:
            sections.append((current_context, current_lines))
        
        # Add global commands as a section at the beginning
        if global_commands:
            sections.insert(0, ("global", global_commands))

        return sections

    def _scan_for_matches(
        self, config: str, hostname: str, ip_address: str
    ) -> List[Dict[str, str]]:
        """
        Scan configuration for match patterns.

        Args:
            config: Running configuration to scan
            hostname: Device hostname
            ip_address: Device IP address

        Returns:
            List of match dictionaries with details
        """
        matches = []
        sections = self._parse_config_sections(config)

        self.logger.debug(f"Scanning {hostname} for {len(self.match_patterns)} match patterns")

        for context, lines in sections:
            for line in lines:
                line_stripped = line.strip()

                # Check each match pattern
                for match_pattern in self.match_patterns:
                    match_pattern_stripped = match_pattern.strip()

                    # Match if match pattern appears anywhere in the line
                    if match_pattern_stripped in line_stripped:
                        match = {
                            "hostname": hostname,
                            "ip_address": ip_address,
                            "context": context,
                            "matched_line": line_stripped,
                            "matched_pattern": match_pattern_stripped,
                        }
                        matches.append(match)
                        self.logger.warning(
                            f"MATCH on {hostname}: Found '{line_stripped}' in context '{context}'"
                        )

        return matches

    def _scan_device(self, device: Dict[str, str]) -> None:
        """
        Scan a single device for configuration matches.

        Args:
            device: Device dictionary with 'hostname' and 'ip_address'
        """
        hostname = device["hostname"]
        ip_address = device["ip_address"]

        self.logger.info(f"Starting scan of {hostname} ({ip_address})")

        connection = self._connect_to_device(device)
        if not connection:
            with self.results_lock:
                self.results["devices_failed"] += 1
            return

        try:
            config = self._get_running_config(connection, hostname)
            if not config:
                with self.results_lock:
                    self.results["devices_failed"] += 1
                return

            matches = self._scan_for_matches(config, hostname, ip_address)

            with self.results_lock:
                self.results["devices_scanned"] += 1

                if matches:
                    self.results["devices_with_matches"] += 1
                    self.results["total_matches"] += len(matches)
                    self.results["matches"].extend(matches)
                    self.logger.warning(f"{hostname}: Found {len(matches)} matches")
                else:
                    self.results["devices_clean"] += 1
                    self.logger.info(f"{hostname}: Clean - no matches found")

        finally:
            try:
                connection.disconnect()
                self.logger.debug(f"Disconnected from {hostname}")
            except Exception as e:
                self.logger.warning(f"Error disconnecting from {hostname}: {str(e)}")

    def _generate_reports(self) -> None:
        """Generate output reports in multiple formats."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # JSON report (full details)
        json_file = self.output_dir / f"scan_results_{timestamp}.json"
        self.results["scan_end"] = datetime.now().isoformat()

        try:
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(self.results, f, indent=2)
            self.logger.info(f"JSON report saved: {json_file}")
        except Exception as e:
            self.logger.error(f"Failed to write JSON report: {str(e)}")

        # CSV report (matches only)
        if self.results["matches"]:
            csv_file = self.output_dir / f"matches_{timestamp}.csv"
            try:
                with open(csv_file, "w", newline="", encoding="utf-8") as f:
                    fieldnames = ["hostname", "ip_address", "context", "matched_line", "matched_pattern"]
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(self.results["matches"])
                self.logger.info(f"CSV matches report saved: {csv_file}")
            except Exception as e:
                self.logger.error(f"Failed to write CSV report: {str(e)}")

        # Text summary report
        summary_file = self.output_dir / f"summary_{timestamp}.txt"
        try:
            with open(summary_file, "w", encoding="utf-8") as f:
                f.write("=" * 80 + "\n")
                f.write("Cisco IOS-XE Configuration Scanner - Summary Report\n")
                f.write("=" * 80 + "\n\n")
                f.write(f"Scan Start: {self.results['scan_start']}\n")
                f.write(f"Scan End: {self.results['scan_end']}\n\n")
                f.write(f"Devices Scanned: {self.results['devices_scanned']}\n")
                f.write(f"Devices Clean: {self.results['devices_clean']}\n")
                f.write(f"Devices with Matches: {self.results['devices_with_matches']}\n")
                f.write(f"Devices Failed: {self.results['devices_failed']}\n")
                f.write(f"Total Matches Found: {self.results['total_matches']}\n\n")

                if self.results["matches"]:
                    f.write("=" * 80 + "\n")
                    f.write("MATCHES FOUND\n")
                    f.write("=" * 80 + "\n\n")
                    for v in self.results["matches"]:
                        f.write(f"Device: {v['hostname']} ({v['ip_address']})\n")
                        f.write(f"  Context: {v['context']}\n")
                        f.write(f"  Command: {v['matched_line']}\n")
                        f.write(f"  Pattern: {v['matched_pattern']}\n\n")

                if self.results["errors"]:
                    f.write("=" * 80 + "\n")
                    f.write("ERRORS ENCOUNTERED\n")
                    f.write("=" * 80 + "\n\n")
                    for e in self.results["errors"]:
                        f.write(f"Device: {e['hostname']}\n")
                        if "ip" in e:
                            f.write(f"  IP: {e['ip']}\n")
                        f.write(f"  Error: {e['error']}\n\n")

            self.logger.info(f"Summary report saved: {summary_file}")
        except Exception as e:
            self.logger.error(f"Failed to write summary report: {str(e)}")

    def run(self) -> int:
        """
        Execute the configuration scan with concurrent device connections.

        Returns:
            Exit code: 0 if all devices clean, 1 if matches found, 2 if critical error
        """
        try:
            self.logger.info("=" * 80)
            self.logger.info("Starting Cisco IOS-XE Configuration Scanner")
            self.logger.info("=" * 80)
            self.logger.info(f"Match patterns to check: {self.match_patterns}")
            self.logger.info(f"Max concurrent connections: {self.max_workers}")

            devices = self._load_inventory()
            total_devices = len(devices)

            self.logger.info(f"Scanning {total_devices} devices with {self.max_workers} concurrent connections...")

            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = {executor.submit(self._scan_device, device): device for device in devices}
                
                completed = 0
                for future in as_completed(futures):
                    completed += 1
                    device = futures[future]
                    try:
                        future.result()
                        self.logger.info(f"Progress: {completed}/{total_devices} devices processed")
                    except Exception as e:
                        self.logger.error(f"Unexpected error processing {device['hostname']}: {str(e)}", exc_info=True)
                        with self.results_lock:
                            self.results["devices_failed"] += 1
                            self.results["errors"].append({
                                "hostname": device["hostname"],
                                "ip_address": device["ip_address"],
                                "error": f"Processing error: {str(e)}"
                            })

            self._generate_reports()

            self.logger.info("=" * 80)
            self.logger.info("SCAN COMPLETE")
            self.logger.info("=" * 80)
            self.logger.info(f"Devices Scanned: {self.results['devices_scanned']}")
            self.logger.info(f"Devices Clean: {self.results['devices_clean']}")
            self.logger.info(f"Devices with Matches: {self.results['devices_with_matches']}")
            self.logger.info(f"Devices Failed: {self.results['devices_failed']}")
            self.logger.info(f"Total Matches: {self.results['total_matches']}")
            self.logger.info(f"Results saved to: {self.output_dir}")

            if self.results["devices_with_matches"] > 0:
                return 1
            elif self.results["devices_failed"] > 0:
                return 1
            else:
                return 0

        except Exception as e:
            self.logger.critical(f"Critical error during scan: {str(e)}", exc_info=True)
            return 2


def main():
    """Main entry point for CLI execution."""
    parser = argparse.ArgumentParser(
        description="Scan Cisco IOS-XE switches for configuration patterns. Find specific commands, verify compliance, or audit network configurations.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scan with inline command list
  %(prog)s -i devices.csv -u admin -p password \\
    -c "logging 10.1.1.1" -c "snmp-server community public"

  # Scan with commands from file
  %(prog)s -i devices.csv -u admin -p password \\
    --commands-file match_patterns.txt

  # Specify output directory and enable password
  %(prog)s -i devices.csv -u admin -p password \\
    --enable-password enable_pass -o /path/to/results \\
    -c "logging 10.1.1.1"
        """,
    )

    parser.add_argument(
        "-i",
        "--inventory",
        required=True,
        help="Path to CSV file with device inventory (columns: hostname,ip_address)",
    )

    parser.add_argument(
        "-u",
        "--username",
        required=True,
        help="SSH username for device authentication",
    )

    parser.add_argument(
        "-p",
        "--password",
        required=True,
        help="SSH password for device authentication",
    )

    parser.add_argument(
        "--enable-password",
        help="Enable password (defaults to SSH password if not specified)",
    )

    parser.add_argument(
        "-c",
        "--command",
        action="append",
        dest="commands",
        help="Configuration pattern to check for (can be specified multiple times)",
    )

    parser.add_argument(
        "--commands-file",
        help="Path to text file containing match patterns (one per line)",
    )

    parser.add_argument(
        "-o",
        "--output-dir",
        default="results",
        help="Directory to save results (default: results)",
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="SSH connection timeout in seconds (default: 30)",
    )

    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)",
    )

    parser.add_argument(
        "--max-workers",
        type=int,
        default=10,
        help="Maximum number of concurrent device connections (default: 10)",
    )

    args = parser.parse_args()

    # Validate match patterns input
    match_patterns = []

    if args.commands:
        match_patterns.extend(args.commands)

    if args.commands_file:
        try:
            with open(args.commands_file, "r", encoding="utf-8") as f:
                file_commands = [line.strip() for line in f if line.strip() and not line.startswith("#")]
                match_patterns.extend(file_commands)
        except FileNotFoundError:
            print(f"ERROR: Commands file not found: {args.commands_file}", file=sys.stderr)
            return 2
        except Exception as e:
            print(f"ERROR: Failed to read commands file: {str(e)}", file=sys.stderr)
            return 2

    if not match_patterns:
        print("ERROR: No match patterns specified. Use -c or --commands-file.", file=sys.stderr)
        return 2

    # Remove duplicates while preserving order
    match_patterns = list(dict.fromkeys(match_patterns))

    # Create and run scanner
    try:
        scanner = ConfigScanner(
            inventory_file=args.inventory,
            match_patterns=match_patterns,
            username=args.username,
            password=args.password,
            enable_password=args.enable_password,
            output_dir=args.output_dir,
            timeout=args.timeout,
            log_level=args.log_level,
            max_workers=args.max_workers,
        )

        return scanner.run()

    except Exception as e:
        print(f"FATAL ERROR: {str(e)}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
