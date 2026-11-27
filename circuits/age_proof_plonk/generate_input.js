const circomlibjs = require("circomlibjs");
const fs = require("fs");

async function main() {
    const poseidon = await circomlibjs.buildPoseidon();
    const F = poseidon.F;

    const x = BigInt(25);
    const r1 = BigInt("1234567890123456789012345678901234567890");
    const threshold = BigInt(18);

    // Step 1: Compute ABE CT Hash OFF-CHAIN (simulated)
    // In production, this is Poseidon(actual_abe_ciphertext_bytes)
    // Here we use a deterministic mock for testing
    const mock_ct_preimage = BigInt("123456789012345678901234567890");
    const ct_hash_raw = poseidon([mock_ct_preimage]);
    const ct_hash = F.toObject(ct_hash_raw).toString();

    // Step 2: Compute Age Commitment WITH ct_hash binding
    // C = Poseidon(0x01, x, r1, ct_hash)
    const C_raw = poseidon([BigInt(1), x, r1, ct_hash_raw]);
    const C = F.toObject(C_raw).toString();

    // Step 3: Age validity
    const age_valid = (x >= threshold) ? "1" : "0";

    const input = {
        // Private inputs
        x: x.toString(),
        r1: r1.toString(),
        threshold: threshold.toString(),
        ct_hash_private: ct_hash,
        
        // Public inputs
        public_age_commitment: C,
        public_ct_hash: ct_hash,
        public_age_valid: age_valid
    };

    fs.writeFileSync("input.json", JSON.stringify(input, null, 2));
    console.log("✅ New input.json generated (Public Commitment)!");
    console.log("   ct_hash =", ct_hash);
    console.log("   C (bound) =", C);
    console.log("   Total fields:", Object.keys(input).length);
}

main().catch(e => { console.error(e); process.exit(1); });
