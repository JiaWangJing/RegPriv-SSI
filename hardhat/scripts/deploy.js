const hre = require("hardhat");
const fs = require("fs");

async function main() {
  const [deployer] = await hre.ethers.getSigners();
  console.log("🚀 Deploying with:", deployer.address);
  
  // 部署验证器
  const Verifier = await hre.ethers.getContractFactory("PlonkVerifier");
  const verifier = await Verifier.deploy();
  await verifier.waitForDeployment();
  console.log("   ✅ PlonkVerifier:", await verifier.getAddress());
  
  // 部署注册表
  const Registry = await hre.ethers.getContractFactory("VCRegistry");
  const registry = await Registry.deploy(
    await verifier.getAddress(),
    hre.ethers.encodeBytes32String("INITIAL_ROOT")
  );
  await registry.waitForDeployment();
  console.log("   ✅ VCRegistry:", await registry.getAddress());
  
  // 保存结果
  const result = {
    network: "localhost",
    verifier: await verifier.getAddress(),
    registry: await registry.getAddress()
  };
  fs.writeFileSync("deployment.json", JSON.stringify(result, null, 2));
  console.log("📦 已保存: deployment.json");
}

main().catch(console.error);
