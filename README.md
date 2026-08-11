# Cisco IOS-XE Configuration Scanner

**Version:** 1.3  
**License:** MIT

Python utility for scanning and matching configuration patterns across Cisco IOS-XE Catalyst switches. Find specific configuration commands, verify compliance, or audit your network infrastructure.

**⚡ NEW:** Multi-threaded scanning with 10 concurrent connections for 10x faster performance on large deployments!

---

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Features](#features)
- [Installation](#installation)
- [Usage](#usage)
- [Input Files](#input-files)
- [Output Reports](#output-reports)
- [Configuration Matching](#configuration-matching)
- [Exit Codes](#exit-codes)
- [Error Handling](#error-handling)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Best Practices](#best-practices)
- [Version History](#version-history)
- [Support](#support)

---

## Overview

This tool scans running configurations on Cisco IOS-XE switches to find and report configuration patterns. Use it for compliance checking, security audits, configuration validation, or finding specific commands across your network infrastructure. It connects via SSH, retrieves configurations, parses them hierarchically, and generates detailed reports.

### Key Capabilities

✅ **Complete Coverage**
- Scans ALL configuration levels: global, interfaces, routing protocols, line configs
- Captures context (which interface/section contains matches)
- Handles hundreds of devices efficiently with multi-threading

✅ **High Performance**
- 10 concurrent SSH connections by default
- ~10x faster than sequential scanning
- Configurable worker threads (1-50)
- Thread-safe result aggregation

✅ **Flexible Matching**
- Finds match patterns anywhere in configuration lines (substring matching)
- Case-sensitive matching
- Configurable patterns in simple text file

✅ **Comprehensive Reporting**
- JSON (automation/API integration)
- CSV (Excel-friendly)
- Text summary (human-readable)
- Detailed logs with timestamps

✅ **Production-Ready**
- Never crashes - graceful error handling for all scenarios
- Validates all inputs (IP addresses, CSV format)
- Continues on failures - one bad device doesn't stop the scan
- Configurable timeouts and logging levels

---

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Prepare Input Files

**devices.csv** (your switches):
```csv
hostname,ip_address
switch-01,10.100.1.1
switch-02,10.100.1.2
switch-03,10.100.1.3
```

**match_patterns.txt** (commands to check):
```
# One command per line - lines starting with # are ignored
logging 10.1.1.100
snmp-server community public
ip domain-name old-domain.com
```

### 3. Run the Scanner

**Interactive mode** (easiest):
```bash
./run_interactive.sh
```

**Command line**:
```bash
python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "YourPassword" \
  --commands-file match_patterns.txt
```

### 4. Review Results

Results are saved to `results/` directory:
- `summary_*.txt` - Quick overview
- `matches_*.csv` - Detailed matches for Excel
- `scan_results_*.json` - Full structured data
- `scan_*.log` - Detailed operation log

---

## Features

### Input Validation
- CSV parsing with header validation
- IPv4/IPv6 address format validation
- Skips invalid entries with warnings
- Validates match patterns list

### Connection Handling
- Netmiko-based SSH connections to Cisco IOS devices
- Configurable timeouts (default: 30 seconds)
- Automatic enable mode escalation
- Graceful handling of:
  - Authentication failures
  - Connection timeouts
  - SSH exceptions
  - Network errors

### Configuration Parsing

The scanner understands three types of configuration commands:

#### 1. Global Commands
Root-level commands with no indentation:
```
hostname switch1
ip domain-name example.com
logging 10.1.1.100
snmp-server community public RO
ntp server 192.168.1.50
```
**Context in reports:** `global`

#### 2. Section Headers
Commands that start configuration blocks:
```
interface GigabitEthernet0/1
router ospf 1
line vty 0 4
```
**Context in reports:** The section name (e.g., `interface GigabitEthernet0/1`)

#### 3. Child Commands
Indented commands under sections:
```
interface GigabitEthernet0/1
 description Access Port        ← Child command
 switchport mode access         ← Child command
```
**Context in reports:** The parent section name

### Match Detection
- **Substring matching** - Finds match patterns anywhere in configuration lines
- **Context capture** - Records exactly where matches are found
- **Complete coverage** - Scans all three command types (global, sections, child commands)
- **Tracks all occurrences** - Reports every instance across all devices

### Reporting

Every scan generates:

1. **JSON Report** (`scan_results_YYYYMMDD_HHMMSS.json`)
   - Full structured data
   - All matches with context
   - Complete error list
   - Scan statistics

2. **CSV Report** (`matches_YYYYMMDD_HHMMSS.csv`)
   - Matches only
   - Excel-friendly format
   - Easy filtering/sorting

3. **Text Summary** (`summary_YYYYMMDD_HHMMSS.txt`)
   - Human-readable overview
   - Statistics at a glance
   - Detailed match list

4. **Log Files**
   - `scan_YYYYMMDD_HHMMSS.log` - Operation log
   - `{hostname}_session.log` - Per-device SSH transcript

### Logging
- Dual output: file and console
- Configurable levels: DEBUG, INFO, WARNING, ERROR
- Timestamped entries with device context
- Session logs per device for debugging

---

## Installation

### Prerequisites
- Python 3.7 or higher
- Network connectivity to target switches
- SSH credentials with enable access
- Netmiko library

### Install Dependencies

```bash
cd scripts/ios-xe-config-scanner
pip install -r requirements.txt
```

This installs:
- `netmiko` - SSH connection library for network devices

### Verify Installation

```bash
python3 -c "from netmiko import ConnectHandler; print('✓ Ready')"
```

---

## Usage

### Command-Line Options

```
Required Arguments:
  -i, --inventory PATH          CSV file with device inventory (hostname,ip_address)
  -u, --username USERNAME       SSH username for authentication
  -p, --password PASSWORD       SSH password for authentication

Match Patterns (at least one required):
  -c, --command CMD             Configuration pattern to check (can specify multiple times)
  --commands-file PATH          Text file with match patterns (one per line)

Optional Arguments:
  --enable-password PASSWORD    Enable password (defaults to SSH password)
  -o, --output-dir PATH         Directory to save results (default: results)
  --timeout SECONDS             SSH connection timeout (default: 30)
  --log-level LEVEL             Logging level: DEBUG, INFO, WARNING, ERROR (default: INFO)
  --max-workers N               Maximum concurrent connections (default: 10, range: 1-50)
```

### Performance Tuning

The `--max-workers` parameter controls concurrency:

| Workers | Use Case | Performance |
|---------|----------|-------------|
| 1 | Sequential (debugging) | ~5 seconds per device |
| 5 | Conservative (small network) | ~2x faster |
| 10 | **Default (recommended)** | ~10x faster |
| 20 | Aggressive (large network) | ~20x faster |
| 50 | Maximum | ~50x faster (may impact network) |

**Example:** Scan 100 devices
- Sequential (1 worker): ~500 seconds (8.3 minutes)
- Default (10 workers): ~50 seconds
- Aggressive (20 workers): ~25 seconds

**Recommendation:** Use default (10) for most scenarios. Increase for large deployments during maintenance windows.

### Usage Examples

#### Example 1: Interactive Mode (Recommended)
```bash
./run_interactive.sh
```
Prompts for all inputs, secure password entry.

#### Example 2: Commands from File
```bash
python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "MyPassword" \
  --enable-password "MyEnablePass" \
  --commands-file match_patterns.txt \
  --output-dir results \
  --log-level INFO
```

#### Example 3: Inline Commands
```bash
python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "MyPassword" \
  --command "logging 10.1.1.100" \
  --command "snmp-server community public" \
  --command "ip domain-name old-domain.com"
```

#### Example 4: Debug Mode
```bash
python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "MyPassword" \
  --commands-file match_patterns.txt \
  --log-level DEBUG
```

#### Example 5: Custom Output Location
```bash
python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "MyPassword" \
  --commands-file match_patterns.txt \
  --output-dir /var/reports/scan-2026-08-11 \
  --timeout 60
```

#### Example 6: Large Deployment (High Concurrency)
```bash
python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "MyPassword" \
  --commands-file match_patterns.txt \
  --max-workers 20 \
  --timeout 45
```
Scans with 20 concurrent connections for maximum speed on large networks.

#### Example 7: Conservative Mode (Low Concurrency)
```bash
python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "MyPassword" \
  --commands-file match_patterns.txt \
  --max-workers 5
```
Use lower concurrency for networks with limited bandwidth or management resources.

### Using Helper Scripts

Three helper scripts are provided:

1. **run_interactive.sh** - Prompts for all inputs
2. **run_scan.sh** - Batch mode with commands file
3. **run_scan_inline.sh** - Batch mode with inline commands

Edit the scripts to customize credentials and paths, then:
```bash
chmod +x run_*.sh
./run_interactive.sh
```

---

## Input Files

### Device Inventory CSV

**File:** `devices.csv`

**Format:**
```csv
hostname,ip_address
switch-01,10.100.1.1
switch-02,10.100.1.2
switch-03,10.100.1.3
```

**Requirements:**
- Headers must be exactly `hostname` and `ip_address`
- IP addresses validated (IPv4 or IPv6)
- Invalid entries skipped with warnings
- No empty rows

**Tips:**
- Use descriptive hostnames for easier report reading
- Verify IP addresses are correct before running
- Test with a small subset first (5-10 devices)

### Match Patterns File

**File:** `match_patterns.txt`

**Format:**
```
# Example: Specific logging server
logging 10.1.1.100

# Example: SNMP community strings
snmp-server community public
snmp-server community private

# Example: Domain name
ip domain-name old-domain.com

# Example: NTP server
ntp server 192.168.1.50
```

**Features:**
- One pattern per line
- Lines starting with `#` are comments (ignored)
- Leading/trailing whitespace automatically stripped
- Case-sensitive matching
- Duplicate patterns automatically removed

**Best Practices:**
- Be specific to avoid false positives
- Use complete commands, not just fragments
- Add comments to explain the purpose of each pattern
- Test patterns with a small device set first

---

## Output Reports

All output files are saved to the output directory (default: `results/`)

### 1. JSON Report
**File:** `scan_results_YYYYMMDD_HHMMSS.json`

**Contents:**
- Scan start/end timestamps
- Device statistics
- Complete match list with context
- All errors encountered

**Example:**
```json
{
  "scan_start": "2026-08-11T10:30:00",
  "scan_end": "2026-08-11T10:45:30",
  "devices_scanned": 50,
  "devices_clean": 47,
  "devices_with_matches": 3,
  "devices_failed": 0,
  "total_matches": 5,
  "matches": [
    {
      "hostname": "switch-03",
      "ip_address": "10.100.1.3",
      "context": "global",
      "matched_line": "logging 10.1.1.100",
      "matched_pattern": "logging 10.1.1.100"
    }
  ],
  "errors": []
}
```

**Use for:** Automation, API integration, programmatic analysis

### 2. CSV Matches Report
**File:** `matches_YYYYMMDD_HHMMSS.csv`

**Contents:**
```csv
hostname,ip_address,context,matched_line,matched_pattern
switch-03,10.100.1.3,global,logging 10.1.1.100,logging 10.1.1.100
switch-07,10.100.1.7,interface GigabitEthernet0/2,description test community public,community public
```

**Use for:** 
- Opening in Excel/Google Sheets
- Filtering by device, context, or pattern
- Sorting by any column
- Pivot tables and analysis

### 3. Text Summary
**File:** `summary_YYYYMMDD_HHMMSS.txt`

**Contents:**
```
================================================================================
Cisco IOS-XE Configuration Scanner - Summary Report
================================================================================

Scan Start: 2026-08-11T10:30:00
Scan End: 2026-08-11T10:45:30

Devices Scanned: 50
Devices Clean: 47
Devices with Matches: 3
Devices Failed: 0
Total Matches Found: 5

================================================================================
MATCHES FOUND
================================================================================

Device: switch-03 (10.100.1.3)
  Context: global
  Command: logging 10.1.1.100
  Pattern: logging 10.1.1.100
```

**Use for:** 
- Quick review
- Email reports
- Management summaries

### 4. Log Files
**File:** `scan_YYYYMMDD_HHMMSS.log`

**Contents:**
```
2026-08-11 10:30:00 - ConfigScanner - INFO - Logging initialized
2026-08-11 10:30:01 - ConfigScanner - INFO - Loading device inventory
2026-08-11 10:30:01 - ConfigScanner - INFO - Loaded 50 valid devices
2026-08-11 10:30:05 - ConfigScanner - INFO - Connecting to switch-01
2026-08-11 10:30:07 - ConfigScanner - INFO - Successfully connected
2026-08-11 10:30:10 - ConfigScanner - INFO - switch-01: Clean - no matches
```

**Use for:** 
- Troubleshooting
- Understanding scan progress
- Debugging connection issues

### 5. Session Logs
**File:** `{hostname}_session.log` (one per device)

**Contents:** Full SSH session transcript with all commands and responses

**Use for:** 
- Deep troubleshooting
- Verifying device responses
- Debugging unexpected behavior

**Security Note:** Contains full config output - review and delete after debugging

---

## Configuration Matching

### How Matching Works

The scanner uses **substring matching** - it finds match patterns anywhere in configuration lines.

### Example: Matching Behavior

**match_patterns.txt:**
```
community public
```

**Configuration lines:**

| Configuration Line | Match? | Reason |
|-------------------|--------|--------|
| `snmp-server community public RO` | ✅ Yes | Contains "community public" |
| `no snmp-server community public` | ✅ Yes | Contains "community public" |
| `snmp-server community public-backup RO` | ✅ Yes | Contains "community public" |
| `snmp-server community private RO` | ❌ No | Does not contain "community public" |

### Configuration Context

Matches are reported with context showing exactly where they're found:

#### Global Commands
```
Configuration:
  hostname old-switch
  ip domain-name old.com
  logging 10.1.1.100

Report:
  [global] hostname old-switch
  [global] ip domain-name old.com
  [global] logging 10.1.1.100
```

#### Interface Commands
```
Configuration:
  interface GigabitEthernet0/1
   description Access Port
   snmp trap link-status community public

Report:
  [interface GigabitEthernet0/1] snmp trap link-status community public
```

#### Router Commands
```
Configuration:
  router ospf 1
   network 10.1.1.0 0.0.0.255 area 0
   log-adjacency-changes

Report:
  [router ospf 1] network 10.1.1.0 0.0.0.255 area 0
```

### Section Keywords

The parser recognizes these as section headers:
- `interface` - Interface configurations
- `router` - Routing protocols
- `line` - Line configs (console, vty, aux)
- `class-map` - QoS class maps
- `policy-map` - QoS policy maps
- `vlan` - VLAN configurations
- `spanning-tree` - STP mode configs
- `ip dhcp` - DHCP pools
- `ipv6 dhcp` - DHCPv6 pools
- `controller` - Controller configs
- `voice` - Voice configs
- `dial-peer` - Voice dial peers
- `redundancy` - Redundancy configs
- `crypto` - Crypto configs
- `aaa` - AAA configs
- `banner` - Banner configs

Everything else at root level = **global** command

### Best Practices for Patterns

#### ✅ Good Patterns (Specific)
```
snmp-server community public
logging 10.1.1.100
ip domain-name old-domain.com
ntp server 192.168.1.50
```

#### ⚠️ Too Generic (May Cause False Positives)
```
public          # Matches "republic", "publication", etc.
10.1.1          # Matches "10.1.10.x", "10.1.123.x", etc.
ntp             # Matches "ntp server", "ntp authentication-key", etc.
```

#### 💡 Tips
- Use complete commands when possible
- Include enough context to be unique
- Test with DEBUG mode to see what matches
- Review the CSV report for unexpected matches

---

## Exit Codes

The scanner uses standard exit codes for automation:

| Code | Meaning | Description |
|------|---------|-------------|
| 0 | Success | All devices clean, no matches found |
| 1 | Matches or failures | Matches found OR some devices failed to connect |
| 2 | Critical error | Invalid inputs, file not found, configuration error |

### Using Exit Codes in Scripts

```bash
#!/bin/bash

python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "$PASSWORD" \
  --commands-file match_patterns.txt

EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "✓ All devices clean!"
    exit 0
elif [ $EXIT_CODE -eq 1 ]; then
    echo "⚠ Matches found or connection failures - check reports"
    mail -s "Config matches found" ops@example.com < results/summary_*.txt
    exit 1
else
    echo "✗ Critical error occurred"
    exit 2
fi
```

---

## Error Handling

The scanner handles all common errors gracefully and **never crashes**.

### Authentication Errors
**Behavior:**
- Logs authentication failure with device details
- Continues to next device
- Reports failure in summary

**Troubleshooting:**
- Verify credentials with manual SSH login
- Check enable password if specified
- Confirm user has privilege 15 access

### Connection Timeouts
**Behavior:**
- Logs timeout with device details
- Continues to next device
- Reports failure in summary

**Troubleshooting:**
- Verify network connectivity (`ping device`)
- Check firewall rules (SSH port 22)
- Increase timeout: `--timeout 60`
- Verify IP addresses are correct

### SSH Exceptions
**Behavior:**
- Catches all SSH errors
- Logs specific error message
- Continues to next device

**Troubleshooting:**
- Review session logs: `{hostname}_session.log`
- Check for SSH key issues
- Verify SSH is enabled on device

### Invalid Input
**Behavior:**
- Validates CSV format and headers
- Validates IP addresses
- Shows clear error message
- Exits cleanly (exit code 2)

**Troubleshooting:**
- Check CSV has `hostname` and `ip_address` columns
- Verify IP addresses are valid IPv4/IPv6
- Remove empty rows from CSV

### Configuration Retrieval Failures
**Behavior:**
- Logs retrieval failure
- Marks device as failed
- Continues scan

**Troubleshooting:**
- Verify user has full enable access
- Check device is responsive
- Review session logs

### Resource Cleanup
- SSH connections always disconnected (even on errors)
- File handles properly closed
- No resource leaks

---

## Security

### Credentials

#### ❌ DON'T: Hardcode passwords
```bash
# BAD - password in script
./scan.sh --password "MyPassword123"
```

#### ✅ DO: Use environment variables
```bash
# GOOD - password from environment
export SWITCH_USER="admin"
export SWITCH_PASS="$(security find-generic-password -a admin -s switches -w)"

python3 config_scanner.py \
  --inventory devices.csv \
  --username "$SWITCH_USER" \
  --password "$SWITCH_PASS" \
  --commands-file match_patterns.txt
```

#### ✅ DO: Use secure credential stores
- macOS Keychain
- Linux secret-tool
- Windows Credential Manager
- HashiCorp Vault
- CyberArk

### Network Access
- Run from management network or jump host
- Verify firewall rules allow SSH (port 22)
- Consider dedicated scanner account with read-only access
- Use enable password separate from login password

### Session Logs
- Contain full SSH transcripts and configuration output
- Review for sensitive data before sharing
- Delete after debugging: `rm results/*_session.log`
- Exclude from version control (`.gitignore`)

### Output Files
- Restrict permissions: `chmod 700 results/`
- Store in secure location
- Consider encrypting for long-term storage
- Clean up old reports regularly

---

## Troubleshooting

### "No valid devices found in inventory file"

**Cause:** CSV format issue or invalid IP addresses

**Solution:**
- Check CSV has `hostname,ip_address` header
- Verify IP addresses are valid
- Remove empty rows
- Check for extra columns

### "Authentication failed"

**Cause:** Invalid credentials

**Solution:**
- Verify username and password are correct
- Check enable password if specified
- Test manually: `ssh username@device-ip`
- Confirm credentials work with enable: `enable`

### "Connection timeout"

**Cause:** Network connectivity issue

**Solution:**
- Verify device is reachable: `ping device-ip`
- Check firewall rules allow SSH
- Increase timeout: `--timeout 60`
- Verify device IP addresses are correct
- Check for network ACLs blocking access

### "Failed to retrieve running config"

**Cause:** Insufficient privileges

**Solution:**
- Verify user has privilege 15 or enable access
- Test command manually: `show running-config`
- Check device is responsive
- Review session logs: `results/{hostname}_session.log`

### "Script runs but finds no matches"

**Possible causes:**
1. Patterns don't match configuration syntax
2. Configuration doesn't contain the patterns you're searching for
3. Pattern too specific or has typos

**Solution:**
- Use `--log-level DEBUG` to see detailed parsing
- Check pattern syntax matches config exactly
- Verify no extra spaces in patterns
- Test with a known matching pattern first
- Review CSV report for context

### "Too many false positives"

**Cause:** Patterns too generic

**Solution:**
- Make patterns more specific
- Use complete commands: `snmp-server community public` not `public`
- Use full IP addresses: `10.1.1.100` not `10.1.1`
- Test patterns with small device subset first

### "Script hangs or takes too long"

**Cause:** Device not responding or very slow

**Solution:**
- Check device is responsive
- Increase timeout: `--timeout 90`
- Review session logs to see where it's stuck
- May need to skip problematic devices

---

## Best Practices

### For Small Deployments (1-50 devices)

1. **Test with 1-2 devices first**
   ```bash
   head -3 devices.csv > test_devices.csv
   python3 config_scanner.py -i test_devices.csv ...
   ```

2. **Review test results carefully**
   - Check for false positives
   - Verify patterns are specific enough
   - Confirm context is captured correctly

3. **Run full scan**
   - Use standard timeout (30 seconds)
   - Save results with descriptive names

### For Large Deployments (100+ devices)

1. **Test with small subset (5-10 devices)**
   - Include variety of device models
   - Include known clean and known match devices
   - Verify accuracy before full scan

2. **Tune concurrency for your network**
   ```bash
   # Conservative (20 concurrent connections)
   --max-workers 20 --timeout 45
   
   # Aggressive (50 concurrent connections - maintenance window only)
   --max-workers 50 --timeout 60
   ```

3. **Run during maintenance window**
   - High concurrency can impact network/management plane
   - Avoid peak hours for aggressive settings
   - Default (10 workers) is safe for production

4. **Monitor progress**
   ```bash
   --log-level INFO
   ```
   Shows real-time progress: "Progress: 45/200 devices processed"

5. **Archive results**
   ```bash
   --output-dir results/scan-2026-08-11-pre-change
   --output-dir results/scan-2026-08-11-post-change
   ```

### Performance Expectations

**Timing estimates** (assumes ~5 seconds per device):

| Devices | Workers=1 | Workers=10 | Workers=20 | Workers=50 |
|---------|-----------|------------|------------|------------|
| 50      | 4.2 min   | 25 sec     | 13 sec     | 5 sec      |
| 100     | 8.3 min   | 50 sec     | 25 sec     | 10 sec     |
| 200     | 16.7 min  | 1.7 min    | 50 sec     | 20 sec     |
| 500     | 41.7 min  | 4.2 min    | 2.1 min    | 50 sec     |

**Note:** Actual times vary based on device response time and network latency.

### For Recurring Validation

Create a scheduled job (cron/Task Scheduler):

```bash
#!/bin/bash
# /usr/local/bin/config-scan.sh

DATE=$(date +%Y%m%d)
OUTPUT_DIR="/var/reports/scan-${DATE}"

python3 /path/to/config_scanner.py \
  --inventory /path/to/devices.csv \
  --username "$SWITCH_USER" \
  --password "$SWITCH_PASS" \
  --commands-file /path/to/match_patterns.txt \
  --output-dir "$OUTPUT_DIR" \
  --log-level INFO

# Email results if matches found
if [ $? -eq 1 ]; then
    mail -s "Config Scan: Matches Found" ops@example.com < "${OUTPUT_DIR}/summary_"*.txt
fi
```

Add to cron:
```
# Every Monday at 2 AM
0 2 * * 1 /usr/local/bin/config-scan.sh >> /var/log/config-scanner.log 2>&1
```

### Workflow Recommendations

#### Pre-Change Baseline
```bash
python3 config_scanner.py \
  -i devices.csv -u admin -p "$PASS" \
  --commands-file match_patterns.txt \
  -o results/pre-change-$(date +%Y%m%d)
```

Document matches found for comparison.

#### Post-Change Verification
```bash
python3 config_scanner.py \
  -i devices.csv -u admin -p "$PASS" \
  --commands-file match_patterns.txt \
  -o results/post-change-$(date +%Y%m%d)
```

Compare to baseline to verify changes.

#### Regular Compliance Checks
```bash
# Weekly scan
python3 config_scanner.py \
  -i devices.csv -u admin -p "$PASS" \
  --commands-file match_patterns.txt \
  -o results/compliance-$(date +%Y%m%d)
```

Monitor for configuration drift.

---

## Version History

### Version 1.3 - August 11, 2026

**Added:**
- Multi-threaded scanning with 10 concurrent connections by default
- Configurable concurrency via `--max-workers` parameter (1-50)
- Thread-safe result aggregation with locking
- ~10x performance improvement for large deployments
- Real-time progress tracking during concurrent scans

**Performance:**
- 100 devices: ~50 seconds (vs 8.3 minutes sequential)
- 500 devices: ~4.2 minutes (vs 41.7 minutes sequential)
- Tested and verified with 10, 20, and 50 concurrent workers

**Impact:**
- Dramatically faster scanning for large networks
- Same output format and behavior as v1.2
- Backward compatible - defaults to 10 workers
- Use `--max-workers 1` for sequential behavior if needed

### Version 1.2 - August 11, 2026

**Fixed:**
- Global configuration commands now properly scanned
- Previously, root-level commands like `hostname`, `ip domain-name`, `logging` were skipped
- Enhanced parser to distinguish section headers from global commands
- Global commands now grouped under "global" context in reports

**Impact:**
- More complete configuration coverage
- May find new matches that were previously missed (expected)
- No changes to user interface or file formats

### Version 1.1 - August 10, 2026

**Changed:**
- Modified matching from prefix-only to substring matching
- Now finds match patterns anywhere in configuration lines
- Example: "community public" now matches "no snmp-server community public"

**Impact:**
- More flexible matching
- Catches more variations
- May need more specific patterns to avoid false positives

### Version 1.0 - August 10, 2026

**Initial Release:**
- SSH connectivity to Cisco IOS-XE switches
- Configuration retrieval and parsing
- Hierarchical context capture
- Match detection
- Multiple report formats
- Comprehensive error handling
- Full documentation

---

## Support

### Documentation
- **This README** - Complete usage guide
- **test_global_config.py** - Test script for validation

### Support

For questions, issues, or feature requests:
- Open an issue on GitHub
- Check the [Common Support Requests](#common-support-requests) section below
- Review the [Troubleshooting](#troubleshooting) section

### Common Support Requests

**Q: Can the scanner make configuration changes?**  
A: No - it's read-only. It only reports matches.

**Q: What if I need to scan non-IOS-XE devices?**  
A: The device type is configurable in the code. Modify the `device_type` parameter in the connection handler.

**Q: Can I export to other formats?**  
A: JSON, CSV, and text are provided. Contact support for additional formats.

**Q: How do I add more section keywords?**  
A: Edit line 304 in `config_scanner.py` or contact support.

**Q: Can it scan configuration files instead of live devices?**  
A: Not currently. The tool is designed for live device scanning via SSH.

---

## License

MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## Quick Reference Card

### Most Common Commands

```bash
# Interactive mode (easiest)
./run_interactive.sh

# Standard scan (default 10 workers)
python3 config_scanner.py \
  -i devices.csv \
  -u admin \
  -p password \
  --commands-file match_patterns.txt

# Large deployment (high concurrency)
python3 config_scanner.py \
  -i devices.csv \
  -u admin \
  -p password \
  --commands-file match_patterns.txt \
  --max-workers 20

# Debug mode
python3 config_scanner.py \
  -i devices.csv \
  -u admin \
  -p password \
  --commands-file match_patterns.txt \
  --log-level DEBUG

# Test with subset
head -6 devices.csv > test.csv
python3 config_scanner.py -i test.csv ...
```

### Performance Options

| Option | Effect |
|--------|--------|
| `--max-workers 10` | Default - balanced performance |
| `--max-workers 20` | 2x faster - use during maintenance |
| `--max-workers 50` | Maximum speed - aggressive |
| `--max-workers 1` | Sequential - debugging only |

### File Locations

| File | Purpose |
|------|---------|
| `devices.csv` | Device inventory (edit this) |
| `match_patterns.txt` | Commands to check (edit this) |
| `results/summary_*.txt` | Quick overview (read this first) |
| `results/matches_*.csv` | Detailed matches (open in Excel) |
| `results/scan_*.log` | Troubleshooting log |

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | All clean ✅ |
| 1 | Matches found ⚠️ |
| 2 | Critical error ❌ |

---

**Version 1.3** • August 11, 2026 • Production Ready ✅ • ⚡ Multi-threaded Performance
