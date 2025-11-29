#!/bin/bash
#
# SteamOS Update Control Script
# This script manages the blocking of Steam Client and SteamOS BIOS updates.
#
# Usage:
#   To ENABLE blocks (disable updates):
#     ./steamos-update-control.sh enable
#
#   To DISABLE blocks (re-enable updates):
#     ./steamos-update-control.sh disable
#
# IMPORTANT: This script must be run with 'sudo' for system-level changes.
# It is designed for use on the Steam Deck's Desktop Mode.

STEAM_CFG_PATH="/home/deck/.local/share/Steam/steam.cfg"
BIOS_UPDATE_SERVICE="jupiter-bios-update.service"

if [ "$EUID" -ne 0 ]; then
    echo "ERROR: Please run this script with sudo."
    echo "Example: sudo ./steamos-update-control.sh enable"
    exit 1
fi

if [ -z "$1" ]; then
    echo "Usage: ./steamos-update-control.sh [enable|disable]"
    exit 1
fi

ACTION=$1

# Ensure the Steam configuration directory exists
STEAM_DIR=$(dirname "$STEAM_CFG_PATH")
if [ ! -d "$STEAM_DIR" ]; then
    echo "Warning: Steam directory not found at $STEAM_DIR. Creating it."
    mkdir -p "$STEAM_DIR"
fi
# Fix ownership in case the script created the directory as root
chown -R deck:deck "$STEAM_DIR"

if [ "$ACTION" = "enable" ]; then
    echo "==============================================="
    echo "ENABLING UPDATE BLOCKS (Disabling Updates)"
    echo "==============================================="

    # 1. Block Steam Client Updates using steam.cfg
    echo "1. Creating/Overwriting $STEAM_CFG_PATH to inhibit client updates..."
    cat << EOF | tee "$STEAM_CFG_PATH" > /dev/null
BootStrapperInhibitAll=enable
BootStrapperForceSelfUpdate=disable
EOF
    # Set proper ownership for the 'deck' user
    chown deck:deck "$STEAM_CFG_PATH"
    echo "   -> Steam Client Update block file created successfully."


    # 2. Block BIOS Updates by masking the systemd service
    echo "2. Masking and stopping the BIOS update service ($BIOS_UPDATE_SERVICE)..."
    # Masking prevents the service from being started by other services or manually
    systemctl mask "$BIOS_UPDATE_SERVICE"
    # Stopping ensures it is not running right now
    systemctl stop "$BIOS_UPDATE_SERVICE"
    echo "   -> BIOS Update service masked and stopped."
    echo "   Note: For persistent system changes, SteamOS may require 'steamos-readonly disable' first."

    echo "==============================================="
    echo "UPDATE BLOCKS ARE NOW ENABLED."
    echo "Please RESTART THE STEAM CLIENT (or the device) for changes to take full effect."
    echo "==============================================="

elif [ "$ACTION" = "disable" ]; then
    echo "==============================================="
    echo "DISABLING UPDATE BLOCKS (Re-enabling Updates)"
    echo "==============================================="

    # 1. Re-enable Steam Client Updates by removing steam.cfg
    echo "1. Removing $STEAM_CFG_PATH to re-enable client updates..."
    if [ -f "$STEAM_CFG_PATH" ]; then
        rm -f "$STEAM_CFG_PATH"
        echo "   -> Steam Client Update block file removed successfully."
    else
        echo "   -> $STEAM_CFG_PATH not found. Skipping file removal."
    fi

    # 2. Re-enable BIOS Updates by unmasking the systemd service
    echo "2. Unmasking and restarting the BIOS update service ($BIOS_UPDATE_SERVICE)..."
    # Unmasking allows the service to be started again
    systemctl unmask "$BIOS_UPDATE_SERVICE"
    # Starting the service makes it ready to run if triggered
    systemctl start "$BIOS_UPDATE_SERVICE"
    echo "   -> BIOS Update service unmasked and started."

    echo "==============================================="
    echo "UPDATE BLOCKS ARE NOW DISABLED."
    echo "SteamOS and BIOS updates are now re-enabled."
    echo "==============================================="

else
    echo "Invalid argument. Use 'enable' or 'disable'."
    echo "Usage: ./steamos-update-control.sh [enable|disable]"
    exit 1
fi
