#!/bin/bash
# Example: Run scanner with inline commands

python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "YourPassword" \
  --command "logging 10.1.1.100" \
  --command "snmp-server community public" \
  --command "ntp server 192.168.1.50" \
  --output-dir results \
  --log-level INFO
