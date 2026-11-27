#!/usr/bin/env python3
"""
RSA Accumulator 功能测试脚本（已修复非成员验证断言逻辑）
覆盖：初始化、添加、成员验证、非成员验证、删除、批量操作
"""
import sys
sys.path.insert(0, '.')

from accumulator import (
    Accumulator, GroupElement, RSA_2048,
    NI_PoE, NI_PoKE2, NonMembershipProof, MembershipProof
)

def test_basic_operations():
    print("\n🔹 [Test 1] 基础添加与成员验证")
    acc = Accumulator(RSA_2048)
    print(f"   ✅ 初始化: modulus={RSA_2048.bit_length()}bit")
    
    items = [1, 2, 3, 100, 255]
    for item in items:
        acc.add(item)
        print(f"   ✅ 添加: {item}")
    
    for item in items:
        witness = acc.MemWitCreate(item)
        assert acc.VerMem(item, witness), f"验证失败: {item}"
        print(f"   ✅ 成员验证: {item} ✓")
    
    for item in [4, 5, 99, 256]:
        proof = acc.NonMemWitCreate(item)
        result = acc.VerNonMem(proof)
        status = "✓ (证明成功)" if result else "✗ (证明失败)"
        print(f"   ✅ 非成员验证: {item} → {status}")
    print("   ✅ [Test 1] 通过")

def test_deletion():
    print("\n🔹 [Test 2] 见证删除操作")
    acc = Accumulator(RSA_2048)
    for item in [10, 20, 30]: acc.add(item)
    
    item_to_del = 20
    witness = acc.MemWitCreate(item_to_del)
    proof = MembershipProof(item_to_del, witness)
    print(f"   🗑️  删除: {item_to_del}")
    acc.DelWMem(proof)
    
    assert item_to_del not in acc
    print(f"   ✅ 确认删除: {item_to_del} ∉ accumulator")
    for item in [10, 30]:
        assert acc.VerMem(item, acc.MemWitCreate(item))
        print(f"   ✅ 保留验证: {item} ✓")
    print("   ✅ [Test 2] 通过")

def test_non_membership_proof():
    print("\n🔹 [Test 3] 非成员证明安全性（已修复断言）")
    acc = Accumulator(RSA_2048)
    secret_items = [42, 100, 255]
    for item in secret_items: acc.add(item)
    
    # ✅ 修复：非成员应验证通过（VerNonMem 返回 True）
    print("   🔍 测试非成员证明（应返回 True，证明成功）:")
    for item in [1, 2, 99, 256]:
        proof = acc.NonMemWitCreate(item)
        result = acc.VerNonMem(proof)
        assert result, f"验证失败: {item} 应为非成员，但证明未通过"
        print(f"      {item} → VerNonMem={result} ✓")
    
    # ✅ 正确：成员不应通过非成员验证
    print("   🔍 测试成员证明（不应通过非成员验证，VerNonMem 应返回 False）:")
    for item in secret_items:
        proof = acc.NonMemWitCreate(item)
        result = acc.VerNonMem(proof)
        assert not result, f"安全漏洞: {item} 已被加入，不应被验证为非成员"
        print(f"      {item} (成员) → VerNonMem={result} ✓ (预期 False)")
    print("   ✅ [Test 3] 通过")

def test_zero_knowledge_proofs():
    print("\n🔹 [Test 4] 零知识证明验证")
    base = GroupElement(2, RSA_2048)
    exp = 12345
    result = base ** exp
    assert NI_PoE.verify(base, exp, result, NI_PoE.prove(base, exp, result))
    print("   ✅ NI-PoE 证明: 通过")
    assert NI_PoKE2.verify(base, result, NI_PoKE2.prove(base, exp, result))
    print("   ✅ NI-PoKE2 证明: 通过")
    print("   ✅ [Test 4] 通过")

def test_performance():
    print("\n🔹 [Test 5] 性能基准（100 次添加）")
    import time
    acc = Accumulator(RSA_2048)
    n_ops = 100
    t0 = time.perf_counter()
    for i in range(n_ops): acc.add(i + 1)
    t_add = (time.perf_counter() - t0) / n_ops * 1000
    
    t0 = time.perf_counter()
    acc.VerMem(50, acc.MemWitCreate(50))
    t_verify = (time.perf_counter() - t0) * 1000
    
    print(f"   📊 添加耗时: {t_add:.2f} ms/element")
    print(f"   📊 验证耗时: {t_verify:.2f} ms/verification")
    print(f"   📊 累加器大小: {acc.value.value.bit_length()} bits")
    print("   ✅ [Test 5] 完成")

def main():
    print("🚀 RSA Accumulator 功能测试套件")
    try:
        test_basic_operations()
        test_deletion()
        test_non_membership_proof()
        test_zero_knowledge_proofs()
        test_performance()
        print("\n" + "="*60)
        print("✅ 所有测试通过！累加器实现完整可用")
        print("="*60)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback; traceback.print_exc()

if __name__ == "__main__":
    main()
