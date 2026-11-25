#!/usr/bin/env bash
# Forwarding alias kept for compatibility; canonical entry point is build.sh
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/build.sh" "$@"
