#!/usr/bin/env bash
# 01-system.sh — Update system packages and install prerequisites
set -euo pipefail

echo "==> [1/4] Updating system packages..."
apt-get update -y
apt-get upgrade -y

echo "==> [1/4] Installing prerequisites..."
apt-get install -y \
    curl \
    git \
    ca-certificates \
    gnupg \
    dnsutils

echo "==> [1/4] System update complete."
