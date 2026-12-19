#!/bin/bash
# Keep the original shell entry point; GUI and CLI use the same implementation.
exec python3 -I "$(dirname -- "$0")/steam-client-update-control.py" "$@"
