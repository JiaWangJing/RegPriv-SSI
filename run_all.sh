#!/usr/bin/env bash
#
# RegPriv-SSI artifact full reproduction script
#
# This script:
#   1. activates the Python venv;
#   2. starts a local Hardhat node;
#   3. compiles Solidity contracts;
#   4. deploys the five core contracts;
#   5. runs unified_eval.py to generate unified_summary_v41.csv;
#   6. runs plot_final_v41.py to generate figures_final/*.png;
#   7. prints a short sanity summary.
#
# Usage:
#   chmod +x run_all.sh
#   ./run_all.sh
#

set -uo pipefail

cd "$(dirname "$0")"

# Ensure the Hardhat node is stopped on normal exit, Ctrl+C, or failure.
trap 'pkill -f "hardhat node" 2>/dev/null || true' EXIT INT TERM

echo "=============================================="
echo " RegPriv-SSI full reproduction"
echo " Working directory: $(pwd)"
echo "=============================================="

# ------------------------------------------------------------------
# 0. Environment
# ------------------------------------------------------------------
if [ ! -d "venv" ]; then
  echo "ERROR: venv not found. Please run ./setup.sh first."
  exit 1
fi

source venv/bin/activate
export PATH="$HOME/.local/bin:$PATH"

mkdir -p logs figures_final

required_files=(
  "unified_eval.py"
  "plot_final_v41.py"
  "hardhat/scripts/deploy_min.js"
  "circuits/age_proof_plonk/age_ge_18.circom"
  "circuits/age_proof_plonk/input.json"
)

for f in "${required_files[@]}"; do
  if [ ! -e "$f" ]; then
    echo "ERROR: required file missing: $f"
    exit 1
  fi
done

# ------------------------------------------------------------------
# 1. Stop old node and recompile contracts
# ------------------------------------------------------------------
echo
echo "[1/6] Cleaning old Hardhat node and recompiling contracts..."

pkill -f "hardhat node" 2>/dev/null || true
sleep 2

cd hardhat
rm -rf cache artifacts
npx hardhat compile
cd ..

# ------------------------------------------------------------------
# 2. Start Hardhat node
# ------------------------------------------------------------------
echo
echo "[2/6] Starting local Hardhat node..."

cd hardhat
nohup npx hardhat node > ../logs/hh.log 2>&1 &
cd ..

echo "Waiting for RPC endpoint http://127.0.0.1:8545 ..."

node_ready=0
for i in $(seq 1 60); do
  if curl -s -X POST \
    -H 'Content-Type: application/json' \
    --data '{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}' \
    http://127.0.0.1:8545 | grep -q '"result"'; then
    echo "NODE_READY"
    node_ready=1
    break
  fi
  sleep 1
done

if [ "$node_ready" -ne 1 ]; then
  echo "ERROR: Hardhat node did not become ready in 60 seconds."
  echo "See logs/hh.log"
  exit 1
fi

# ------------------------------------------------------------------
# 3. Deploy five core contracts
# ------------------------------------------------------------------
echo
echo "[3/6] Deploying five core contracts..."

cd hardhat
npx hardhat run scripts/deploy_min.js --network localhost
cd ..

if [ ! -f "hardhat/deployment_all.json" ]; then
  echo "ERROR: hardhat/deployment_all.json was not created."
  exit 1
fi

python3 - <<'PYCHK'
import json, sys
from web3 import Web3

w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:8545"))
d = json.load(open("hardhat/deployment_all.json"))
keys = ["registry", "accumulator", "plonkVerifier", "attestationVerifier", "verifierG16"]

missing = [k for k in keys if not d.get(k) or str(d[k]) == "None"]
if missing:
    print("ERROR: missing deployed contract keys:", missing)
    sys.exit(1)

empty = []
for k in keys:
    addr = d[k]
    code = w3.eth.get_code(addr)
    if len(code) <= 2:
        empty.append(k)

if empty:
    print("ERROR: contracts have no on-chain code:", empty)
    sys.exit(1)

print("DEPLOY_CHECK_OK")
print("Addresses:")
for k in keys:
    print(f"  {k}: {d[k]}")
PYCHK

if [ $? -ne 0 ]; then
  echo "ERROR: deployment check failed."
  exit 1
fi

# ------------------------------------------------------------------
# 4. Run unified evaluation
# ------------------------------------------------------------------
echo
echo "[4/6] Running unified evaluation..."
echo "        This includes:"
echo "        - DCP-ABE Java benchmark N=1..100"
echo "        - Plonk base 806-constraint micro-benchmark"
echo "        - RSA accumulator N=10..10000"
echo "        - Plonk/Groth16 circuit scaling C=1001/2001/4001"
echo "        - E2E Hardhat lifecycle: DID, issue, pure Plonk, Groth16, hybrid, audit, delete, cross-chain"
echo
echo "        The slowest expected step is RSA accumulator N=10000 witness generation (~110 s)."
echo

python3 -u unified_eval.py 2>&1 | tee logs/unified_run.log

if [ ${PIPESTATUS[0]} -ne 0 ]; then
  echo "ERROR: unified_eval.py failed."
  exit 1
fi

if [ ! -f "unified_summary_v41.csv" ]; then
  echo "ERROR: unified_summary_v41.csv was not generated."
  exit 1
fi

# ------------------------------------------------------------------
# 5. Generate figures
# ------------------------------------------------------------------
echo
echo "[5/6] Generating paper figures..."

python3 -u plot_final_v41.py 2>&1 | tee logs/plot_run.log

if [ ${PIPESTATUS[0]} -ne 0 ]; then
  echo "ERROR: plot_final_v41.py failed."
  exit 1
fi

# ------------------------------------------------------------------
# 6. Sanity summary
# ------------------------------------------------------------------
echo
echo "[6/6] Printing canonical CSV summary..."

echo
echo "=== Plonk base ==="
grep -E "^Plonk,Base" unified_summary_v41.csv || true

echo
echo "=== DCP-ABE N=5 and N=100 ==="
grep -E "^DCP-ABE,N=(5|100),(enc|dec|ct_b)" unified_summary_v41.csv || true

echo
echo "=== RSA accumulator key scales ==="
grep -E "^RSA Acc,N=(10|100|1000|5000|10000),(add Time|ver Time|del Time|wit Time|MemPeak)" unified_summary_v41.csv || true

echo
echo "=== Circuit scaling: Plonk vs Groth16 ==="
grep -E "^ScaleScan" unified_summary_v41.csv || true

echo
echo "=== E2E lifecycle ==="
grep -E "^E2E,(did|issue|verify|verify_g16|verify_hybrid|audit|delete|cross_init|cross_conf),(Gas|Time)" unified_summary_v41.csv || true

echo
echo "=== Throughput ==="
grep -E "^System,Throughput" unified_summary_v41.csv || true

echo
echo "=== Generated figures ==="
ls -1 figures_final || true

echo
echo "=============================================="
echo " ALL_DONE"
echo " Canonical CSV: unified_summary_v41.csv"
echo " Figures:       figures_final/"
echo " Logs:          logs/unified_run.log, logs/plot_run.log, logs/hh.log"
echo "=============================================="
echo
echo "The Hardhat node will be stopped automatically by the EXIT trap."