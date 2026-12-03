#!/bin/bash
# one-off setup for the page checks (run from anywhere)
cd "$(dirname "$0")" && npm install --silent && npx playwright install chromium >/dev/null && echo "test tools ready"
