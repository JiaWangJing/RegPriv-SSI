const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const [dep] = await hre.ethers.getSigners();
  const spec = [
    ["VCRegistry", "registry"],
    ["RegPrivAccumulator", "accumulator"],
    ["PlonkVerifier", "plonkVerifier"],
    ["AttestationVerifier", "attestationVerifier"],
    ["VerifierG16", "verifierG16"]
  ];
  const out = {};
  for (const [name, key] of spec) {
    const f = await hre.ethers.getContractFactory(name);
    const c = await f.deploy(dep.address);
    await c.waitForDeployment();
    out[key] = await c.getAddress();
    console.log("deployed", name, out[key]);
  }
  fs.writeFileSync(path.join(__dirname, "..", "deployment_all.json"), JSON.stringify(out, null, 2));
  console.log("DEPLOY_OK");
}
main().catch(e => { console.error(e); process.exit(1); });
