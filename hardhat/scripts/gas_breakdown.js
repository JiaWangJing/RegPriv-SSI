const hre = require("hardhat");

async function main() {
    const [owner] = await hre.ethers.getSigners();
    
    // 加载合约
    const dp = require("../deployment_all.json");
    const Verifier = await hre.ethers.getContractAt("PlonkVerifier", dp.plonkVerifier);
    const Registry = await hre.ethers.getContractAt("VCRegistry", dp.registry);
    
    // 读取最新的 proof 和 public inputs
    const fs = require("fs");
    const path = require("path");
    const circuitDir = path.join(__dirname, "../../circuits/age_proof_plonk");
    
    const pubRaw = JSON.parse(fs.readFileSync(path.join(circuitDir, "public.json")));
    const pubArr = pubRaw.slice(0, 5).map(x => BigInt(x));
    
    const pfRaw = JSON.parse(fs.readFileSync(path.join(circuitDir, "proof.json")));
    let pf = [];
    function ext(o) {
        if (typeof o === 'string' && o.startsWith('0x')) pf.push(BigInt(o));
        else if (Array.isArray(o)) o.forEach(ext);
        else if (typeof o === 'object') Object.values(o).forEach(ext);
    }
    ext(pfRaw);
    while (pf.length < 24) pf.push(0n);
    pf = pf.slice(0, 24);
    
    console.log("============================================");
    console.log("📊 GAS BREAKDOWN ANALYSIS");
    console.log("============================================");
    
    // 1. 纯 ZKP 验证 Gas (仅调用 PlonkVerifier.verifyProof)
    try {
        const pureZkpGas = await Verifier.verifyProof.estimateGas(pf, pubArr);
        console.log(`✅ Pure ZKP Verify Gas: ${pureZkpGas.toString()}`);
    } catch(e) {
        console.log(`❌ Pure ZKP Verify failed: ${e.message}`);
    }
    
    // 2. E2E verifyVC Gas (包含累加器检查+发行者校验+ZKP+审计日志)
    try {
        // 注意：这里需要构造完整的 verifyVC 参数
        // 请根据您的 VCRegistry.verifyVC 实际签名调整参数
        // 以下为示例，请替换为真实参数
        const vcHash = "0x" + "11".repeat(32);
        const e2eGas = await Registry.verifyVC.estimateGas(vcHash, pf, pubArr);
        console.log(`✅ E2E verifyVC Total Gas: ${e2eGas.toString()}`);
        console.log(`   Non-ZKP Overhead: ${(e2eGas - pureZkpGas).toString()} Gas`);
    } catch(e) {
        console.log(`⚠️  E2E verifyVC estimate failed (expected if params mismatch)`);
        console.log(`   Error: ${e.message.split('\n')[0]}`);
    }
    
    console.log("============================================");
}

main().catch(console.error);
