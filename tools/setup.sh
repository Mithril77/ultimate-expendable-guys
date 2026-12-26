#!/usr/bin/env bash
# Gets a fresh Linux clone ready: Godot at /tmp/godot/godot, and assets imported. Takes about 15 s.
set -euo pipefail
cd "$(dirname "$0")/.."
name=Godot_v4.8-stable_linux.x86_64
if [ ! -x /tmp/godot/godot ]; then
	mkdir -p /tmp/godot
	curl -sSLf -o /tmp/godot/godot.zip "https://github.com/godotengine/godot/releases/download/4.8-stable/$name.zip"
	unzip -qo /tmp/godot/godot.zip -d /tmp/godot
	rm /tmp/godot/godot.zip
	mv "/tmp/godot/$name" /tmp/godot/godot
fi
/tmp/godot/godot --headless --path . --import > /tmp/godot/import.log 2>&1 || { tail -20 /tmp/godot/import.log; exit 1; }
echo "Ready: /tmp/godot/godot"
