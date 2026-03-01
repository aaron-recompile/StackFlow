# REAL_TX_DATA.md

Real Bitcoin testnet transaction data extracted from Mastering Taproot examples.

## Scope

This file documents **real on-chain** sample data used for verification experiments:

- txid
- witness items
- control block bytes
- script path components

## Safety Notice

The keys shown in this document are for **educational testnet use only**.

- Never reuse these keys on mainnet
- Never treat this data as production wallet material
- Never copy these keys into real funds environments

## Network Naming Policy

To avoid confusion, this repository uses:

- `testnet4` when matching simulator transaction labels/UI routing
- `testnet` when referencing historical mempool records that were broadcast on legacy testnet endpoints

When both appear, the section must explicitly state why.

## Mapping to `backend/transaction_parser.py`

Use the following field mapping when migrating a real sample:

- `txid` -> transaction id
- `input.witness[0]` -> signature or preimage
- `input.witness[1]` -> revealed leaf script
- `input.witness[2]` -> control block
- `_computed.internal_key_hex` -> control block internal key
- `_computed.leaf_script_hex` -> witness leaf script
- `_computed.sibling_hash_hex` -> control block merkle sibling (if present)

Source: `/Volumes/MAC_Programs/code401/codes_401/mastering-taproot/code/`

---

## Shared Keys (Used Across All Chapters)

**Alice (Internal Key / Primary Signer)**
- Private Key (WIF, redacted): `cRxebG...W7MbzKNT`
- x-only Pubkey (32B): `50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3`

**Bob (Secondary Signer)**
- Private Key (WIF, redacted): `cSNdLFD...Fn2Q5DSG`
- x-only Pubkey (32B): `84b5951609b76619a1ce7f48977b4312ebe226987166ef044bfb374ceef63af5`

**Hashlock Preimage**
- Plaintext: `helloworld`
- Hex: `68656c6c6f776f726c64`
- SHA256: `936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af`

---

## Chapter 6 — Single-Leaf Taproot (Script Path)

Control block is **33 bytes** (no Merkle proof — single leaf, no siblings).

**Taproot Address:** `tb1p53ncq9ytax924ps66z6al3wfhy6a29w8h6xfu27xem06t98zkmvsakd43h`

### Leaf Script (Hash Lock)
```
Script hex:  a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851
Decoded:     OP_SHA256 <936a185c...07af> OP_EQUALVERIFY OP_TRUE
```

### Script Path Spend
| Field | Value |
|-------|-------|
| Funding TXID | `9e193d8c5b4ff4ad7cb13d196c2ecc210d9b0ec144bb919ac4314c1240629886` |
| Spend TXID | `68f7c8f0ab6b3c6f7eb037e36051ea3893b668c26ea6e52094ba01a7722e604f` |
| Input amount | 5,000 sats |
| Output amount | 4,000 sats |

**Witness stack (bottom → top):**
```
[0] 68656c6c6f776f726c64                                                 (preimage "helloworld")
[1] a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851  (leaf script)
[2] c150be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3        (control block)
```

**Control block breakdown (33 bytes):**
```
c1                                                                  version=0xc0, parity=1
50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3  internal key (Alice, 32B)
(no Merkle path — single leaf)
```

---

## Chapter 7 — Dual-Leaf Taproot (Two Script Paths)

Control block is **65 bytes** (1 sibling hash as Merkle proof).
Tree: `[leaf_0: hashlock, leaf_1: bob_checksig]`

**Taproot Address:** `tb1p93c4wxsr87p88jau7vru83zpk6xl0shf5ynmutd9x0gxwau3tngq9a4w3z`

### Leaf 0 — Hash Lock Script
```
Script hex:  a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851
Decoded:     OP_SHA256 <936a185c...07af> OP_EQUALVERIFY OP_TRUE
```

### Leaf 1 — Bob OP_CHECKSIG Script
```
Script hex:  2084b5951609b76619a1ce7f48977b4312ebe226987166ef044bfb374ceef63af5ac
Decoded:     OP_PUSHBYTES_32 <bob_xonly_pubkey> OP_CHECKSIG
```

### Spend via Leaf 0 (Hash Script Path)
| Field | Value |
|-------|-------|
| Input TXID | `f02c055369812944390ca6a232190ec0db83e4b1b623c452a269408bf8282d66` |
| Spend TXID | `b61857a05852482c9d5ffbb8159fc2ba1efa3dd16fe4595f121fc35878a2e430` |
| Input VOUT | 0 |
| Input amount | 1,234 sats |
| Output amount | 1,034 sats |

**Witness stack:**
```
[0] 68656c6c6f776f726c64                                                                    (preimage)
[1] a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851               (leaf 0 script)
[2] c050be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3                     (control block, bytes 0-32)
    2faaa677cb6ad6a74bf7025e4cd03d2a82c7fb8e3c277916d7751078105cf9df                       (sibling hash, bytes 33-64)
```

**Control block breakdown (65 bytes):**
```
c0                                                                  version=0xc0, parity=0
50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3  internal key (Alice, 32B)
2faaa677cb6ad6a74bf7025e4cd03d2a82c7fb8e3c277916d7751078105cf9df  sibling = TapLeaf(leaf_1), 32B
```

### Spend via Leaf 1 (Bob Script Path)
| Field | Value |
|-------|-------|
| Input TXID | `8caddfad76a5b3a8595a522e24305dc20580ca868ef733493e308ada084a050c` |
| Spend TXID | `185024daff64cea4c82f129aa9a8e97b4622899961452d1d144604e65a70cfe0` |
| Input VOUT | 1 |
| Input amount | 1,111 sats |
| Output amount | 900 sats |

**Witness stack:**
```
[0] <bob_schnorr_sig_64B>                                                                   (Bob's signature)
[1] 2084b5951609b76619a1ce7f48977b4312ebe226987166ef044bfb374ceef63af5ac                   (leaf 1 script)
[2] c050be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3                     (control block, bytes 0-32)
    fe78d8523ce9603014b28739a51ef826f791aa17511e617af6dc96a8f10f659e                       (sibling = TapLeaf(leaf_0), bytes 33-64)
```

**Control block breakdown (65 bytes):**
```
c0                                                                  version=0xc0, parity=0
50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3  internal key (Alice, 32B)
fe78d8523ce9603014b28739a51ef826f791aa17511e617af6dc96a8f10f659e  sibling = TapLeaf(leaf_0), 32B
```

---

## Chapter 8 — Four-Leaf Taproot (Five Spending Paths)

Control block is **97 bytes** (2 sibling hashes as Merkle proof, depth-2 tree).
Tree layout:
```
         root
        /    \
      AB      CD
     /  \    /  \
   L0   L1  L2  L3
```
Where: L0=hashlock, L1=multisig, L2=CSV timelock, L3=simple OP_CHECKSIG

**Taproot Address:** `tb1pjfdm902y2adr08qnn4tahxjvp6x5selgmvzx63yfqk2hdey02yvqjcr29q`

### Spend via Leaf 0 (Hash Lock)
| Field | Value |
|-------|-------|
| Input TXID | `245563c5aa4c6d32fc34eed2f182b5ed76892d13370f067dc56f34616b66c468` |
| Spend TXID | `1ba4835fca1c94e7eb0016ce37c6de2545d07d84a97436f8db999f33a6fd6845` |
| Input amount | 1,200 sats |
| Output amount | 666 sats |
| Control block | 97 bytes: version+parity + internal_key + sibling_L1 + sibling_CD |

### Spend via Leaf 1 (2-of-2 Multisig)
| Field | Value |
|-------|-------|
| Input TXID | `1ed5a3e97a6d3bc0493acc2aac15011cd99000b52e932724766c3d277d76daac` |
| Spend TXID | `1951a3be0f05df377b1789223f6da66ed39c781aaf39ace0bf98c3beb7e604a1` |
| Input amount | 1,400 sats |
| Output amount | 668 sats |

**Multisig script (OP_CHECKSIGADD, BIP342):**
```
Decoded:  OP_0 <alice_xonly> OP_CHECKSIGADD <bob_xonly> OP_CHECKSIGADD OP_2 OP_EQUAL
```
**Witness stack (multisig order: Bob first, Alice second):**
```
[0] <bob_schnorr_sig_64B>
[1] <alice_schnorr_sig_64B>
[2] <multisig_script>
[3] <control_block_97B>
```

### Spend via Leaf 2 (CSV Timelock)
| Field | Value |
|-------|-------|
| Input TXID | `9a2bff4161411f25675c730777c7b4f5b2837e19898500628f2010c1610ac345` |
| Spend TXID | `98361ab2c19aa0063f7572cfd0f66cb890b403d2dd12029426613b40d17f41ee` |
| Input amount | 1,600 sats |
| Output amount | 800 sats |
| nSequence | `0x02` (2 blocks CSV) |

**CSV script:**
```
Decoded:  OP_2 OP_CHECKSEQUENCEVERIFY OP_DROP <bob_xonly> OP_CHECKSIG
```

### Spend via Leaf 3 (Simple OP_CHECKSIG)
| Field | Value |
|-------|-------|
| Input TXID | `632743eb43aa68fb1c486bff48e8b27c436ac1f0d674265431ba8c1598e2aeea` |
| Spend TXID | `1af46d4c71e121783c3c7195f4b45025a1f38b73fc8898d2546fc33b4c6c71b9` |
| Input amount | 1,800 sats |
| Output amount | 866 sats |

**Script:**
```
Script hex:  2084b5951609b76619a1ce7f48977b4312ebe226987166ef044bfb374ceef63af5ac
Decoded:     OP_PUSHBYTES_32 <bob_xonly> OP_CHECKSIG
```

### Spend via Key Path (Maximum Privacy)
| Field | Value |
|-------|-------|
| Input TXID | `42a9796a91cf971093b35685db9cb1a164fb5402aa7e2541ea7693acc1923059` |
| Spend TXID | `1e518aa540bc770df549ec9836d89783ca19fc79b84e7407a882cbe9e95600da` |
| Input amount | 2,000 sats |
| Output amount | 888 sats |
| Witness | Single 64-byte Schnorr signature (no script revealed) |

---

## Recommended Data for StackFlow `tapscript` Transaction

Chapter 7 Leaf 0 spend is the ideal replacement for the current fictional `tapscript` data:

- **65-byte control block** → satisfies all 3 phases (Control Block parsing + Merkle proof + leaf script)
- **Real testnet TXID** verifiable on mempool.space/testnet4
- **Script is simple** (hashlock: `OP_SHA256 <hash> OP_EQUALVERIFY OP_TRUE`) — easy to explain step by step
- **Parity bit = 0** (byte `c0`) — cleanest case

```python
# Drop-in replacement for transaction_parser.py "tapscript" entry
txid             = "b61857a05852482c9d5ffbb8159fc2ba1efa3dd16fe4595f121fc35878a2e430"
witness[0]       = "68656c6c6f776f726c64"   # preimage "helloworld"
witness[1]       = "a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851"
witness[2]       = "c050be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3" \
                   "2faaa677cb6ad6a74bf7025e4cd03d2a82c7fb8e3c277916d7751078105cf9df"
internal_key     = "50be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3"
leaf_script      = "a820936a185caaa266bb9cbe981e9e05cb78cd732b0b3280eb944412bb6f8f8f07af8851"
sibling_hash     = "2faaa677cb6ad6a74bf7025e4cd03d2a82c7fb8e3c277916d7751078105cf9df"
taproot_address  = "tb1p93c4wxsr87p88jau7vru83zpk6xl0shf5ynmutd9x0gxwau3tngq9a4w3z"
```
