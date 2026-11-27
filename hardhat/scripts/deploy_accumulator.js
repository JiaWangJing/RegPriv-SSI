const hre = require("hardhat");

async function main() {
    const Factory = await hre.ethers.getContractFactory("RegPrivAccumulator");
    
    // 初始累加器值: 必须是 bytes 类型 (这里用 32 bytes 的 hex 字符串表示)
    const initialAcc = "0x" + "94".repeat(32); 
    
    console.log("🔹 Deploying RegPrivAccumulator...");
    const acc = await Factory.deploy(initialAcc);
    
    if (acc.waitForDeployment) await acc.waitForDeployment();
    else await acc.deployed();
    
    const addr = acc.getAddress ? await acc.getAddress() : acc.address;
    console.log(`✅ RegPrivAccumulator deployed at: ${addr}`);
    
    const fs = require("fs");
    fs.writeFileSync("./deployment_accumulator.json", JSON.stringify({ accumulator: addr }, null, 2));
    console.log("💾 Deployment info saved to deployment_accumulator.json");
}

main().catch(e => { console.error(e); process.exitCode = 1; });
