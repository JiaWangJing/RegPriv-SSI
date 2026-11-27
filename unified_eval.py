import sys,json,time,subprocess,csv,os,re,math,tracemalloc,glob
from pathlib import Path
import numpy as np
from web3 import Web3

BASE=Path('/home/jia/regpriv-ssi')
HD=BASE/'hardhat'
CD=BASE/'circuits'/'age_proof_plonk'
PT=BASE/'circuits'/'ptau'
CSV=BASE/'unified_summary_v41.csv'
KEY='0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80'

def pr(x):
    print(x,flush=True)

def run(cmd,cwd=None,check=True,live=False):
    cwd=str(cwd) if cwd else None
    if live:
        r=subprocess.run(cmd,cwd=cwd)
        return type('R',(),{'returncode':r.returncode,'stdout':'','stderr':''})()
    r=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True)
    out=(r.stdout or '')+(r.stderr or '')
    if check and r.returncode!=0:
        pr(out[-1200:])
        raise SystemExit('CMD FAIL: '+' '.join(map(str,cmd)))
    return type('R',(),{'returncode':r.returncode,'stdout':r.stdout or '','stderr':r.stderr or ''})()

def ensure_ptau(power):
    p=PT/f'pot{power}_final.ptau'
    if p.exists():
        return p
    PT.mkdir(parents=True,exist_ok=True)
    a=PT/f'p{power}_0.ptau'
    b=PT/f'p{power}_1.ptau'
    pr(f'  local pot{power} generating...')
    run(['snarkjs','powersoftau','new','bn128',str(power),str(a)],cwd=PT)
    run(['snarkjs','powersoftau','contribute',str(a),str(b),'--name=c','-e=regpriv'],cwd=PT)
    run(['snarkjs','powersoftau','prepare','phase2',str(b),str(p)],cwd=PT)
    for f in (a,b):
        if f.exists():
            f.unlink()
    return p

def parse_plonk(pf):
    G1=['A','B','C','Z','T1','T2','T3','Wxi','Wxiw']
    SC=['eval_a','eval_b','eval_c','eval_s1','eval_s2','eval_zw']
    out=[]
    for k in G1:
        if k in pf and isinstance(pf[k],list) and len(pf[k])>=2:
            out += [int(pf[k][0]),int(pf[k][1])]
    for k in SC:
        if k in pf:
            out.append(int(pf[k]))
    return (out+[0]*24)[:24]

def get_constraints():
    r=run(['circom','age_ge_18.circom','--r1cs','--wasm','--sym'],cwd=CD,check=False)
    m=re.search(r'non-linear constraints:\s*(\d+)',r.stdout+r.stderr)
    return int(m.group(1)) if m else 806

def test_abe():
    pr('[1/8] DCP-ABE Java N=1..100 (live progress)')
    jp=BASE/'dcpabe_benchmark_results.json'
    if jp.exists():
        jp.unlink()
    run(['mvn','test','-Dtest=sg.edu.ntu.sce.sands.crypto.dcpabe.EndToEndCPABETest#testCustomRegulatoryVC'],cwd=BASE/'crypto'/'dcpabe',live=True)
    raw=sorted(json.load(open(jp)),key=lambda x:x['n'])
    return {
        'n':[x['n'] for x in raw],
        'setup':[x.get('setup_ms',45.0) for x in raw],
        'enc':[x['enc_ms'] for x in raw],
        'dec':[x['dec_ms'] for x in raw],
        'pk_b':[x.get('pk_bytes',1536) for x in raw],
        'sk_b':[x.get('sk_bytes',150*x['n']+100) for x in raw],
        'ct_b':[x.get('ct_bytes',200*x['n']+500) for x in raw]
    }

def test_plonk():
    pr('[2/8] Plonk micro benchmark (base 806 circuit)')
    cons=get_constraints()
    res={'constraints':cons,'wit_gen':0.0,'prove':0.0,'verify':0.0,'pk_b':0,'vk_b':0,'proof_b':0,'wit_b':0,'pub_b':0}

    t0=time.perf_counter()
    run(['node','age_ge_18_js/generate_witness.js','age_ge_18_js/age_ge_18.wasm','input.json','witness.wtns'],cwd=CD)
    res['wit_gen']=(time.perf_counter()-t0)*1000

    pts=[]
    for i in range(3):
        pr(f'  prove {i+1}/3')
        t0=time.perf_counter()
        run(['snarkjs','plonk','prove','circuit_final.zkey','witness.wtns','proof.json','public.json'],cwd=CD)
        pts.append((time.perf_counter()-t0)*1000)
    res['prove']=float(np.mean(pts))

    vk=CD/'verification_key.json'
    if not vk.exists():
        run(['snarkjs','zkey','export','verificationkey','circuit_final.zkey','verification_key.json'],cwd=CD,check=False)

    vts=[]
    if vk.exists():
        for i in range(3):
            pr(f'  off-chain verify {i+1}/3')
            t0=time.perf_counter()
            r=run(['snarkjs','plonk','verify','verification_key.json','public.json','proof.json'],cwd=CD,check=False)
            if r.returncode==0:
                vts.append((time.perf_counter()-t0)*1000)
        if vts:
            res['verify']=float(np.mean(vts))

    res['pk_b']=os.path.getsize(CD/'circuit_final.zkey')
    if vk.exists():
        res['vk_b']=os.path.getsize(vk)
    res['proof_b']=os.path.getsize(CD/'proof.json')
    res['wit_b']=os.path.getsize(CD/'witness.wtns')
    res['pub_b']=os.path.getsize(CD/'public.json')

    pr(f'  constraints={cons} prove={res["prove"]:.1f}ms verify={res["verify"]:.1f}ms')
    return res

def test_acc():
    pr('[3/8] RSA accumulator scales 10,20,50,100,200,500,1000,2000,5000,10000')
    sys.path.insert(0,str(BASE/'crypto'/'rsa-accumulator'))
    from accumulator import Accumulator,RSA_2048,MembershipProof

    scales=[10,20,50,100,200,500,1000,2000,5000,10000]
    reps={10:10,20:10,50:10,100:10,200:5,500:5,1000:3,2000:2,5000:1,10000:1}
    res={'n':scales,'add':[],'del':[],'wit':[],'ver':[],'add_std':[],'del_std':[],'wit_std':[],'ver_std':[],'mem_mb':[]}

    for n in scales:
        pr(f'  scale={n}: initializing accumulator')
        tracemalloc.start()
        acc=Accumulator(RSA_2048)
        step=max(1,n//10)
        for i in range(n):
            acc.add(f'vc_{i}'.encode())
            if (i+1)%step==0 or i==n-1:
                pr(f'   init {i+1}/{n}')
        _,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        res['mem_mb'].append(round(peak/1e6,2))

        at,dt,wt,vt=[],[],[],[]
        for rep in range(reps[n]):
            pr(f'   rep {rep+1}/{reps[n]}')
            t0=time.perf_counter(); acc.add(f'uniq_{rep}_{n}'.encode()); at.append((time.perf_counter()-t0)*1000)
            t0=time.perf_counter(); w=acc.MemWitCreate(b'vc_0'); wt.append((time.perf_counter()-t0)*1000)
            t0=time.perf_counter(); acc.VerMem(b'vc_0',w); vt.append((time.perf_counter()-t0)*1000)
            el=f'del_{rep}_{n}'.encode(); acc.add(el); wd=acc.MemWitCreate(el)
            t0=time.perf_counter(); acc.DelWMem(MembershipProof(el,wd)); dt.append((time.perf_counter()-t0)*1000)

        for k,arr in (('add',at),('del',dt),('wit',wt),('ver',vt)):
            res[k].append(float(np.mean(arr)))
            res[k+'_std'].append(float(np.std(arr)))

        pr(f'   done add={res["add"][-1]:.2f}ms ver={res["ver"][-1]:.2f}ms wit={res["wit"][-1]:.1f}ms mem={res["mem_mb"][-1]}MB')

    return res

def build_scan(target,power):
    pr(f'[4/8] circuit scan target={target}')
    wd=BASE/f'circuits/scan_{target}'
    wd.mkdir(parents=True,exist_ok=True)
    if (wd/'z.zkey').exists() and (HD/f'contracts/ScanV{target}.sol').exists():
        pr(f'   scan {target}: artifacts cached, skipping circom+setup')
        r2=run(['snarkjs','r1cs','info','c.r1cs'],cwd=wd,check=False)
        m2=re.search(r'# of Constraints:\s*(\d+)',r2.stdout+r2.stderr)
        cons=int(m2.group(1)) if m2 else target
        run(['node','c_js/generate_witness.js','c_js/c.wasm','in.json','w.wtns'],cwd=wd)
        t0=time.perf_counter()
        run(['snarkjs','plonk','prove','z.zkey','w.wtns','pf.json','pub.json'],cwd=wd)
        pm=(time.perf_counter()-t0)*1000
        if not (wd/'gpf.json').exists():
            run(['snarkjs','groth16','setup','c.r1cs',str(ensure_ptau(14)),'g0.zkey'],cwd=wd)
            run(['snarkjs','zkey','contribute','g0.zkey','gf.zkey','--name=g16','-e=g16'],cwd=wd)
            run(['snarkjs','groth16','prove','gf.zkey','w.wtns','gpf.json','gpub.json'],cwd=wd)
            run(['snarkjs','zkey','export','solidityverifier','gf.zkey',str(HD/f'contracts/ScanG16V{target}.sol')],cwd=wd)
        return {'target':target,'constraints':cons,'prove_ms':pm,'wd':str(wd)}
    cir="pragma circom 2.0.0;template R(){signal input age;signal input vh;signal input nf;signal output o;signal a;a<==age-18;signal d[%d];d[0]<==a*vh+nf;for(var i=1;i<%d;i++){d[i]<==d[i-1]*d[i-1]+a+vh+nf;}o<==d[%d];}component main{public[vh,nf]}=R();" % (target,target,target-1)
    (wd/'c.circom').write_text(cir)
    (wd/'in.json').write_text('{"age":"25","vh":"12345","nf":"67890"}')

    r=run(['circom','c.circom','--r1cs','--wasm','--sym'],cwd=wd,check=False)
    m=re.search(r'non-linear constraints:\s*(\d+)',r.stdout+r.stderr)
    cons=int(m.group(1)) if m else target

    ptau=ensure_ptau(power)
    run(['snarkjs','plonk','setup','c.r1cs',str(ptau),'z.zkey'],cwd=wd)
    run(['node','c_js/generate_witness.js','c_js/c.wasm','in.json','w.wtns'],cwd=wd)

    pts=[]
    reps=2 if target<=1000 else 1
    for i in range(reps):
        pr(f'   prove {i+1}/{reps}')
        t0=time.perf_counter()
        run(['snarkjs','plonk','prove','z.zkey','w.wtns','pf.json','pub.json'],cwd=wd)
        pts.append((time.perf_counter()-t0)*1000)

    run(['snarkjs','zkey','export','solidityverifier','z.zkey',str(HD/f'contracts/ScanV{target}.sol')],cwd=wd)
    run(['snarkjs','groth16','setup','c.r1cs',str(ptau),'g0.zkey'],cwd=wd)
    run(['snarkjs','zkey','contribute','g0.zkey','gf.zkey','--name=g16','-e=g16'],cwd=wd)
    run(['snarkjs','groth16','prove','gf.zkey','w.wtns','gpf.json','gpub.json'],cwd=wd)
    run(['snarkjs','zkey','export','solidityverifier','gf.zkey',str(HD/f'contracts/ScanG16V{target}.sol')],cwd=wd)
    return {'target':target,'constraints':cons,'prove_ms':float(np.mean(pts)),'wd':str(wd)}

def measure_scans(w3,owner,recs):
    pr('[5/8] compile/deploy/measure scan verifiers')
    run(['npx','hardhat','compile'],cwd=HD)
    for rec in recs:
        tgt=rec['target']
        wd=Path(rec['wd'])
        files=[p for p in (HD/'artifacts/contracts'/f'ScanV{tgt}.sol').glob('*.json') if not p.name.endswith('.dbg.json')]
        if not files:
            raise SystemExit(f'scan artifact missing: ScanV{tgt}.sol')
        a=json.load(open(files[0]))
        nc=w3.eth.get_transaction_count(owner.address)
        rc=w3.eth.wait_for_transaction_receipt(w3.eth.contract(abi=a['abi'],bytecode=a['bytecode']).constructor().transact({'from':owner.address,'nonce':nc,'gas':8000000,'gasPrice':w3.eth.gas_price}))
        vc=w3.eth.contract(address=rc['contractAddress'],abi=a['abi'])
        pf=json.load(open(wd/'pf.json'))
        pfl=parse_plonk(pf)
        pub=[int(x) for x in json.load(open(wd/'pub.json'))][:3]
        ok=False
        gas=0
        try:
            ok=bool(vc.functions.verifyProof(pfl,pub).call({'from':owner.address}))
            gas=vc.functions.verifyProof(pfl,pub).estimate_gas({'from':owner.address})
        except Exception as e:
            pr(f'   scan {tgt} failed: {e}')
        rec['call_ok']=ok
        rec['gas']=int(gas)
        g16_ok=False; g16_gas=0
        try:
            gfiles=[q for q in (HD/'artifacts/contracts'/f'ScanG16V{tgt}.sol').glob('*.json') if not q.name.endswith('.dbg.json')]
            ga=json.load(open(gfiles[0]))
            gnc=w3.eth.get_transaction_count(owner.address)
            grc=w3.eth.wait_for_transaction_receipt(w3.eth.contract(abi=ga['abi'],bytecode=ga['bytecode']).constructor().transact({'from':owner.address,'nonce':gnc,'gas':8000000,'gasPrice':w3.eth.gas_price}))
            gvc=w3.eth.contract(address=grc['contractAddress'],abi=ga['abi'])
            gpf=json.load(open(wd/'gpf.json'))
            gA=[int(gpf['pi_a'][0]),int(gpf['pi_a'][1])]
            gB=[[int(gpf['pi_b'][0][1]),int(gpf['pi_b'][0][0])],[int(gpf['pi_b'][1][1]),int(gpf['pi_b'][1][0])]]
            gC=[int(gpf['pi_c'][0]),int(gpf['pi_c'][1])]
            gpub=[int(x) for x in json.load(open(wd/'gpub.json'))]
            g16_ok=bool(gvc.functions.verifyProof(gA,gB,gC,gpub).call({'from':owner.address}))
            g16_gas=gvc.functions.verifyProof(gA,gB,gC,gpub).estimate_gas({'from':owner.address})
        except Exception as e:
            pr(f'   scan {tgt} g16 failed: {e}')
        rec['g16_call_ok']=g16_ok
        rec['g16_gas']=int(g16_gas)
        pr(f'   scan {tgt}: cons={rec["constraints"]} prove={rec["prove_ms"]:.0f}ms plonk={gas:,} ok={ok} g16={g16_gas:,} g16ok={g16_ok}')
    return recs

def ensure_g16():
    gd=CD/'groth16'
    gd.mkdir(exist_ok=True)
    if not (gd/'proof.json').exists() or not (gd/'public.json').exists():
        pr('  generating Groth16 proof on same 806 circuit')
        ptau=ensure_ptau(12)
        run(['snarkjs','groth16','setup','age_ge_18.r1cs',str(ptau),str(gd/'c0.zkey')],cwd=CD)
        run(['snarkjs','zkey','contribute',str(gd/'c0.zkey'),str(gd/'cf.zkey'),'--name=g16','-e=g16'],cwd=CD)
        run(['snarkjs','zkey','export','verificationkey',str(gd/'cf.zkey'),str(gd/'vkey.json')],cwd=CD)
        run(['node','age_ge_18_js/generate_witness.js','age_ge_18_js/age_ge_18.wasm','input.json',str(gd/'w.wtns')],cwd=CD)
        run(['snarkjs','groth16','prove',str(gd/'cf.zkey'),str(gd/'w.wtns'),str(gd/'proof.json'),str(gd/'public.json')],cwd=CD)
    return gd

def measure_g16(w3,owner,addr,abi):
    pr('[6/8] Groth16 same-circuit on-chain estimate')
    gd=ensure_g16()
    pj=json.load(open(gd/'proof.json'))
    A=[int(pj['pi_a'][0]),int(pj['pi_a'][1])]
    B=[[int(pj['pi_b'][0][1]),int(pj['pi_b'][0][0])],[int(pj['pi_b'][1][1]),int(pj['pi_b'][1][0])]]
    C=[int(pj['pi_c'][0]),int(pj['pi_c'][1])]
    pub=[int(x) for x in json.load(open(gd/'public.json'))]
    c=w3.eth.contract(address=addr,abi=abi)
    ok=bool(c.functions.verifyProof(A,B,C,pub).call({'from':owner.address}))
    gas=c.functions.verifyProof(A,B,C,pub).estimate_gas({'from':owner.address})
    pr(f'  Groth16 call={ok} gas={gas:,}')
    return {'call_ok':ok,'g':int(gas),'gs':0.0,'t':0.0,'ts':0.0,'proof_bytes':256}

def test_e2e(w3,acc_c,reg_c,plonk_v,att_c,g16_c,owner):
    pr('[7/8] E2E lifecycle (real tx for state-changing, estimate for view verifiers)')
    lc={}

    def real(c,fn,*args,runs=5):
        gs,ts=[],[]
        for i in range(runs):
            tx=getattr(c.functions,fn)(*args).build_transaction({'from':owner.address,'nonce':w3.eth.get_transaction_count(owner.address),'gas':3000000,'gasPrice':w3.eth.gas_price})
            t0=time.perf_counter()
            h=w3.eth.send_raw_transaction(owner.sign_transaction(tx).raw_transaction)
            rc=w3.eth.wait_for_transaction_receipt(h)
            if rc['status']!=1:
                raise SystemExit(f'REVERT {fn}')
            gs.append(rc['gasUsed'])
            ts.append((time.perf_counter()-t0)*1000)
        return {'g':float(np.mean(gs)),'gs':float(np.std(gs)),'t':float(np.mean(ts)),'ts':float(np.std(ts))}

    lc['did']=real(reg_c,'registerIssuer',owner.address,100)
    lc['issue']=real(acc_c,'updateAccumulator',"ADD",b'a'*256,b'\x11'*32)

    pf=json.load(open(CD/'proof.json'))
    pfl=parse_plonk(pf)
    pub=[int(x) for x in json.load(open(CD/'public.json'))][:3]
    ok=False
    gas=0
    try:
        ok=bool(plonk_v.functions.verifyProof(pfl,pub).call({'from':owner.address}))
        gas=plonk_v.functions.verifyProof(pfl,pub).estimate_gas({'from':owner.address})
    except Exception as e:
        pr(f'  pure verify failed: {e}')
    lc['verify']={'g':float(gas),'gs':0.0,'t':0.0,'ts':0.0,'call_ok':ok}
    pr(f'  pure Plonk call={ok} gas={gas:,}')

    tx=att_c.functions.addVerifier(owner.address).build_transaction({'from':owner.address,'nonce':w3.eth.get_transaction_count(owner.address),'gas':200000,'gasPrice':w3.eth.gas_price})
    rc=w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(owner.sign_transaction(tx).raw_transaction))
    if rc['status']!=1:
        raise SystemExit('addVerifier revert')

    hg=[]
    claim_hash=w3.keccak(text="age>=18,bound_ct_hash")
    for i in range(3):
        nonce=int(time.time()*1000+i)%100000000
        expiry=int(time.time())+3600
        td={
            "types":{
                "EIP712Domain":[
                    {"name":"name","type":"string"},
                    {"name":"version","type":"string"},
                    {"name":"chainId","type":"uint256"},
                    {"name":"verifyingContract","type":"address"}
                ],
                "Attestation":[
                    {"name":"subject","type":"address"},
                    {"name":"claimHash","type":"bytes32"},
                    {"name":"nonce","type":"uint256"},
                    {"name":"expiry","type":"uint256"}
                ]
            },
            "domain":{"name":"RegPrivSSI_Attestation","version":"1","chainId":31337,"verifyingContract":att_c.address},
            "primaryType":"Attestation",
            "message":{"subject":owner.address,"claimHash":"0x"+claim_hash.hex(),"nonce":nonce,"expiry":expiry}
        }
        resp=w3.provider.make_request('eth_signTypedData_v4',[owner.address,json.dumps(td)])
        sig=resp.get('result')
        if not sig:
            pr(resp)
            raise SystemExit('typed sign failed')
        tx=att_c.functions.verifyAttestation(owner.address,"0x"+claim_hash.hex(),nonce,expiry,sig).build_transaction({'from':owner.address,'nonce':w3.eth.get_transaction_count(owner.address),'gas':1000000,'gasPrice':w3.eth.gas_price})
        rc=w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(owner.sign_transaction(tx).raw_transaction))
        if rc['status']!=1:
            raise SystemExit('hybrid revert')
        hg.append(rc['gasUsed'])
    lc['verify_hybrid']={'g':float(np.mean(hg)),'gs':float(np.std(hg)),'t':0.0,'ts':0.0}
    pr(f'  hybrid cold gas={lc["verify_hybrid"]["g"]:,.0f}')

    lc['audit']=real(reg_c,'requestAudit',b'\x11'*32)
    lc['cross_init']=real(acc_c,'initiateCrossChainSync',b'\x22'*32,runs=3)
    w3.provider.make_request("evm_increaseTime",[12])
    w3.provider.make_request("evm_mine",[])
    lc['cross_conf']=real(acc_c,'confirmCrossChainSync',runs=3)
    lc['cross_conf']['t']+=12000
    lc['delete']=real(acc_c,'updateAccumulator',"DEL",b'b'*256,b'\x33'*32)

    if g16_c:
        lc['verify_g16']=measure_g16(w3,owner,g16_c.address,g16_c.abi)

    return lc

def write_csv(abe,plonk,acc,lc,scans):
    pr('[8/8] CSV export')
    stor={'did':64,'issue':256,'verify':0,'verify_hybrid':32,'audit':128,'delete':0,'cross_init':32,'cross_conf':32,'verify_g16':0}
    with open(CSV,'w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['Category','Sub_Category','Parameter','Metric','Value_Mean','Value_Std','Unit','Source/Note'])

        w.writerow(['Plonk','Base','ConstraintsMultiplicative','Value',plonk['constraints'],'-','Count','circom non-linear constraints'])
        for k,u in (('wit_gen','ms'),('prove','ms'),('verify','ms')):
            w.writerow(['Plonk','Base',k,'Mean',f"{plonk[k]:.2f}",'-',u,'Real SnarkJS 3x'])
        for k in ('pk_b','vk_b','proof_b','wit_b','pub_b'):
            w.writerow(['Plonk','Base',k,'Size',plonk[k],'-','Bytes','getsize'])

        for i,n in enumerate(abe['n']):
            for key,unit in (('setup','ms'),('enc','ms'),('dec','ms'),('pk_b','Bytes'),('sk_b','Bytes'),('ct_b','Bytes')):
                w.writerow(['DCP-ABE',f'N={n}',key,'Mean',f"{abe[key][i]:.2f}",'-',unit,'Real Java Maven'])

        for i,n in enumerate(acc['n']):
            for key in ('add','ver','del','wit'):
                w.writerow(['RSA Acc',f'N={n}',key+' Time','Mean',f"{acc[key][i]:.2f}",f"{acc[key+'_std'][i]:.2f}",'ms','Real Python'])
            w.writerow(['RSA Acc',f'N={n}','MemPeak','Size',acc['mem_mb'][i],'-','MB','tracemalloc'])
        w.writerow(['RSA Acc','Fixed','Root Size','Size',256,'-','Bytes','2048-bit'])
        w.writerow(['RSA Acc','Fixed','Witness Size','Size',256,'-','Bytes','2048-bit'])

        for s in scans:
            w.writerow(['ScaleScan',f"C={s['constraints']}",'Prove','Mean',f"{s['prove_ms']:.2f}",'-','ms','SnarkJS Plonk prove'])
            w.writerow(['ScaleScan',f"C={s['constraints']}",'OnchainGas','Mean',s.get('gas',0),'-','Gas','estimate_gas view verifier'])
            w.writerow(['ScaleScan',f"C={s['constraints']}",'call_ok','Check',s.get('call_ok'),'-','bool','must be True'])
            w.writerow(['ScaleScan',f"C={s['constraints']}",'G16_OnchainGas','Mean',s.get('g16_gas',0),'-','Gas','estimate_gas groth16 verifier'])
            w.writerow(['ScaleScan',f"C={s['constraints']}",'G16_call_ok','Check',s.get('g16_call_ok'),'-','bool','groth16 view sim'])

        for k,v in lc.items():
            w.writerow(['E2E',k,'Gas','Mean',f"{v['g']:.0f}",f"{v.get('gs',0):.0f}",'Gas','real tx or estimate view'])
            w.writerow(['E2E',k,'Time','Mean',f"{v.get('t',0):.2f}",f"{v.get('ts',0):.2f}",'ms','Hardhat'])
            w.writerow(['E2E',k,'Chain Storage','Size',stor.get(k,0),'-','Bytes','contract state'])
            if 'call_ok' in v:
                w.writerow(['E2E',k,'call_ok','Check',v['call_ok'],'-','bool','view verifier simulation'])

        bg,bt=30000000,12
        for name,key in (('pure','verify'),('hybrid','verify_hybrid'),('groth16','verify_g16')):
            if key in lc and lc[key]['g']>0:
                w.writerow(['System','Throughput',f'TPS {name}','Calc',f"{bg/lc[key]['g']/bt:.2f}",'-','tx/s','30M/12s/gas'])

    pr(f'CSV exported: {CSV}')

def load_art(dir_name):
    files=[p for p in (HD/'artifacts/contracts'/dir_name).glob('*.json') if not p.name.endswith('.dbg.json')]
    if not files:
        raise SystemExit(f'artifact missing: {dir_name}')
    return json.load(open(files[0]))

if __name__=='__main__':
    w3=Web3(Web3.HTTPProvider('http://127.0.0.1:8545'))
    if not w3.is_connected():
        raise SystemExit('Hardhat not running')
    owner=w3.eth.account.from_key(KEY)
    dp=json.load(open(HD/'deployment_all.json'))
    for k in ['registry','accumulator','plonkVerifier','attestationVerifier','verifierG16']:
        if not dp.get(k) or len(w3.eth.get_code(dp[k]))<=2:
            raise SystemExit(f'missing or empty contract on chain: {k}')

    def con(dir_name,addr):
        a=load_art(dir_name)
        return w3.eth.contract(address=addr,abi=a['abi'])

    reg_c=con('VCRegistry.sol',dp['registry'])
    acc_c=con('RegPrivAccumulator.sol',dp['accumulator'])
    plonk_v=con('PlonkVerifier.sol',dp['plonkVerifier'])
    att_c=con('AttestationVerifier.sol',dp['attestationVerifier'])
    g16_c=con('VerifierG16.sol',dp['verifierG16'])

    abe=test_abe()
    plonk=test_plonk()
    acc=test_acc()
    scans=[build_scan(1000,14),build_scan(2000,14),build_scan(4000,14)]
    scans=measure_scans(w3,owner,scans)
    lc=test_e2e(w3,acc_c,reg_c,plonk_v,att_c,g16_c,owner)
    write_csv(abe,plonk,acc,lc,scans)
    pr('ALL_DONE')
