# test_vc_revocation.py
from accumulator import Accumulator, RSA_2048

def main():
    print("🔑 Initializing RSA Accumulator (using fixed RSA-2048 modulus)...")
    acc = Accumulator(RSA_2048)

    # ✅ 使用 bytes
    print("➕ Adding VC_001...")
    acc.add(b"VC_001")
    print("➕ Adding VC_002...")
    acc.add(b"VC_002")

    # 生成 witness
    wit_001 = acc.MemWitCreate(b"VC_001")
    wit_002 = acc.MemWitCreate(b"VC_002")

    # 验证
    print("✅ VC_001 valid:", acc.VerMem(b"VC_001", wit_001))
    print("✅ VC_002 valid:", acc.VerMem(b"VC_002", wit_002))

    # 撤销 VC_001
    from accumulator import MembershipProof
    proof_001 = MembershipProof(item=b"VC_001", witness=wit_001)
    acc.DelWMem(proof_001)

    print("❌ VC_001 after revoke:", acc.VerMem(b"VC_001", wit_001))
    print("✅ VC_002 after revoke:", acc.VerMem(b"VC_002", wit_002))

    # 输出用于 Solidity
    prime_002 = acc.as_prime(b"VC_002")
    print("\n--- For Solidity ---")
    print("N:", hex(RSA_2048))
    print("A:", hex(acc.value.value))
    print("Element:", hex(prime_002))
    print("Witness:", hex(wit_002.value))

if __name__ == "__main__":
    main()
