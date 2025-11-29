#!/bin/bash

STEAM_CFG_PATH="/home/deck/.local/share/Steam/steam.cfg"
BIOS_UPDATE_SERVICE="jupiter-bios-update.service"

# --- Helper Functions ---

check_status() {
    local status_msg=""
    local steam_blocked=false
    local bios_blocked=false

    # Check Steam Client Block
    if [ -f "$STEAM_CFG_PATH" ]; then
        if grep -q "BootStrapperInhibitAll=enable" "$STEAM_CFG_PATH"; then
            steam_blocked=true
            status_msg+="[BLOCKED] Steam Client Updates\n"
        else
            status_msg+="[ENABLED] Steam Client Updates (File exists but content differs)\n"
        fi
    else
        status_msg+="[ENABLED] Steam Client Updates\n"
    fi

    # Check BIOS Update Service Block
    if systemctl is-enabled "$BIOS_UPDATE_SERVICE" &>/dev/null; then
         # It's enabled, so not masked/blocked
         status_msg+="[ENABLED] BIOS Updates\n"
    else
        # It might be masked or disabled
        if systemctl status "$BIOS_UPDATE_SERVICE" 2>/dev/null | grep -q "masked"; then
            bios_blocked=true
            status_msg+="[BLOCKED] BIOS Updates (Masked)\n"
        else
             status_msg+="[ENABLED] BIOS Updates (Not masked)\n"
        fi
    fi
    
    echo "$status_msg"
    if $steam_blocked && $bios_blocked; then
        return 0 # Fully Blocked
    elif ! $steam_blocked && ! $bios_blocked; then
        return 1 # Fully Enabled
    else
        return 2 # Partial
    fi
}

# --- Root Execution Branches ---

if [ "$1" == "--enable" ]; then
    mkdir -p "$(dirname "$STEAM_CFG_PATH")"
    chown deck:deck "$(dirname "$STEAM_CFG_PATH")"
    
    cat << EOF > "$STEAM_CFG_PATH"
BootStrapperInhibitAll=enable
BootStrapperForceSelfUpdate=disable
EOF
    chown deck:deck "$STEAM_CFG_PATH"
    
    systemctl mask "$BIOS_UPDATE_SERVICE" 2>/dev/null
    systemctl stop "$BIOS_UPDATE_SERVICE" 2>/dev/null
    exit 0
fi

if [ "$1" == "--disable" ]; then
    rm -f "$STEAM_CFG_PATH"
    systemctl unmask "$BIOS_UPDATE_SERVICE" 2>/dev/null
    systemctl start "$BIOS_UPDATE_SERVICE" 2>/dev/null
    exit 0
fi

# --- GUI (User Space) ---

if ! command -v zenity &> /dev/null; then
    echo "Error: zenity is required but not installed."
    exit 1
fi

SCRIPT_PATH=$(readlink -f "$0")

while true; do
    ACTION=$(zenity --list --title="SteamOS Update Control" \
        --text="Select an action to perform:" \
        --radiolist \
        --column="Select" --column="Action" \
        FALSE "Check Update Block Status" \
        TRUE "Block Updates" \
        FALSE "Unblock Updates" \
        FALSE "Info" \
        --height=320 --width=450 --hide-header=FALSE)

    if [ -z "$ACTION" ]; then
        exit 0
    fi

    if [ "$ACTION" == "Check Update Block Status" ]; then
        STATUS_TEXT=$(check_status)
        zenity --info --title="Current Status" --text="$STATUS_TEXT" --width=400
        
    elif [ "$ACTION" == "Info" ]; then
        INFO_TEXT="SteamOS Update Control

WHAT IT DOES:
This tool blocks/unblocks three update types:
- Steam Client updates
- BIOS/firmware updates
- SteamOS system updates

BLOCK UPDATES:
Prevents all automatic updates by:
- Creating steam.cfg with update inhibit flags
- Masking jupiter-bios-update.service

UNBLOCK UPDATES:
Re-enables all updates by:
- Removing steam.cfg configuration
- Unmasking BIOS update service

CHECK STATUS:
Shows current blocking state for Steam Client and BIOS updates.

IMPORTANT NOTES:
- Requires sudo/root permissions (pkexec)
- Designed for Steam Deck (SteamOS)
- Major SteamOS updates may reset blocks
- Use at your own discretion"

        zenity --info --title="About SteamOS Update Control" --text="$INFO_TEXT" --width=450 --height=400
        
    elif [ "$ACTION" == "Block Updates" ]; then
        check_status > /dev/null
        RET=$?
        if [ $RET -eq 0 ]; then
             zenity --warning --title="Already Blocked" --text="Updates are already blocked.\nNo action needed." --width=400
        else
            if pkexec "$SCRIPT_PATH" --enable; then
                zenity --info --title="Success" --text="Updates have been blocked.\n\nSteamOS, BIOS, and Steam Client updates are now blocked." --width=400
            else
                zenity --error --title="Error" --text="Failed to block updates.\nCheck your password and try again." --width=400
            fi
        fi

    elif [ "$ACTION" == "Unblock Updates" ]; then
        check_status > /dev/null
        RET=$?
        if [ $RET -eq 1 ]; then
             zenity --warning --title="Already Enabled" --text="Updates are already enabled.\nNo action needed." --width=400
        else
            if pkexec "$SCRIPT_PATH" --disable; then
                zenity --info --title="Success" --text="Updates have been unblocked.\n\nSteamOS, BIOS, and Steam Client updates are now enabled." --width=400
            else
                zenity --error --title="Error" --text="Failed to unblock updates.\nCheck your password and try again." --width=400
            fi
        fi
    fi
done
