#!/bin/bash
# Regenerate the standalone launcher after editing the shared implementation.
set -eu
cd -- "$(dirname -- "$0")"
payload=$(base64 -w0 steam-client-update-control.py)
cat > SteamClientUpdateControl.desktop <<EOF_DESKTOP
#!/usr/bin/env xdg-open
[Desktop Entry]
Type=Application
Name=Steam Client Update Control
Comment=Pause or resume Steam client updates for this user
Comment[zh_CN]=暂停或恢复当前用户的 Steam 客户端更新
Exec=python3 -I -c "import base64;exec(base64.b64decode('$payload'))" --gui
Icon=steam
Terminal=false
Categories=Settings;
EOF_DESKTOP
chmod +x SteamClientUpdateControl.desktop
