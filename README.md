RegPriv-SSI Artifact — Reproduction Guide

This artifact reproduces all measurements of Section 6 (Evaluation) of the paper
"RegPriv-SSI: A Regulatable Privacy-Preserving Self-Sovereign Identity Framework":
Plonk micro-benchmarks, DCP-ABE scalability (Java/JPBC), RSA-accumulator dynamics
(Python), end-to-end on-chain gas/latency (Hardhat), hybrid ECDSA-attestation
verification (cold path), a same-circuit Groth16 control, a 0.8k–4k constraint
scaling sweep, and the baseline comparison. Every number in Tables 6–11 and every
panel of Figs. 6–14 is exported by automated scripts — no manual recording.

 1. Entry points (the only two scripts you need)

| Script | Role | Produces |
|---|---|---|
| `unified_eval.py` | Single measurement entry: ABE + Plonk base + Acc sweep + 1k/2k/4k scan (Plonk and Groth16) + E2E (Pure / Hybrid / Groth16) | `unified_summary_v41.csv` (canonical source of truth) |
| `plot_final_v41.py` | Reads the CSV and renders the paper figures (IEEE style, 600 dpi) | `figures_final/.png` |

A live Hardhat node with the five core contracts deployed is required before
`unified_eval.py` (see §3). The scan verifiers (`ScanV`, `ScanG16V`) are compiled
and deployed by the script itself.

 2. Repository layout

| Path | Role | Paper |
|---|---|---|
| `unified_eval.py` | Measurement entry (ABE/Plonk/Acc/scan/E2E → CSV) | §6.2–6.4 |
| `plot_final_v41.py` | CSV → figures | §6 Figs. 6–14 |
| `circuits/age_proof_plonk/` | 806-constraint Circom circuit, final zkey, witness wasm/js, `input.json`, `proof.json`, `public.json`, `verification_key.json` | §6.2.1 |
| `circuits/age_proof_plonk/groth16/` | Same-r1cs Groth16 zkey + proof (control) | §6.4.2 / Table 10 |
| `circuits/scan_1000/`, `scan_2000/`, `scan_4000/` | Scaling circuits: Circom sources, compiled witness generators and Plonk/Groth16 proofs; the Plonk proving keys (`z.zkey`) are rebuilt by `unified_eval.py` on first run | §6.4.2 Table 11 |
| `circuits/ptau/` | Not stored in the repository: `unified_eval.py` generates `pot12_final.ptau` (base) and `pot14_final.ptau` (≤4k scan) locally on first use | §6.1 |
| `crypto/dcpabe/` | Java DCP-ABE (JPBC, 160-bit Type-A), Maven project | §6.2.2 |
| `crypto/rsa-accumulator/` | Python 2048-bit trapdoor-free RSA accumulator | §6.2.3 |
| `hardhat/contracts/` | Solidity 0.8.20: `VCRegistry`, `RegPrivAccumulator`, `PlonkVerifier`, `AttestationVerifier`, `VerifierG16`, `ScanV`, `ScanG16V` | §6.1, §6.3 |
| `hardhat/scripts/deploy_min.js` | Deploys the five core contracts (fully-qualified names avoid the `PlonkVerifier`/`Groth16Verifier` artifact clash) and writes `deployment_all.json` | §6.1 |
| `unified_summary_v41.csv` | Canonical results (one row per metric) | Tables 6–11 |
| `dcpabe_benchmark_results.json` | ABE input cache emitted by the Java test | §6.2.2 |
| `figures_final/`, `logs/` | Generated figures and a measurement log | §6 |

`node_modules/` and the Python venv are not shipped; they are recreated by
`setup.sh`. Development scaffolding (`fix_.py`, `patch_.py`, `apply_fixes_.py`,
legacy `run_evaluation.py` / `v29_.py`, superseded `ultimate_summary_v28/29/30_.csv`)
has been moved to `archive_20261110/` and is not part of the reproduction path.

 3. Environment

| Item | Requirement |
|---|---|
| OS | Ubuntu 22.04 LTS x86_64 |
| Hardware | ≥4 vCPU, ≥8 GB RAM, ≥10 GB free disk (matches §6.1) |
| Python | 3.10 (venv created by `setup.sh`) |
| Node.js / npm | 18.x / 9.x |
| snarkjs | 0.7.4 exactly (CLI on PATH; version-locked — the verifier gas is toolchain-specific, see §6) |
| Circom | 2.x (ships pre-compiled; rebuild optional) |
| JDK / Maven | 17 / ≥3.8 |
| Solidity / Hardhat | 0.8.20 / 2.x |
| Network | Required during `setup.sh` only; runtime is fully local |

Project root must resolve to `/home/jia/regpriv-ssi` (constant `BASE`). Otherwise:
`sudo ln -s "$PWD" /home/jia/regpriv-ssi`.

 4. Run (local Hardhat)

```bash
./setup.sh                        apt + Node 18 + snarkjs@0.7.4 + venv + npm ci + solc + Maven deps
pkill -f "hardhat node" 2>/dev/null || true; sleep 2
(cd hardhat && npx hardhat compile)
(cd hardhat && nohup npx hardhat node > ../logs/hh.log 2>&1 &)
 wait for RPC, then deploy the five core contracts:
(cd hardhat && npx hardhat run scripts/deploy_min.js --network localhost)
python3 -u unified_eval.py        -> unified_summary_v41.csv  (ABE/Plonk/Acc/scan/E2E)
python3 -u plot_final_v41.py      -> figures_final/.png
```

`unified_eval.py` prints staged progress (`[1/8]`…`[8/8]`, per-scale `init i/N`,
per-scan `prove i/reps`). The slowest single step is accumulator `N=10000` witness
generation (≈110 s, one run); the 4k scan Plonk setup is ≈30–60 s. Total ≈8–12 min.
The script aborts on any reverted state-changing tx (`status=0`) or empty contract
address, so a stale node can never silently produce fake gas figures.

 5. What the CSV contains (and how it maps to the paper)

| CSV category | Paper | Headline values (measured) |
|---|---|---|
| `Plonk, Base` | Table 6 / Fig. 6 | 806 multiplicative R1CS (807 total; 3,226 Plonk gates); WitGen 28.02 ms; Prove 3,080.55 ms; Verify 329.99 ms; zkey 7,505 KB; VK 1.99 KB; Proof 2,247 B; Public 104 B (3 signals) |
| `DCP-ABE, N=1..100` | Table 7 / Fig. 7 | N=5: Enc 358.29 / Dec 151.51 ms, CT 3,733 B; N=100: Enc 6,601.58 / Dec 2,803.86 ms, CT 108,608 B (≈106.1 KB) |
| `RSA Acc, N=10..10000` | Table 8 / Fig. 8 | Add/Verify ≈10–17 ms flat (O(1)); WitGen 152→115,047 ms (O(N)); peak RSS 0.01→1.94 MB (`tracemalloc`) |
| `ScaleScan, C=1001/2001/4001` | Table 11 | Plonk gas 290,859 / 292,345 / 291,629 (near-constant); Groth16 gas 228,467 / 228,479 / 228,479; Prove 2,734 / 4,808 / 9,234 ms (grows) |
| `E2E, verify` (Pure Plonk) | Table 9 / Fig. 9 | 294,634 gas (estimate, same-source 806 proof) |
| `E2E, verify_g16` | Table 10 | 228,479 gas (same-circuit Groth16 control) |
| `E2E, verify_hybrid` | Table 9 / Fig. 9 | 57,372 gas cold path (ecrecover + whitelist SLOAD + anti-replay nonce SSTORE); ≈23,705 gas hot-path lower bound (footnote, not the primary figure) |
| `E2E, did/issue/audit/delete/cross_` | Table 9 | receipt `gasUsed`, `status=1`, cold SSTORE included: DID 30,104; issue 103,573; audit 119,981; delete 72,829; x-init 43,425; x-conf 26,656 |
| `System, Throughput` | Fig. 13 | TPS pure 8.49; Groth16 10.94; hybrid cold 43.58 (hot-bound 105.5 as footnote) |

 6. Measurement conventions (read before comparing numbers)

- Verifier gas = `estimate_gas` for view-type verifiers (Plonk / Groth16 / hybrid);
  on Hardhat this differs from receipt `gasUsed` by <2%. State-changing ops =
  receipt `gasUsed` of `status=1` transactions.
- Hybrid is reported cold-path (57,372). The current `AttestationVerifier.sol`
  persists a replay-prevention nonce (`usedNonces[...] = true`), so a fresh nonce
  incurs a cold SSTORE; the legacy 23,705 figure is a hot-path / no-nonce-write
  lower bound and is given parenthetically, not as the reproducible main result.
  (A nonce-bitmap or batch design could amortize this write — left as future work to
  preserve the auditable single-credential replay model.)
- Circuit scaling is capped at 4k because the local `pot14` ceremony supports
  ≤16,384 Plonk gates (a 10k-R1CS circuit expands to ≈40k gates and needs `pot16/17`).
  Accumulator scaling is capped at 10⁴: `N=10⁵` witness generation (O(N) modular
  product) is impractical on a single 8 GB VM. Both limits are stated in §6.5.
- Trusted setup is local. A single-party Phase-1 Powers-of-Tau (`pot12` for the
  base, `pot14` for the sweep) and the circuit-specific Phase-2 were run locally with
  snarkjs 0.7.4 for prototype evaluation; on-chain gas figures are independent
  of setup provenance. snarkjs is pinned to 0.7.4 because the verifier benchmark is
  version-specific.
- Cross-chain timelock (12 s) is simulated with `evm_increaseTime` + `evm_mine`
  (§6.4.3); the 12,007 ms `cross_conf` latency is the enforced wait, not compute.
- The E2E script signs with Hardhat's publicly documented default account 0
  (`0xac09…ff80`) — a well-known test-only key, not a secret.

 7. Optional: Sepolia smoke test

Full public-testnet replication is future work (faucet quota + large Plonk-verifier
deployment cost). A minimal smoke test that confirms the local figures are
representative can be run by deploying only `AttestationVerifier` and `VerifierG16`:

1. Add to `hardhat/hardhat.config.js` → `networks.sepolia = { url: process.env.SEPOLIA_RPC_URL, accounts: process.env.DEPLOYER_PRIVATE_KEY ? [process.env.DEPLOYER_PRIVATE_KEY] : [] }` (Alchemy/Infura free-tier RPC; `.env` git-ignored).
2. Fund the deployer from a Sepolia faucet (≈0.1 ETH suffices for these two small verifiers).
3. `npx hardhat run scripts/deploy_min.js --network sepolia`, then call `addVerifier(deployer)` and `verifyAttestation(...)` / `verifyProof(...)` and record receipt `gasUsed` (≥5 runs). Expect hybrid ≈55–60k and Groth16 ≈220–240k, matching local.

 8. Reproducibility note

All figures are regenerated from `unified_summary_v41.csv` by `plot_final_v41.py`
(no hand-drawn charts). Re-running §4 on the same toolchain reproduces the CSV to
within JVM/CPU scheduling jitter (ABE ±5–15%, Acc ±5%); on-chain gas is deterministic
for a given snarkjs/Solidity version. The full prototype (Solidity, Circom, DCP-ABE,
RSA accumulator, evaluation + plotting scripts) and all measurement data are openly
available in this repository.