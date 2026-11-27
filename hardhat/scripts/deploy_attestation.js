const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
    const [deployer] = await hre.ethers.getSigners();
    
    // Deploy AttestationVerifier
    const Factory = await hre.ethers.getContractFactory("AttestationVerifier");
    const contract = await Factory.deploy();
    await contract.waitForDeployment();
    
    const addr = await contract.getAddress();
    console.log("AttestationVerifier deployed to:", addr);
    
    // Add deployer as trusted verifier
    const tx = await contract.addVerifier(deployer.address);
    await tx.wait();
    console.log("Deployer added as trusted verifier:", deployer.address);
    
    // Update deployment_all.json
    const dpPath = path.join(__dirname, "..", "deployment_all.json");
    let dp = {};
    if (fs.existsSync(dpPath)) {
        dp = JSON.parse(fs.readFileSync(dpPath, "utf8"));
    }
    dp.attestationVerifier = addr;
    fs.writeFileSync(dpPath, JSON.stringify(dp, null, 2));
    console.log("✅ deployment_all.json updated");
}

main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});
