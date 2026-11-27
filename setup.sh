#!/usr/bin/env bash
#
# RegPriv-SSI artifact setup script
# Installs system/runtime dependencies and prepares the local reproduction environment.
#
# Usage:
#   chmod +x setup.sh
#   ./setup.sh
#

set -uo pipefail

cd "$(dirname "$0")"

echo "=============================================="
echo " RegPriv-SSI artifact setup"
echo " Working directory: $(pwd)"
echo "=============================================="

# ------------------------------------------------------------------
# 0. Basic checks
# ------------------------------------------------------------------
if [ ! -f "unified_eval.py" ]; then
  echo "ERROR: unified_eval.py not found in current directory."
  echo "Please run this script from the project root: /home/jia/regpriv-ssi"
  exit 1
fi

if [ ! -f "plot_final_v41.py" ]; then
  echo "WARNING: plot_final_v41.py not found."
  echo "         setup will continue, but run_all.sh will fail at plotting stage."
fi

if [ ! -d "hardhat" ]; then
  echo "ERROR: hardhat/ directory not found."
  exit 1
fi

if [ ! -d "crypto/dcpabe" ]; then
  echo "ERROR: crypto/dcpabe not found."
  exit 1
fi

if [ ! -d "crypto/rsa-accumulator" ]; then
  echo "ERROR: crypto/rsa-accumulator not found."
  exit 1
fi

# ------------------------------------------------------------------
# 1. System packages
# ------------------------------------------------------------------
echo
echo "[1/7] Installing system packages..."

sudo apt-get update -y || true

sudo apt-get install -y \
  openjdk-17-jdk \
  maven \
  curl \
  wget \
  git \
  build-essential \
  python3 \
  python3-venv \
  python3-pip \
  unzip \
  || true

# ------------------------------------------------------------------
# 2. Node.js 18.x
# ------------------------------------------------------------------
echo
echo "[2/7] Checking Node.js..."

need_node_install=0

if ! command -v node >/dev/null 2>&1; then
  need_node_install=1
else
  node_major="$(node -v | sed 's/^v//' | cut -d. -f1)"
  if [ "${node_major:-0}" -lt 18 ]; then
    need_node_install=1
  fi
fi

if [ "$need_node_install" -eq 1 ]; then
  echo "Installing Node.js 18.x..."
  curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash - || true
  sudo apt-get install -y nodejs || true
fi

echo "node: $(node -v 2>/dev/null || echo 'not found')"
echo "npm : $(npm -v 2>/dev/null || echo 'not found')"

# ------------------------------------------------------------------
# 3. snarkjs 0.7.4 (version locked)
# ------------------------------------------------------------------
echo
echo "[3/7] Installing snarkjs@0.7.4..."

sudo npm install -g snarkjs@0.7.4 2>/dev/null || npm install -g snarkjs@0.7.4 || true

if command -v snarkjs >/dev/null 2>&1; then
  echo "snarkjs: $(snarkjs --version 2>/dev/null | head -1)"
else
  echo "WARNING: snarkjs is not on PATH after installation."
  echo "         Try: npm install -g snarkjs@0.7.4"
fi

# ------------------------------------------------------------------
# 4. circom 2.x
# ------------------------------------------------------------------
echo
echo "[4/7] Checking circom..."

export PATH="$HOME/.local/bin:$PATH"

if ! command -v circom >/dev/null 2>&1; then
  echo "Installing circom 2.1.6 linux-amd64 binary to ~/.local/bin..."
  mkdir -p "$HOME/.local/bin"

  arch="$(uname -m)"
  if [ "$arch" = "x86_64" ]; then
    circom_url="https://github.com/iden3/circom/releases/download/v2.1.6/circom-linux-amd64"
  elif [ "$arch" = "aarch64" ]; then
    circom_url="https://github.com/iden3/circom/releases/download/v2.1.6/circom-arm64"
  else
    circom_url=""
  fi

  if [ -n "$circom_url" ]; then
    curl -fsSL -o "$HOME/.local/bin/circom" "$circom_url" && chmod +x "$HOME/.local/bin/circom" || \
      echo "WARNING: circom automatic download failed. Install circom 2.x manually."
  else
    echo "WARNING: unsupported architecture '$arch'. Install circom 2.x manually."
  fi

  if ! grep -q '.local/bin' "$HOME/.bashrc" 2>/dev/null; then
    echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
  fi
fi

if command -v circom >/dev/null 2>&1; then
  echo "circom: $(circom --version 2>/dev/null || echo 'unknown')"
else
  echo "WARNING: circom not found. Circuits are pre-compiled, but rebuilding requires circom 2.x."
fi

# ------------------------------------------------------------------
# 5. Python virtual environment
# ------------------------------------------------------------------
echo
echo "[5/7] Preparing Python venv..."

if [ ! -d "venv" ]; then
  python3 -m venv venv
fi

./venv/bin/python -m pip install --upgrade pip >/dev/null 2>&1 || true
./venv/bin/pip install web3 numpy matplotlib >/dev/null 2>&1 || true

echo "Python venv ready."

# ------------------------------------------------------------------
# 6. Hardhat dependencies and Solidity compilation
# ------------------------------------------------------------------
echo
echo "[6/7] Preparing Hardhat..."

cd hardhat

if [ -f "package-lock.json" ]; then
  npm ci || npm install
else
  npm install
fi

npx hardhat compile || true

cd ..

# ------------------------------------------------------------------
# 7. Maven DCP-ABE preparation
# ------------------------------------------------------------------
echo
echo "[7/7] Preparing Java DCP-ABE module..."

cd crypto/dcpabe
mvn -q -DskipTests test-compile 2>/dev/null || true
cd ../..

# ------------------------------------------------------------------
# Final notes
# ------------------------------------------------------------------
echo
echo "=============================================="
echo " Setup completed."
echo "=============================================="
echo
echo "Important notes:"
echo "  - Powers-of-Tau files are generated locally by unified_eval.py."
echo "    pot12_final.ptau is used for the 806-constraint base circuit."
echo "    pot14_final.ptau is used for the 1k/2k/4k scaling circuits."
echo "  - No external PTAU download is required or attempted."
echo "  - Run reproduction with:"
echo "      chmod +x run_all.sh"
echo "      ./run_all.sh"
echo