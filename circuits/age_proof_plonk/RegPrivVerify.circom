pragma circom 2.1.5;

include "node_modules/circomlib/circuits/babyjub.circom";
include "node_modules/circomlib/circuits/comparators.circom";

// ==========================================================
// RegPriv-SSI 核心验证电路 (BabyAdd 验证版)
// 兼容 circomlib@2.0.5 (无 BabyScalarMul 模板)
// 修复: BabyAdd 输出信号为 xout/yout 而非 out[2]
// ==========================================================
template RegPrivVerify() {
    // === 私有输入 (Witness) ===
    signal input x;
    signal input r1;
    signal input r2;
    signal input Gx[2];      // JS端计算的 G^x
    signal input Hr1[2];     // JS端计算的 H^r1
    signal input Hr2[2];     // JS端计算的 H^r2

    // === 公开输入 (Public Inputs) ===
    signal input C1[2];      // 承诺1: C1 = G^x + H^r1
    signal input C2[2];      // 承诺2: C2 = G^x + H^r2
    signal input threshold;

    // === 约束 1: 验证 C1 = Gx + Hr1 ===
    component add1 = BabyAdd();
    add1.x1 <== Gx[0];
    add1.y1 <== Gx[1];
    add1.x2 <== Hr1[0];
    add1.y2 <== Hr1[1];
    add1.xout === C1[0];
    add1.yout === C1[1];

    // === 约束 2: 验证 C2 = Gx + Hr2 ===
    component add2 = BabyAdd();
    add2.x1 <== Gx[0];
    add2.y1 <== Gx[1];
    add2.x2 <== Hr2[0];
    add2.y2 <== Hr2[1];
    add2.xout === C2[0];
    add2.yout === C2[1];

    // === 约束 3: 业务逻辑 ===
    component ageCheck = GreaterEqThan(8);
    ageCheck.in[0] <== x;
    ageCheck.in[1] <== threshold;

    signal output valid;
    valid <== ageCheck.out;
}

component main {public [C1, C2, threshold]} = RegPrivVerify();
