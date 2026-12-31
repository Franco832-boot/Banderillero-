#!/bin/sh
set -eu
cd "$(dirname "$0")"
sudo apt-get update
sudo apt-get install -y python3 python3-tk flightgear
sudo install -m 0644 litestar.xml /usr/share/games/flightgear/Protocol/litestar.xml
