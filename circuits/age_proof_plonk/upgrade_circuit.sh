#!/bin/bash
set -e 

echo "==================== [1/6] Generating input.json ===================="
node generate_input.js

echo "==================== [2/6] Fixing include paths ===================="
sed -i 's|include.*poseidon.circom.*;|include "poseidon.circom";|g' RegPrivVerify_Poseidon.circom
sed -i 's|include.*comparators.circom.*;|include "comparators.circom";|g' RegPrivVerify_Poseidon.circom
grep "^include" RegPrivVerify_Poseidon.circom

echo "==================== [3/6] Compiling circuit ===================="
CIRCOMLIB_DIR=$(find /home/jia/regpriv-ssi -type f -name "poseidon.circom" ! -path "*/test/*" 2>/dev/null | head -1 | xargs dirname)
if [ -z "$CIRCOMLIB_DIR" ]; then
    echo "ERROR: circomlib not found!"
    exit 1
fi
echo "Using circomlib at: $CIRCOMLIB_DIR"
circom RegPrivVerify_Poseidon.circom --r1cs --wasm --sym -l "$CIRCOMLIB_DIR" -o .

echo "==================== [4/6] Plonk Setup + Prove + Verify ===================="
PTAU_FILE=$(find /home/jia/regpriv-ssi -name "*.ptau" 2>/dev/null | head -1)
snarkjs plonk setup RegPrivVerify_Poseidon.r1cs "$PTAU_FILE" circuit_final.zkey
snarkjs zkey export verificationkey circuit_final.zkey verification_key.json
node RegPrivVerify_Poseidon_js/generate_witness.js RegPrivVerify_Poseidon_js/RegPrivVerify_Poseidon.wasm input.json witness.wtns
snarkjs plonk prove circuit_final.zkey witness.wtns proof.json public.json
snarkjs plonk verify verification_key.json public.json proof.json

echo "==================== [5/6] Final Verification ===================="
snarkjs r1cs info RegPrivVerify_Poseidon.r1cs | grep -E "Constraints|Public"
stat --format="Proof: %s Bytes" proof.json
echo "Public Inputs:"
cat public.json
echo ""
echo "✅ EXPECTED: Constraints ~800-950, Public Inputs = 5"
