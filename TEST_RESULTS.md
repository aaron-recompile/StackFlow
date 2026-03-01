# TEST_RESULTS.md

Validation results for `backend/taproot.py` against real transaction data from `REAL_TX_DATA.md`.

## Reproducibility

Environment:

- Python: 3.11
- Dependencies: `coincurve` available
- Network access: required for mempool API checks

Run command:

```bash
python3.11 test_real_data.py
```

Expected:

- Full PASS on control block parsing, TapLeaf/TapBranch/TapTweak chain, and tweaked pubkey match against on-chain scriptPubKey.

## Verification Policy

A result is considered valid only if all are true:

1. Parsed control block fields match expected structure
2. Merkle derivation result matches expected leaf/root logic
3. Tweaked output key (`Q.x`) matches on-chain output script key
4. Witness control block and revealed script match chain data

```
====================================================================
  StackFlow — backend/taproot.py  Real-Data Validation
  Source: REAL_TX_DATA.md  Chapter 6 (single-leaf, 33-byte control block)
====================================================================

STEP 1  parse_control_block()
  input : c150be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3
  version_byte : 0xc1  (193 decimal)
  leaf_version : 0xc0  (expected 0xc0 = Tapscript)
  parity_bit   : 1  (expected 1 — 'c1' first byte)
  internal_key : 50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3
  proof_path   : []  (empty — single leaf, no siblings)
  leaf_version correct : ✅  (0xc0)
  parity_bit correct   : ✅  (1)
  internal_key correct : ✅

STEP 2  compute_leaf_hash()
  leaf_version : 0xc0
  script_hex   : a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851
  → TapLeaf hash : fe78d8523ce9603014b28739a51ef826f791aa17511e617af6dc96a8f10f659e

STEP 3  compute_merkle_root()
  leaf_hash  : fe78d8523ce9603014b28739a51ef826f791aa17511e617af6dc96a8f10f659e
  proof_path : []  (single leaf → root == leaf hash)
  → merkle root : fe78d8523ce9603014b28739a51ef826f791aa17511e617af6dc96a8f10f659e
  root == leaf_hash : ✅  (expected True for single leaf)

STEP 4  compute_tweak_scalar()
  internal_key : 50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3
  merkle_root  : fe78d8523ce9603014b28739a51ef826f791aa17511e617af6dc96a8f10f659e
  → t = tagged_hash('TapTweak', P || root) : 184064d0b2fc2485f5ca4cb38907603e0837e26f3b66c6e3c9fcdd621844ea38

STEP 5  compute_tweaked_pubkey()  [Q = P + t·G, secp256k1]
  internal_key : 50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3
  tweak        : 184064d0b2fc2485f5ca4cb38907603e0837e26f3b66c6e3c9fcdd621844ea38
  → Q.x (output key) : a46780148be98aaa861ad0b5dfc5c9b935d515c7be8c9e2bc6cedfa594e2b6d9
  → Q.y parity       : 1  (from control block: 1)
  parity matches control block : ✅

STEP 6  Fetch funding tx from mempool.space
  txid : 9e193d8c5b4ff4ad7cb13d196c2ecc210d9b0ec144bb919ac4314c1240629886
  found on : testnet
  vout[0] scriptpubkey : 5120a46780148be98aaa861ad0b5dfc5c9b935d515c7be8c9e2bc6cedfa594e2b6d9
         output key    : a46780148be98aaa861ad0b5dfc5c9b935d515c7be8c9e2bc6cedfa594e2b6d9
         address       : tb1p53ncq9ytax924ps66z6al3wfhy6a29w8h6xfu27xem06t98zkmvsakd43h

STEP 7  Fetch spend tx witness from mempool.space
  txid : 68f7c8f0ab6b3c6f7eb037e36051ea3893b668c26ea6e52094ba01a7722e604f
  found on : testnet
  witness[0] preimage      : 68656c6c6f776f726c64
  witness[1] script        : a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851
  witness[2] control block : c150be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3

====================================================================
  FINAL COMPARISON
====================================================================
  ✅ PASS  parse_control_block  leaf_version == 0xc0
  ✅ PASS  parse_control_block  parity_bit == 1
  ✅ PASS  parse_control_block  internal_key matches REAL_TX_DATA.md
  ✅ PASS  compute_merkle_root  root == leaf_hash (single leaf)
         note     : with empty proof_path, root must equal the single leaf hash
  ✅ PASS  compute_tweaked_pubkey  parity matches control block
  ✅ PASS  compute_tweaked_pubkey  Q.x matches on-chain scriptPubKey
         note     : the critical end-to-end check
  ✅ PASS  taproot address matches on-chain vout address
         note     : confirms mempool data is the right transaction
  ✅ PASS  on-chain witness[2] control block matches REAL_TX_DATA.md
  ✅ PASS  on-chain witness[1] leaf script matches REAL_TX_DATA.md

  Result: 9 passed  /  0 failed  /  0 N/A  (total 9)
====================================================================
```
