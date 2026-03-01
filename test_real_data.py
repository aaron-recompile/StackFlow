#!/usr/bin/env python3.11
"""
test_real_data.py  —  read-only validation script
Feeds real Chapter 6 testnet data (single-leaf Taproot script path) through
backend/taproot.py and compares every computed value against mempool.space.
Does NOT modify any existing code or files.
"""
import sys, json, urllib.request, urllib.error
sys.path.insert(0, '/Volumes/MAC_Programs/StackFlow ')

from backend.taproot import (
    parse_control_block,
    compute_leaf_hash,
    compute_merkle_root,
    compute_tweak_scalar,
    compute_tweaked_pubkey,
)

# ── Chapter 6 real data (from REAL_TX_DATA.md) ────────────────────────────────
CONTROL_BLOCK_HEX = (
    "c1"
    "50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3"
)
LEAF_SCRIPT_HEX = (
    "a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851"
)
FUNDING_TXID    = "9e193d8c5b4ff4ad7cb13d196c2ecc210d9b0ec144bb919ac4314c1240629886"
SPEND_TXID      = "68f7c8f0ab6b3c6f7eb037e36051ea3893b668c26ea6e52094ba01a7722e604f"
TAPROOT_ADDR    = "tb1p53ncq9ytax924ps66z6al3wfhy6a29w8h6xfu27xem06t98zkmvsakd43h"

SEP  = "=" * 68
sep  = "-" * 68
log  = []   # accumulate output for TEST_RESULTS.md

def out(line=""):
    print(line)
    log.append(line)

# ── helpers ───────────────────────────────────────────────────────────────────
def fetch_tx(txid):
    """Try testnet4, then testnet3.  Returns (network_name, tx_dict) or raises."""
    for net in ("testnet4", "testnet"):
        url = f"https://mempool.space/{net}/api/tx/{txid}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "StackFlow-test"})
            with urllib.request.urlopen(req, timeout=12) as r:
                data = json.loads(r.read())
                return net, data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            raise
    raise RuntimeError(f"Transaction {txid} not found on testnet4 or testnet3")

# ══════════════════════════════════════════════════════════════════════════════
out(SEP)
out("  StackFlow — backend/taproot.py  Real-Data Validation")
out("  Source: REAL_TX_DATA.md  Chapter 6 (single-leaf, 33-byte control block)")
out(SEP)
out()

# ── STEP 1: parse_control_block ───────────────────────────────────────────────
out("STEP 1  parse_control_block()")
out(f"  input : {CONTROL_BLOCK_HEX}")
cb = parse_control_block(CONTROL_BLOCK_HEX)
out(f"  version_byte : 0x{cb['version_byte']:02x}  ({cb['version_byte']} decimal)")
out(f"  leaf_version : 0x{cb['leaf_version']:02x}  (expected 0xc0 = Tapscript)")
out(f"  parity_bit   : {cb['parity_bit']}  (expected 1 — 'c1' first byte)")
out(f"  internal_key : {cb['internal_key']}")
out(f"  proof_path   : {cb['proof_path']}  (empty — single leaf, no siblings)")
lv_ok = cb['leaf_version'] == 0xc0
par_ok = cb['parity_bit'] == 1
ik_ok  = cb['internal_key'] == "50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3"
out(f"  leaf_version correct : {'✅' if lv_ok  else '❌'}  (0xc0)")
out(f"  parity_bit correct   : {'✅' if par_ok else '❌'}  (1)")
out(f"  internal_key correct : {'✅' if ik_ok  else '❌'}")
out()

# ── STEP 2: compute_leaf_hash ─────────────────────────────────────────────────
out("STEP 2  compute_leaf_hash()")
out(f"  leaf_version : 0x{cb['leaf_version']:02x}")
out(f"  script_hex   : {LEAF_SCRIPT_HEX}")
leaf_hash = compute_leaf_hash(cb['leaf_version'], LEAF_SCRIPT_HEX)
out(f"  → TapLeaf hash : {leaf_hash}")
out()

# ── STEP 3: compute_merkle_root ───────────────────────────────────────────────
out("STEP 3  compute_merkle_root()")
out(f"  leaf_hash  : {leaf_hash}")
out(f"  proof_path : []  (single leaf → root == leaf hash)")
merkle_root = compute_merkle_root(leaf_hash, cb['proof_path'])
root_eq_leaf = merkle_root == leaf_hash
out(f"  → merkle root : {merkle_root}")
out(f"  root == leaf_hash : {'✅' if root_eq_leaf else '❌'}  (expected True for single leaf)")
out()

# ── STEP 4: compute_tweak_scalar ──────────────────────────────────────────────
out("STEP 4  compute_tweak_scalar()")
out(f"  internal_key : {cb['internal_key']}")
out(f"  merkle_root  : {merkle_root}")
tweak = compute_tweak_scalar(cb['internal_key'], merkle_root)
out(f"  → t = tagged_hash('TapTweak', P || root) : {tweak}")
out()

# ── STEP 5: compute_tweaked_pubkey ────────────────────────────────────────────
out("STEP 5  compute_tweaked_pubkey()  [Q = P + t·G, secp256k1]")
out(f"  internal_key : {cb['internal_key']}")
out(f"  tweak        : {tweak}")
output_key, computed_parity = compute_tweaked_pubkey(cb['internal_key'], tweak)
out(f"  → Q.x (output key) : {output_key}")
out(f"  → Q.y parity       : {computed_parity}  (from control block: {cb['parity_bit']})")
parity_match = computed_parity == cb['parity_bit']
out(f"  parity matches control block : {'✅' if parity_match else '❌'}")
out()

# ── STEP 6: fetch funding tx from mempool.space ───────────────────────────────
out("STEP 6  Fetch funding tx from mempool.space")
out(f"  txid : {FUNDING_TXID}")
onchain_key   = None
onchain_addr  = None
network_found = None
try:
    network_found, tx = fetch_tx(FUNDING_TXID)
    out(f"  found on : {network_found}")
    for i, vout in enumerate(tx['vout']):
        sp = vout.get('scriptpubkey', '')
        if sp.startswith('5120'):          # OP_1 PUSH_32 → Taproot output
            onchain_key  = sp[4:]          # strip '5120'
            onchain_addr = vout.get('scriptpubkey_address', '')
            out(f"  vout[{i}] scriptpubkey : {sp}")
            out(f"         output key    : {onchain_key}")
            out(f"         address       : {onchain_addr}")
except Exception as e:
    out(f"  ⚠ fetch failed: {e}")
out()

# ── STEP 7: fetch spend tx witness ────────────────────────────────────────────
out("STEP 7  Fetch spend tx witness from mempool.space")
out(f"  txid : {SPEND_TXID}")
onchain_cb      = None
onchain_script  = None
onchain_preimage = None
try:
    net2, spend_tx = fetch_tx(SPEND_TXID)
    out(f"  found on : {net2}")
    for inp in spend_tx.get('vin', []):
        w = inp.get('witness', [])
        if len(w) >= 3:
            onchain_preimage = w[0]
            onchain_script   = w[1]
            onchain_cb       = w[2]
            out(f"  witness[0] preimage      : {onchain_preimage}")
            out(f"  witness[1] script        : {onchain_script}")
            out(f"  witness[2] control block : {onchain_cb}")
except Exception as e:
    out(f"  ⚠ fetch failed: {e}")
out()

# ── FINAL COMPARISON ──────────────────────────────────────────────────────────
out(SEP)
out("  FINAL COMPARISON")
out(SEP)

checks = []

def check(label, computed, expected, note=""):
    ok = (computed == expected) if expected is not None else None
    if ok is True:
        status = "✅ PASS"
    elif ok is False:
        status = "❌ FAIL"
    else:
        status = "⚠  N/A (no on-chain data)"
    out(f"  {status}  {label}")
    if ok is False:
        out(f"         computed : {computed}")
        out(f"         expected : {expected}")
    if note:
        out(f"         note     : {note}")
    checks.append(ok)

check(
    "parse_control_block  leaf_version == 0xc0",
    cb['leaf_version'], 0xc0,
)
check(
    "parse_control_block  parity_bit == 1",
    cb['parity_bit'], 1,
)
check(
    "parse_control_block  internal_key matches REAL_TX_DATA.md",
    cb['internal_key'],
    "50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3",
)
check(
    "compute_merkle_root  root == leaf_hash (single leaf)",
    merkle_root, leaf_hash,
    "with empty proof_path, root must equal the single leaf hash",
)
check(
    "compute_tweaked_pubkey  parity matches control block",
    computed_parity, cb['parity_bit'],
)
check(
    "compute_tweaked_pubkey  Q.x matches on-chain scriptPubKey",
    output_key, onchain_key,
    "the critical end-to-end check",
)
check(
    "taproot address matches on-chain vout address",
    onchain_addr, TAPROOT_ADDR,
    "confirms mempool data is the right transaction",
)
check(
    "on-chain witness[2] control block matches REAL_TX_DATA.md",
    onchain_cb,
    CONTROL_BLOCK_HEX if onchain_cb else None,
)
check(
    "on-chain witness[1] leaf script matches REAL_TX_DATA.md",
    onchain_script,
    LEAF_SCRIPT_HEX if onchain_script else None,
)

passed = sum(1 for c in checks if c is True)
failed = sum(1 for c in checks if c is False)
na     = sum(1 for c in checks if c is None)
out()
out(f"  Result: {passed} passed  /  {failed} failed  /  {na} N/A  (total {len(checks)})")
out(SEP)

# ── write TEST_RESULTS.md ─────────────────────────────────────────────────────
report_path = "/Volumes/MAC_Programs/StackFlow /TEST_RESULTS.md"
header = [
    "# TEST_RESULTS.md",
    "",
    "Validation of `backend/taproot.py` against real Chapter 6 testnet data.",
    "Script: `test_real_data.py`  (read-only, no existing files modified)",
    "",
    "```",
]
footer = ["```", ""]
with open(report_path, "w") as f:
    f.write("\n".join(header + log + footer))
print(f"\nReport written to {report_path}")
