#!/bin/sh
# sudo ./on_at_start.sh        the server starts with this computer, and again if it ever ends by a mistake
# sudo ./on_at_start.sh off    not any more
set -e
unit=/etc/systemd/system/factory-fighter.service
if [ "$(id -u)" != 0 ]; then
	echo "Please start it with sudo." >&2
	exit 1
fi
if [ "$1" = off ]; then
	systemctl disable --now factory-fighter
	rm -f "$unit"
	systemctl daemon-reload
	exit 0
fi
folder=$(cd "$(dirname "$0")" && pwd)
# Not as root: as whoever owns the folder.
owner=$(stat -c %U "$folder")
if [ "$owner" = root ]; then
	echo "The folder belongs to root. Give it to an ordinary user first: chown -R NAME '$folder'" >&2
	exit 1
fi
cat > "$unit" <<UNIT
[Unit]
Description=Factory fighter server
After=network-online.target
Wants=network-online.target

[Service]
User=$owner
WorkingDirectory="$folder"
ExecStart="$folder/ff-server" keep "$folder"
Restart=always
RestartSec=5
# It needs its owner; starting it again would not help.
RestartPreventExitStatus=2 4
# It saves the world first.
KillSignal=SIGTERM
TimeoutStopSec=60
NoNewPrivileges=true
ProtectSystem=full
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now factory-fighter
echo "It runs, and will start with this computer. What it says: journalctl -u factory-fighter"
