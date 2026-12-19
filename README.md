# Steam Client Update Control

[简体中文](README_CN.md) · [MIT license](LICENSE)

Pause or resume **Steam client** updates on Linux from a desktop launcher or the terminal. Designed for SteamOS, Bazzite and other systems using the native Steam client. Run it as the user who normally runs Steam.

This fork edits only two preferences in the user's `steam.cfg`. It does **not** manage operating system, BIOS, firmware, Gamescope, game or Decky updates. It doesn't change system services or request administrator access.

> **Configuration, not a version lock.** Steam can ignore these settings. The tool checks the saved file, not the behavior of a running client. It does not downgrade Steam or cancel an update already downloaded. Pausing may delay security fixes; resume updates when you can.

## Desktop launcher

Requires Python 3.8+ and Zenity. Use Desktop Mode and **exit Steam completely** before changing preferences.

1. Download the [standalone launcher](https://raw.githubusercontent.com/RosenYin/Steam-Client-Update-Control/main/SteamClientUpdateControl.desktop) from this fork. Save the raw file, not a GitHub HTML page.
2. Allow execution in the file manager, or run `chmod +x SteamClientUpdateControl.desktop` in the download directory. Open the launcher or copy it to `~/.local/share/applications/` to add it to the applications menu.
3. Select **Check configuration**, **Pause client updates** or **Allow client updates**. Check the path shown in the result. After a change, restart Steam and manually confirm that client updates have paused or resumed. Checking the configuration does not require a restart.
4. To undo a pause, select **Allow client updates** before removing the launcher.

The desktop file embeds the same Python code as the CLI. No checkout or temporary executable is required. If your desktop does not allow launchers, use the GUI script from a checkout. An old `SteamOSUpdateControl.desktop` is a separate application: installing this fork does not replace it or undo changes to services made by other tools.

## From a checkout

The shell entry points require Bash and Python 3. Zenity is only required for the GUI. From the repository directory:

```bash
./steam-client-update-gui.sh

./steam-client-update-control.sh status   # read only; also the default
./steam-client-update-control.sh block    # request a pause
./steam-client-update-control.sh unblock  # remove the pause flags
```

For compatibility, `enable` means **enable the block** (`block`), and `disable` means **disable the block** (`unblock`). Prefer `block` and `unblock` to avoid confusion. Successful commands exit with 0; errors are reported on stderr with a nonzero status. An unpaused configuration is not an error.

### Choosing the Steam installation

The tool checks `~/.local/share/Steam`, `~/.steam/steam`, `~/.steam/root` and `~/.steam/debian-installation`. Aliases pointing to the same directory count once. It never creates a missing installation. If there is more than one installation or Steam is elsewhere, specify the existing directory that should contain `steam.cfg`, **not** the `steamapps` library:

```bash
STEAM_DIR="$HOME/.local/share/Steam" ./steam-client-update-control.sh status
```

Use the same override for subsequent actions. It also works with the GUI script. If both `Steam.cfg` and `steam.cfg` exist in one directory, resolve the ambiguity manually. A single existing `Steam.cfg` retains its spelling.

## What changes

`block` adds only missing lines from this pair:

```ini
BootStrapperInhibitAll=enable
BootStrapperForceSelfUpdate=disable
```

`unblock` removes matching assignments, including those written by the upstream tool. It deletes the file only if removing the flags leaves no other content. Comments, unrelated settings, line endings and existing file permissions are preserved. Edits are staged in the same directory and read back after writing. Repeating the same action is a no-op.

- **Partial configuration** means only one flag was found. `block` completes the pair; `unblock` removes the matching flag.
- Conflicting values, configuration file links, and non-text files are not overwritten. If an older tool created a root-owned file, inspect it and resolve ownership separately. Do not run this tool as root.
- If Steam updates anyway, check the selected path, restart Steam fully and check the client's `logs/bootstrap_log.txt`. An unchanged version alone does not prove that update checks stopped.

## Development

Edit `steam-client-update-control.py`, not the encoded desktop entry. Rebuild and test as a regular user:

```bash
./build-desktop.sh
python3 test_update_control.py -v
desktop-file-validate SteamClientUpdateControl.desktop
```

The build script needs GNU `base64`. Tests use temporary home directories and a Zenity test double. They check the embedded code against the source, not a live Steam installation.

## Credits

Forked from [jdros15/SteamOS-Update-Control](https://github.com/jdros15/SteamOS-Update-Control). Original concept and script: `.crowland` on Discord. The upstream project credits the [rwsteamos guide](https://rentry.org/rwsteamos). Original copyright and MIT terms are preserved in [LICENSE](LICENSE). Not affiliated with Valve.
