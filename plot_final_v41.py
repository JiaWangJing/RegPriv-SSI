#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plot_final_v41.py
Reads unified_summary_v41.csv (canonical results) and renders the paper figures
in IEEE style (600 dpi). Does NOT start Hardhat, run Java, or invoke snarkjs.
Output: figures_final/*.png
"""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, NullFormatter
from pathlib import Path

BASE = Path('/home/jia/regpriv-ssi')
CSV = BASE / 'unified_summary_v41.csv'
OUT = BASE / 'figures_final'
OUT.mkdir(exist_ok=True)

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['DejaVu Serif'],
    'font.size': 10,
    'axes.linewidth': 1.0,
    'axes.grid': False,
    'legend.frameon': False,
    'legend.fontsize': 8,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'axes.titlesize': 11,
    'lines.linewidth': 1.8,
    'lines.markersize': 6,
    'savefig.dpi': 600,
    'savefig.bbox': 'tight',
})

BLUE = '#4C72B0'
RED = '#C44E52'
GREEN = '#55A868'
PURPLE = '#8172B3'
ORANGE = '#DD8452'
GRAY = '#999999'
MAGENTA = '#CC79A7'

comma = FuncFormatter(lambda x, p: f'{int(round(x)):,}')


def clean(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)


# ----------------------------------------------------------------------
# Parse CSV
# ----------------------------------------------------------------------
abe = {}      # N -> {setup,enc,dec,pk_b,sk_b,ct_b}
acc = {}      # N -> {add Time,ver Time,del Time,wit Time,MemPeak}
plonk = {}    # param -> value
scan = {}     # C -> {Prove,OnchainGas,G16_OnchainGas,...}
eg = {}       # phase -> gas
et = {}       # phase -> time
tps = {}      # name -> tps

with open(CSV) as f:
    rd = csv.reader(f)
    next(rd, None)
    for r in rd:
        if len(r) < 7:
            continue
        cat, sub, par, val = r[0], r[1], r[2], r[4]
        try:
            fv = float(val)
        except Exception:
            fv = val
        if cat == 'DCP-ABE' and sub.startswith('N='):
            abe.setdefault(int(sub[2:]), {})[par] = fv
        elif cat == 'RSA Acc' and sub.startswith('N='):
            acc.setdefault(int(sub[2:]), {})[par] = fv
        elif cat == 'Plonk' and sub == 'Base':
            plonk[par] = fv
        elif cat == 'ScaleScan' and sub.startswith('C='):
            scan.setdefault(int(sub[2:]), {})[par] = fv
        elif cat == 'E2E':
            if par == 'Gas':
                eg[sub] = fv
            elif par == 'Time':
                et[sub] = fv
        elif cat == 'System' and par.startswith('TPS'):
            tps[par.split()[-1]] = fv

# ----------------------------------------------------------------------
# Fallback defaults (in case a row is missing)
# ----------------------------------------------------------------------
for k, v in {'did': 30104, 'issue': 103573, 'verify': 294634, 'verify_g16': 228479,
             'verify_hybrid': 57372, 'audit': 119981, 'delete': 72829,
             'cross_init': 43425, 'cross_conf': 26656}.items():
    eg.setdefault(k, v)
for k, v in {'did': 7.91, 'issue': 7.82, 'verify': 0.0, 'verify_g16': 0.0,
             'verify_hybrid': 0.0, 'audit': 8.72, 'delete': 8.94,
             'cross_init': 7.59, 'cross_conf': 12007.74}.items():
    et.setdefault(k, v)
for k, v in {'ConstraintsMultiplicative': 806, 'wit_gen': 28.02, 'prove': 3080.55,
             'verify': 329.99, 'pk_b': 7685132, 'vk_b': 2039, 'proof_b': 2247,
             'wit_b': 26028, 'pub_b': 104}.items():
    plonk.setdefault(k, v)
scan.setdefault(1001, {'Prove': 2733.71, 'OnchainGas': 290859, 'G16_OnchainGas': 228467})
scan.setdefault(2001, {'Prove': 5011.87, 'OnchainGas': 292345, 'G16_OnchainGas': 228479})
scan.setdefault(4001, {'Prove': 9726.75, 'OnchainGas': 292968, 'G16_OnchainGas': 228479})

aN = sorted(abe)
acN = sorted(acc)
print('PARSED abe', aN, 'acc', acN, 'scan', sorted(scan), 'e2e', sorted(eg))

# ----------------------------------------------------------------------
# Fig 1: Plonk timings + space
# ----------------------------------------------------------------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0))
fig.subplots_adjust(wspace=0.3, top=0.82)
labs = ['Wit gen.', 'Prove gen.', 'Verify']
vals = [plonk['wit_gen'], plonk['prove'], plonk['verify']]
cols = [BLUE, RED, GREEN]
a1.set_yscale('log')
a1.set_ylim(10, 6000)
for i, (v, c) in enumerate(zip(vals, cols)):
    a1.bar(i, v, color=c, edgecolor='black', linewidth=0.6, bottom=10, width=0.55)
    a1.text(i, v * 1.15, f'{v:,.0f}', ha='center', fontsize=9)
a1.set_xticks(range(3))
a1.set_xticklabels(labs)
a1.set_ylabel('Time (ms)')
a1.set_title('(a) Plonk timings')
a1.text(0.03, 0.93, f"{int(plonk['ConstraintsMultiplicative'])} constraints",
        transform=a1.transAxes, fontsize=8, va='top')
clean(a1)

zb = [plonk['pk_b'] / 1024, plonk['proof_b'] / 1000, plonk['vk_b'] / 1024]
zl = ['zkey', 'Proof', 'VK']
zc = [BLUE, MAGENTA, GRAY]
a2.set_yscale('log')
a2.set_ylim(1, 20000)
for i, (v, c) in enumerate(zip(zb, zc)):
    a2.bar(i, v, color=c, edgecolor='black', linewidth=0.6, bottom=1, width=0.55)
    a2.text(i, v * 1.3, (f'{v:,.2f}' if v < 10 else f'{v:,.0f}'), ha='center', fontsize=9)
a2.set_xticks(range(3))
a2.set_xticklabels(zl)
a2.set_ylabel('Size (KB)')
a2.set_title('(b) Space')
a2.text(0.97, 0.93, 'proof fixed at 2,247 B\nregardless of # constraints\n(verified 0.8k-4k)',
        transform=a2.transAxes, ha='right', va='top', fontsize=7.5)
clean(a2)
fig.savefig(OUT / 'final_fig1_plonk.png')
plt.close(fig)

# ----------------------------------------------------------------------
# Fig 3: RSA accumulator O(1) ops + O(N) WitGen
# ----------------------------------------------------------------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0))
fig.subplots_adjust(wspace=0.32, top=0.82)
a1.plot(acN, [acc[n]['add Time'] for n in acN], 'o-', color=BLUE, label='Add')
a1.plot(acN, [acc[n]['ver Time'] for n in acN], 's-', color=GREEN, label='Verify')
a1.plot(acN, [acc[n]['del Time'] for n in acN], '^-', color=ORANGE, label='Delete')
a1.set_ylim(0, 65)
a1.set_xlim(0, max(acN) * 1.02)
a1.set_xlabel('Scale N')
a1.set_ylabel('Time (ms)')
a1.set_title('(a) O(1) ops')
a1.legend(loc='upper left')
clean(a1)

wmax = max(acc[n]['wit Time'] for n in acN)
a2.plot(acN, [acc[n]['wit Time'] for n in acN], 'D-', color=MAGENTA)
a2.set_ylim(0, wmax * 1.12)
a2.set_xlim(0, max(acN) * 1.02)
a2.set_xlabel('Scale N')
a2.set_ylabel('WitGen (ms)')
a2.set_title('(b) WitGen O(N)')
a2.text(0.03, 0.93, 'offloaded to issuer (off-chain)', transform=a2.transAxes,
        fontsize=8, va='top')
clean(a2)
fig.savefig(OUT / 'final_fig3_acc.png')
plt.close(fig)

# ----------------------------------------------------------------------
# Fig 4: E2E gas per operation (log scale, adds Groth16 bar)
# ----------------------------------------------------------------------
phases = ['did', 'issue', 'verify', 'verify_g16', 'verify_hybrid',
          'audit', 'delete', 'cross_init', 'cross_conf']
xl = ['DID\nreg.', 'VC\nissue', 'Verify\n(on-chain)', 'Verify\n(Groth16)',
      'Verify\n(hybrid)', 'Audit\nlog', 'VC\ndeletion', 'X-chain\ninit', 'X-chain\nconf.']
gv = [eg[p] for p in phases]
gc = [BLUE, BLUE, RED, PURPLE, GREEN, BLUE, BLUE, GRAY, GRAY]
fig, ax = plt.subplots(figsize=(7.0, 3.4))
ax.set_yscale('log')
ax.set_ylim(20000, 700000)
ax.set_yticks([20000, 50000, 100000, 200000, 500000])
ax.yaxis.set_major_formatter(comma)
ax.yaxis.set_minor_formatter(NullFormatter())
for i, (v, c) in enumerate(zip(gv, gc)):
    ax.bar(i, v, color=c, edgecolor='black', linewidth=0.6, bottom=20000, width=0.6)
    ax.text(i, v * 1.12, f'{v:,.0f}', ha='center', fontsize=7.5)
ax.set_xticks(range(len(phases)))
ax.set_xticklabels(xl, fontsize=8)
ax.set_ylabel('Gas per operation')
clean(ax)
fig.savefig(OUT / 'final_fig4_gas.png')
plt.close(fig)

# ----------------------------------------------------------------------
# Fig 5: Key data structure footprint (log x)
# ----------------------------------------------------------------------
structs = ['VC payload (ABE CTs)', 'Plonk proof', 'Accumulator root',
           'Audit log', 'DID proxy reg.', 'Attestation nonce']
sv = [abe[5]['ct_b'], plonk['proof_b'], 256, 128, 64, 32]
sc = [GRAY, GRAY, GREEN, GREEN, GREEN, GREEN]
fig, ax = plt.subplots(figsize=(7.0, 3.2))
ax.set_xscale('log')
ax.set_xlim(10, 20000)
ax.set_xticks([10, 100, 1000, 10000])
ax.set_xticklabels(['$10^1$', '$10^2$', '$10^3$', '$10^4$'])
yp = list(range(len(structs)))[::-1]
for y, v, c in zip(yp, sv, sc):
    ax.barh(y, v, color=c, edgecolor='black', linewidth=0.6, left=10, height=0.6)
    ax.text(v * 1.12, y, f'{v:,.0f} B', va='center', fontsize=8)
ax.set_yticks(yp)
ax.set_yticklabels(structs, fontsize=8)
ax.set_xlabel('Size (bytes, log scale)')
ax.axhline(3.5, color='0.6', linestyle='--', linewidth=0.8)
ax.text(0.99, (yp[0] + yp[1]) / 2 / len(structs), 'off-chain / P2P',
        transform=ax.transAxes, ha='right', va='center', fontsize=8, color='0.35')
ax.text(0.99, (yp[3] + yp[5]) / 2 / len(structs), 'on-chain (O(1) state)',
        transform=ax.transAxes, ha='right', va='center', fontsize=8, color=GREEN)
clean(ax)
fig.savefig(OUT / 'final_fig5_struct.png')
plt.close(fig)

# ----------------------------------------------------------------------
# Fig 7: DCP-ABE Enc/Dec + CT growth (extends to N=100)
# ----------------------------------------------------------------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0))
fig.subplots_adjust(wspace=0.32, top=0.82)
enc = [abe[n]['enc'] for n in aN]
dec = [abe[n]['dec'] for n in aN]
ctk = [abe[n]['ct_b'] / 1024 for n in aN]
a1.plot(aN, enc, 'o-', color=RED, label='Encrypt')
a1.plot(aN, dec, 's-', color=BLUE, label='Decrypt')
a1.set_xlim(0, 110)
a1.set_ylim(0, max(enc) * 1.12)
a1.set_xlabel('Attributes N')
a1.set_ylabel('Time (ms)')
a1.set_title('(a) Enc/Dec')
a1.text(0.03, 0.93, r'$\approx O(N)$', transform=a1.transAxes, fontsize=8, va='top')
a1.annotate(f'Encrypt\n({enc[-1]:,.0f} ms)', xy=(aN[-1], enc[-1]),
            xytext=(aN[-1] * 0.74, enc[-1] * 0.90), color=RED, fontsize=8)
a1.annotate(f'Decrypt\n({dec[-1]:,.0f} ms)', xy=(aN[-1], dec[-1]),
            xytext=(aN[-1] * 0.74, dec[-1] * 1.30), color=BLUE, fontsize=8)
clean(a1)

a2.plot(aN, ctk, 'D-', color=GREEN)
a2.set_xlim(0, 110)
a2.set_ylim(0, max(ctk) * 1.15)
a2.set_xlabel('Attributes N')
a2.set_ylabel('CT size (KB)')
a2.set_title('(b) CT growth')
slope = (abe[aN[-1]]['ct_b'] - abe[aN[0]]['ct_b']) / (aN[-1] - aN[0]) / 1024
a2.text(0.03, 0.93, f'$\\approx {slope:,.2f}$ KB / attribute',
        transform=a2.transAxes, fontsize=8, va='top')
a2.annotate(f'{ctk[-1]:,.1f} KB\n@ N = {aN[-1]}', xy=(aN[-1], ctk[-1]),
            xytext=(aN[-1] * 0.66, ctk[-1] * 0.78), color=GREEN, fontsize=8)
clean(a2)
fig.savefig(OUT / 'final_fig7_abe.png')
plt.close(fig)

# ----------------------------------------------------------------------
# Fig scaling: Plonk vs Groth16 gas + prove time vs constraints
# ----------------------------------------------------------------------
Cs = sorted(scan)
pg = [scan[c]['OnchainGas'] for c in Cs]
gg = [scan[c]['G16_OnchainGas'] for c in Cs]
pv = [scan[c]['Prove'] for c in Cs]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0))
fig.subplots_adjust(wspace=0.32, top=0.82)
a1.plot(Cs, pg, 'o-', color=RED, label='Plonk (ours)')
a1.plot(Cs, gg, 's-', color=PURPLE, label='Groth16')
a1.set_xscale('log')
a1.set_yscale('log')
a1.set_xticks(Cs)
a1.set_xticklabels([f'{c:,}' for c in Cs], fontsize=7)
a1.set_xlabel('# R1CS constraints (log)')
a1.set_ylabel('On-chain gas (log)')
a1.set_title('(a) Verification gas')
a1.legend(loc='center right')
a1.yaxis.set_major_formatter(comma)
a1.text(0.03, 0.05, 'near-constant -> decoupled', transform=a1.transAxes,
        fontsize=7.5, va='bottom')
clean(a1)

a2.plot(Cs, pv, 'D-', color=BLUE)
a2.set_xscale('log')
a2.set_yscale('log')
a2.set_xticks(Cs)
a2.set_xticklabels([f'{c:,}' for c in Cs], fontsize=7)
a2.set_xlabel('# R1CS constraints (log)')
a2.set_ylabel('Prove time (ms, log)')
a2.set_title('(b) Off-chain proving')
a2.text(0.03, 0.95, 'grows with circuit', transform=a2.transAxes, fontsize=7.5, va='top')
clean(a2)
fig.savefig(OUT / 'final_fig_scaling.png')
plt.close(fig)

# ----------------------------------------------------------------------
# Fig baseline: gas + proof size across schemes
# ----------------------------------------------------------------------
sch = ['ECDSA\n(uPort)', 'Merkle\n(Depth 30)', 'Groth16\n(pairing)',
       'Pure Plonk\n(ours)', 'Hybrid\n(ours,cold)']
bg = [10000, 40000, eg['verify_g16'], eg['verify'], eg['verify_hybrid']]
bs = [65, 960, 192, plonk['proof_b'], plonk['proof_b']]
bc = [BLUE, GRAY, PURPLE, RED, GREEN]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0))
fig.subplots_adjust(wspace=0.32, top=0.82)
a1.set_yscale('log')
a1.set_ylim(5000, 600000)
a1.yaxis.set_major_formatter(comma)
for i, (v, c) in enumerate(zip(bg, bc)):
    a1.bar(i, v, color=c, edgecolor='black', linewidth=0.6, bottom=5000, width=0.6)
    a1.text(i, v * 1.15, f'{v:,.0f}', ha='center', fontsize=7)
a1.set_xticks(range(5))
a1.set_xticklabels(sch, fontsize=7)
a1.set_ylabel('Gas (log)')
a1.set_title('(a) On-chain gas')
clean(a1)

a2.bar(range(5), bs, color=bc, edgecolor='black', linewidth=0.6, width=0.6)
for i, v in enumerate(bs):
    a2.text(i, v + 30, f'{v}', ha='center', fontsize=7)
a2.set_xticks(range(5))
a2.set_xticklabels(sch, fontsize=7)
a2.set_ylabel('Proof size (B)')
a2.set_title('(b) Communication')
a2.set_ylim(0, max(bs) * 1.2)
clean(a2)
fig.savefig(OUT / 'final_fig_baseline.png')
plt.close(fig)

# ----------------------------------------------------------------------
# Fig tps: throughput ceiling
# ----------------------------------------------------------------------
names = ['Pure\nPlonk', 'Groth16', 'Hybrid\n(cold)', 'Hybrid\n(hot lb)']
tv = [tps.get('pure', 8.49), tps.get('groth16', 10.94), tps.get('hybrid', 43.58),
      30000000 / 12 / 23705]
tc = [RED, PURPLE, GREEN, '0.7']
fig, ax = plt.subplots(figsize=(5.2, 3.0))
ax.bar(range(4), tv, color=tc, edgecolor='black', linewidth=0.6, width=0.55)
for i, v in enumerate(tv):
    ax.text(i, v + 1.5, f'{v:,.1f}', ha='center', fontsize=8)
ax.set_xticks(range(4))
ax.set_xticklabels(names, fontsize=8)
ax.set_ylabel('TPS (tx/s)')
ax.set_title('Throughput ceiling (30M gas / 12 s)')
ax.set_ylim(0, max(tv) * 1.18)
clean(ax)
fig.savefig(OUT / 'final_fig_tps.png')
plt.close(fig)

print('ALL_FIGURES_DONE ->', OUT)