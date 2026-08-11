#!/bin/bash
# Example: Run scanner with commands from file

python3 config_scanner.py \
  --inventory devices.csv \
  --username admin \
  --password "YourPassword" \
  --enable-password "YourEnablePassword" \
  --commands-file match_patterns.txt \
  --output-dir results \
  --log-level INFO
