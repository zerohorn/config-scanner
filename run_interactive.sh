#!/bin/bash
# Interactive wrapper script for Cisco IOS-XE Configuration Scanner
# Prompts for credentials securely

set -e

echo "========================================"
echo "Cisco IOS-XE Configuration Scanner"
echo "========================================"
echo ""

# Check if config_scanner.py exists
if [ ! -f "config_scanner.py" ]; then
    echo "ERROR: config_scanner.py not found in current directory"
    exit 1
fi

# Prompt for inventory file
read -p "Device inventory CSV file [devices.csv]: " INVENTORY
INVENTORY=${INVENTORY:-devices.csv}

if [ ! -f "$INVENTORY" ]; then
    echo "ERROR: Inventory file not found: $INVENTORY"
    exit 1
fi

# Prompt for commands file
read -p "Configuration patterns file [match_patterns.txt]: " COMMANDS_FILE
COMMANDS_FILE=${COMMANDS_FILE:-match_patterns.txt}

if [ ! -f "$COMMANDS_FILE" ]; then
    echo "ERROR: Commands file not found: $COMMANDS_FILE"
    exit 1
fi

# Prompt for credentials
read -p "SSH Username: " USERNAME
read -s -p "SSH Password: " PASSWORD
echo ""
read -s -p "Enable Password (press Enter if same as SSH password): " ENABLE_PASSWORD
echo ""

if [ -z "$ENABLE_PASSWORD" ]; then
    ENABLE_PASSWORD=$PASSWORD
fi

# Prompt for output directory
read -p "Output directory [results]: " OUTPUT_DIR
OUTPUT_DIR=${OUTPUT_DIR:-results}

# Prompt for log level
echo ""
echo "Log Level:"
echo "  1) DEBUG   (most verbose)"
echo "  2) INFO    (recommended)"
echo "  3) WARNING (minimal output)"
echo "  4) ERROR   (errors only)"
read -p "Select log level [2]: " LOG_LEVEL_CHOICE
LOG_LEVEL_CHOICE=${LOG_LEVEL_CHOICE:-2}

case $LOG_LEVEL_CHOICE in
    1) LOG_LEVEL="DEBUG" ;;
    2) LOG_LEVEL="INFO" ;;
    3) LOG_LEVEL="WARNING" ;;
    4) LOG_LEVEL="ERROR" ;;
    *) LOG_LEVEL="INFO" ;;
esac

echo ""
echo "========================================"
echo "Starting scan with:"
echo "  Inventory: $INVENTORY"
echo "  Commands: $COMMANDS_FILE"
echo "  Username: $USERNAME"
echo "  Output: $OUTPUT_DIR"
echo "  Log Level: $LOG_LEVEL"
echo "========================================"
echo ""

# Run the scanner
python3 config_scanner.py \
    --inventory "$INVENTORY" \
    --username "$USERNAME" \
    --password "$PASSWORD" \
    --enable-password "$ENABLE_PASSWORD" \
    --commands-file "$COMMANDS_FILE" \
    --output-dir "$OUTPUT_DIR" \
    --log-level "$LOG_LEVEL"

EXIT_CODE=$?

echo ""
echo "========================================"
if [ $EXIT_CODE -eq 0 ]; then
    echo "✓ Scan completed successfully - no matches found"
    echo "  Results saved to: $OUTPUT_DIR"
elif [ $EXIT_CODE -eq 1 ]; then
    echo "⚠ Scan completed - matches found or some devices failed"
    echo "  Check reports in: $OUTPUT_DIR"
else
    echo "✗ Scan failed with critical error"
    echo "  Check logs in: $OUTPUT_DIR"
fi
echo "========================================"

exit $EXIT_CODE
