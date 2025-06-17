#!/bin/sh

set -o errexit
set -o nounset

echo "Docker entrypoint script running..."

# Application startup
echo "Starting application…"
if [ "${DEBUG:-0}" = "1" ]; then
    echo "Running in DEBUG mode with auto-reload"
    watchfiles "python -m src.core.entrypoint" --sigint
else
    python -m src.core.entrypoint
fi
