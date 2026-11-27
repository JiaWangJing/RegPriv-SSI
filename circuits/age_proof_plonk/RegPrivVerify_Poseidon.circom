pragma circom 2.0.0;

include "poseidon.circom";
include "comparators.circom";

template SecureBindingVerify() {
    // === Private Inputs ===
    signal input x;              // Age value
    signal input r1;             // Randomness for age commitment
    signal input threshold;      // Age threshold (e.g., 18)
    signal input ct_hash_private; // ABE CT hash (computed off-chain, private witness)

    // === Public Inputs ===
    signal input public_age_commitment; // C = H(tag, x, r1, ct_hash)
    signal input public_ct_hash;        // ABE CT hash (public for on-chain binding)
    signal input public_age_valid;      // 1 if age >= threshold, else 0

    // --------------------------------------------------------
    // Step 1: Bind ct_hash into Age Commitment
    // C = Poseidon(0x01, x, r1, ct_hash_private)
    // This ensures ZKP is bound to the specific ABE ciphertext
    // --------------------------------------------------------
    component ageHasher = Poseidon(4);
    ageHasher.inputs[0] <== 1;   // Domain tag: AGE_COMMITMENT_WITH_BINDING
    ageHasher.inputs[1] <== x;
    ageHasher.inputs[2] <== r1;
    ageHasher.inputs[3] <== ct_hash_private;
    
    // Constrain computed commitment to match public input
    ageHasher.out === public_age_commitment;

    // --------------------------------------------------------
    // Step 2: Enforce ct_hash consistency
    // Private witness must equal public input
    // --------------------------------------------------------
    ct_hash_private === public_ct_hash;

    // --------------------------------------------------------
    // Step 3: Age Threshold Check (x >= threshold)
    // --------------------------------------------------------
    component ageCheck = GreaterEqThan(64);
    ageCheck.in[0] <== x;
    ageCheck.in[1] <== threshold;
    
    // Constrain validity flag
    ageCheck.out === public_age_valid;
    public_age_valid === 1; // Enforce age is valid
}

// Main component with 3 public inputs
component main {public [public_age_commitment, public_ct_hash, public_age_valid]} 
    = SecureBindingVerify();
