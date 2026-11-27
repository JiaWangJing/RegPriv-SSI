const circomlibjs = require("circomlibjs");

async function main() {
    console.log("🔹 初始化 Poseidon (circomlibjs@0.0.8 异步工厂模式)...");
    
    // circomlibjs@0.0.8 中 poseidon 是异步工厂函数
    let poseidonInstance;
    if (typeof circomlibjs.poseidon === 'function') {
        // 尝试作为异步工厂调用
        try {
            poseidonInstance = await circomlibjs.poseidon();
        } catch (e) {
            // 如果 await 失败，可能是同步导出的对象
            poseidonInstance = circomlibjs.poseidon;
        }
    } else {
        poseidonInstance = circomlibjs.poseidon;
    }

    // 兼容两种可能的 API 形态
    const hashFn = (typeof poseidonInstance.hash === 'function') 
        ? poseidonInstance.hash.bind(poseidonInstance)
        : (typeof poseidonInstance === 'function' ? poseidonInstance : null);

    if (!hashFn) {
        throw new Error(`无法找到可用的 Poseidon hash 函数。实例类型: ${typeof poseidonInstance}, keys: ${Object.keys(poseidonInstance || {}).join(',')}`);
    }

    const x = BigInt(25);
    const r1 = BigInt("1234567890123456789012345678901234567890");
    const r2 = BigInt("9876543210987654321098765432109876543210");

    console.log("🔹 计算 Poseidon 承诺 C = H(x, r1, r2)...");
    // poseidon.hash 接受 BigInt 数组，返回 BigInt
    const C = hashFn([x, r1, r2]);
    
    // 兼容异步返回
    const commitment = (C instanceof Promise) ? await C : C;

    console.log(`✅ C: ${commitment.toString()}`);

    const input = {
        "x": x.toString(),
        "r1": r1.toString(),
        "r2": r2.toString(),
        "C": commitment.toString(),
        "threshold": "18"
    };

    require("fs").writeFileSync("input.json", JSON.stringify(input, null, 2));
    console.log("💾 input.json 已更新为 Poseidon 承诺数据");
}

main().catch(err => {
    console.error("❌ 错误:", err.message);
    process.exit(1);
});
