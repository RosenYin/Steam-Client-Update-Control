# SteamOS Update Control

### A Steam Deck Update Management Tool

A user-friendly GUI tool specifically designed for the **Steam Deck**, allowing you to block or unblock Steam Client, SteamOS system, and BIOS/firmware updates with a simple graphical interface.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Platform](https://img.shields.io/badge/platform-Steam%20Deck-blue.svg)
![Shell](https://img.shields.io/badge/shell-bash-green.svg)

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [What It Does](#what-it-does)
- [Installation](#installation)
- [Usage](#usage)
- [How It Works](#how-it-works)
- [Important Notes](#important-notes)
- [Troubleshooting](#troubleshooting)
- [Credits](#credits)
- [License](#license)

## Overview

**SteamOS Update Control** is a lightweight tool created exclusively for **Valve's Steam Deck** handheld gaming device. It gives Steam Deck users granular control over system updates, allowing you to manage when and how your device updates. Whether you want to maintain a stable configuration for gaming, prevent unwanted updates during critical sessions, or simply have more control over your Steam Deck's software, this tool provides an easy-to-use graphical interface for managing update behavior.

> **Note**: While this tool is built for SteamOS (the Steam Deck's operating system), it is specifically tested and optimized for the Steam Deck hardware and may work on other SteamOS installations with modifications.

## Features

- **Steam Deck Optimized** - Built specifically for Valve's Steam Deck handheld
- **Graphical User Interface** - Simple Zenity-based GUI perfect for Desktop Mode
- **Block/Unblock Updates** - Control Steam Client, SteamOS, and BIOS updates
- **Status Checking** - View current blocking state at a glance
- **Secure Execution** - Uses `pkexec` for proper privilege escalation
- **Single File Distribution** - Self-contained `.desktop` file with embedded script
- **Desktop Integration** - Appears in your Steam Deck's application menu like any other app

## What It Does

This tool manages three types of updates on your Steam Deck:

### 1. **Steam Client Updates**
- Blocks automatic Steam client updates by creating/modifying `steam.cfg`
- Prevents the Steam bootstrapper from forcing updates

### 2. **SteamOS System Updates**
- Controls system-level updates through configuration management
- Maintains your current SteamOS version

### 3. **BIOS/Firmware Updates**
- Masks the `jupiter-bios-update.service` systemd service
- Prevents automatic BIOS and firmware updates

## Installation

### Method 1: Using the Desktop File (Recommended)

1. Download `SteamOSUpdateControl.desktop` to your Steam Deck
2. Make it executable:
   ```bash
   chmod +x SteamOSUpdateControl.desktop
   ```
3. Double-click the file or move it to `~/.local/share/applications/` for menu integration
4. The script will extract and run automatically

### Method 2: Using Individual Scripts

1. Clone or download this repository:
   ```bash
   git clone https://github.com/yourusername/SteamOSManager.git
   cd SteamOSManager
   ```

2. Make the scripts executable:
   ```bash
   chmod +x steamos-update-gui.sh
   chmod +x steamos-update-control.sh
   ```

3. Run the GUI:
   ```bash
   ./steamos-update-gui.sh
   ```

### Method 3: Install to Applications Menu

```bash
# Copy the desktop file to your applications directory
cp SteamOSUpdateControl.desktop ~/.local/share/applications/

# Update desktop database
update-desktop-database ~/.local/share/applications/
```

## Usage

### Graphical Interface

1. Launch "SteamOS Update Control" from your application menu or by running:
   ```bash
   ./steamos-update-gui.sh
   ```

2. Select an action:
   - **Check Update Block Status** - View current blocking state
   - **Block Updates** - Disable all updates (Steam, SteamOS, BIOS)
   - **Unblock Updates** - Re-enable all updates
   - **Info** - Display detailed information about the tool

3. Enter your password when prompted (via `pkexec`)

### Command Line Interface

For advanced users, the core script can be used directly:

```bash
# Block all updates
sudo ./steamos-update-control.sh enable

# Unblock all updates
sudo ./steamos-update-control.sh disable
```

## How It Works

### Blocking Updates

When you **Block Updates**, the tool:

1. **Creates `steam.cfg`** at `~/.local/share/Steam/steam.cfg` with:
   ```
   BootStrapperInhibitAll=enable
   BootStrapperForceSelfUpdate=disable
   ```

2. **Masks the BIOS update service**:
   ```bash
   systemctl mask jupiter-bios-update.service
   systemctl stop jupiter-bios-update.service
   ```

### Unblocking Updates

When you **Unblock Updates**, the tool:

1. **Removes `steam.cfg`** to restore default Steam update behavior

2. **Unmasks the BIOS update service**:
   ```bash
   systemctl unmask jupiter-bios-update.service
   systemctl start jupiter-bios-update.service
   ```

## Important Notes

### General Warnings

- **Requires Root Permissions**: The tool uses `pkexec` to request administrator privileges
- **SteamOS Specific**: Designed specifically for Steam Deck running SteamOS
- **Update Resets**: Major SteamOS updates may reset these blocks
- **Use at Your Own Risk**: Blocking updates may prevent important security patches
- **Restart Required**: Restart Steam or your device after making changes for full effect

### When to Use This Tool

**Good Use Cases:**
- Maintaining a stable gaming configuration
- Preventing updates during tournaments or events
- Testing specific SteamOS versions
- Avoiding updates with known issues

**Not Recommended:**
- Long-term blocking of security updates
- If you're unfamiliar with system administration
- On production/critical systems without backups

### Read-Only Filesystem

SteamOS uses a read-only root filesystem by default. The BIOS service masking may require:

```bash
sudo steamos-readonly disable
# Make your changes
sudo steamos-readonly enable
```

However, this tool primarily modifies user-space files and systemd masks, which typically work without disabling read-only mode.

## Troubleshooting

### "zenity is required but not installed"

Install Zenity (should be pre-installed on SteamOS):
```bash
sudo pacman -S zenity
```

### Changes Don't Take Effect

1. Restart the Steam client completely
2. Or reboot your Steam Deck
3. Verify status using "Check Update Block Status"

### Permission Denied Errors

Ensure the scripts are executable:
```bash
chmod +x steamos-update-gui.sh
chmod +x steamos-update-control.sh
```

### BIOS Service Won't Mask

Try disabling read-only mode temporarily:
```bash
sudo steamos-readonly disable
./steamos-update-gui.sh
sudo steamos-readonly enable
```

### Desktop File Doesn't Launch

1. Verify it's executable: `chmod +x SteamOSUpdateControl.desktop`
2. Check if `base64` is available: `which base64`
3. Try running the GUI script directly: `./steamos-update-gui.sh`

## Credits

This project builds upon the excellent work of the SteamOS community:

- **Full Guide Reference**: [rwsteamos Guide](https://rentry.org/rwsteamos) - Comprehensive SteamOS customization guide
- **Original Script**: `.crowland` from Discord - Original implementation and concept
- **Current Implementation**: Enhanced with GUI, status checking, and desktop integration

Special thanks to the SteamOS and Steam Deck communities for their continued contributions to making the platform more customizable and user-friendly.

## License

This project is licensed under the MIT License - see below for details:

```
MIT License

Copyright (c) 2024 SteamOS Update Control Contributors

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
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

### Development

The project consists of three main files:

- `steamos-update-control.sh` - Core update blocking logic
- `steamos-update-gui.sh` - Zenity-based GUI wrapper
- `SteamOSUpdateControl.desktop` - Desktop entry with embedded script

## Support

If you encounter issues:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review the [rwsteamos Guide](https://rentry.org/rwsteamos) for additional context
3. Open an issue on GitHub with detailed information about your problem

## Related Resources

- [SteamOS Documentation](https://help.steampowered.com/en/faqs/view/671A-4453-E8D2-323C)
- [rwsteamos Guide](https://rentry.org/rwsteamos) - Full customization guide
- [Steam Deck Community](https://www.reddit.com/r/SteamDeck/)

---

**Disclaimer**: This tool is not affiliated with or endorsed by Valve Corporation. Use at your own risk. Always ensure you have backups before making system modifications.
