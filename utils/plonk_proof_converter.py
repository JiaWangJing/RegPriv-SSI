#!/usr/bin/env python3
import json

def pack_plonk_proof(proof_path: str) -> bytes:
    with open(proof_path, 'r') as f:
        p = json.load(f)
    
    elements = []
    # 1. 多项式承诺: W_C, W_z, W_zw (各 2 个域元素)
    for key in ['W_C', 'W_z', 'W_zw']:
        if key in p:
            val = p[key]
            if isinstance(val, list):
                elements.extend([int(v, 16) if isinstance(v, str) else int(v) for v in val[:2]])
            elif isinstance(val, dict):
                elements.append(int(val.get('x', 0), 16) if isinstance(val.get('x'), str) else int(val.get('x', 0)))
                elements.append(int(val.get('y', 0), 16) if isinstance(val.get('y'), str) else int(val.get('y', 0)))
    
    # 2. 求值: a, b, c, z, zw (5 个域元素)
    if 'evaluations' in p:
        for key in ['a', 'b', 'c', 'z', 'zw']:
            if key in p['evaluations']:
                val = p['evaluations'][key]
                elements.append(int(val, 16) if isinstance(val, str) else int(val))
    
    # 3. 打包为 32 字节大端序 (取前 11 个元素 = 352 bytes)
    return b''.join([e.to_bytes(32, byteorder='big') for e in elements[:11]])

def public_signals_to_array(public_path: str) -> list[int]:
    with open(public_path, 'r') as f:
        return [int(s, 16) if isinstance(s, str) else int(s) for s in json.load(f)]
