const { babyjub } = require("circomlibjs");

function main() {
    console.log("🔹 使用 circomlibjs@0.0.8 原生 BabyJubJub 基点...");
    const F = babyjub.F;
    const G = babyjub.Generator;
    const H = babyjub.Base8;

    const x = BigInt(25);
    const r1 = BigInt("1234567890123456789012345678901234567890");
    const r2 = BigInt("9876543210987654321098765432109876543210");

    // 🔑 计算所有中间值，供电路内 BabyCheck 验证
    const Gx = babyjub.mulPointEscalar(G, x);
    const Hr1 = babyjub.mulPointEscalar(H, r1);
    const C1 = babyjub.addPoint(Gx, Hr1);

    const Hr2 = babyjub.mulPointEscalar(H, r2);
    const C2 = babyjub.addPoint(Gx, Hr2);

    const toStr = (p) => [F.toObject(p[0]).toString(), F.toObject(p[1]).toString()];

    const input = {
        "x": x.toString(),
        "r1": r1.toString(),
        "r2": r2.toString(),
        // 公开输入：最终承诺
        "C1": toStr(C1),
        "C2": toStr(C2),
        // 私有输入：中间值（用于电路内 BabyCheck 验证标量乘正确性）
        "Gx": toStr(Gx),
        "Hr1": toStr(Hr1),
        "Hr2": toStr(Hr2),
        "threshold": "18"
    };

    require("fs").writeFileSync("input.json", JSON.stringify(input, null, 2));
    console.log(`✅ C1: [${input.C1[0]}, ${input.C1[1]}]`);
    console.log(`✅ C2: [${input.C2[0]}, ${input.C2[1]}]`);
    console.log("💾 input.json 已更新（含中间验证值）");
}
try { main(); } catch(e) { console.error("❌", e.message); process.exit(1); }
