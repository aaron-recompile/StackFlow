"""
Pre-set educational transaction data.
Returns structured dicts consumed by script_engine.py.
"""

# ── raw transaction data ───────────────────────────────────────────────────────

_TRANSACTIONS = {
    "taproot_key": {
        "id": "taproot_key",
        "label": "Taproot — Key Path",
        "txid": "41b0d039a2e4487315ddc17f832c6167bb3c53ea7040d65b2ab443425f66e3bc",
        "description": "Transfer from Taproot address using a Schnorr key-path signature",
        "background": {
            "description": (
                "Taproot (activated 2021, BIP341) enables a key-path spend where the "
                "entire script tree is hidden and only a single 64-byte Schnorr signature "
                "is required.  The output looks identical to any other Taproot output, "
                "providing maximum privacy."
            ),
            "features": "Schnorr signature (64 bytes), MAST support, lower fees, better privacy",
        },
        "network": "testnet4",
        "output_value": "49,000 sats",
        "input": {
            "witness": [
                "d64297e5744a7064a439c093f167ba583b275c19ac7cfce3d400fdeef426907e"
                "8ac3e043b8f82b0047fc152f0f1ebf31967799c2a1e882e87e02d36559897639"
            ],
            "prevScript": "OP_1 a36e1c49fbae58a6149a3ed423ca80a66d9e43fc9b5197f35df8b2d289757fc24",
        },
        "output": {
            "script": "OP_DUP OP_HASH160 33928f0cd14aa8a6d22019b4e04c1e44a2556e30 OP_EQUALVERIFY OP_CHECKSIG",
        },
    },

    "tapscript": {
        "id": "tapscript",
        "label": "Taproot — Script Path",
        "txid": "5e3a2b1c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a",
        "description": (
            "Script-path spend: reveals a leaf script (<pubkey> OP_CHECKSIG) "
            "and a control block proving the leaf is committed to the Taproot output"
        ),
        "background": {
            "description": (
                "In a Taproot script-path spend (BIP341) the spender reveals the leaf "
                "script and a control block.  The verifier: (1) parses the control block "
                "to extract the internal key and Merkle proof, (2) recomputes the tweaked "
                "output key and checks it matches the UTXO, then (3) executes the leaf "
                "script (Tapscript, BIP342) against the remaining witness items."
            ),
            "features": (
                "Control block, tagged hash (TapLeaf / TapBranch / TapTweak), "
                "Merkle proof, Tapscript (BIP342), x-only Schnorr pubkeys"
            ),
        },
        "network": "testnet4",
        "output_value": "42,000 sats",
        "input": {
            # witness[0]  → Schnorr signature (leaf script input)
            # witness[-2] → leaf script
            # witness[-1] → control block
            "witness": [
                # Schnorr sig (64 bytes)
                "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2"
                "c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4",
                # leaf script: OP_PUSHBYTES_32 <leaf_pubkey> OP_CHECKSIG
                "20b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8ac",
                # control block: version(1) + internal_key(32) + sibling_hash(32)
                "c0"
                "79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
                "d8a2ad773d8a72be68636578b0d0f0f0e1c8b7a6d5c4b3a2d1e0f9e8d7c6b5a4",
            ],
            "prevScript": "OP_1 <output_key>",
        },
        "output": {
            "script": "OP_1 <taproot_output_key>",
        },
        # Pre-computed educational hash values used in step log messages.
        # In production these would be derived; here they are fixed for display.
        "_computed": {
            "leaf_script_hex":  "20b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8ac",
            "leaf_pubkey_hex":  "b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8",
            "internal_key_hex": "79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798",
            "sibling_hash_hex": "d8a2ad773d8a72be68636578b0d0f0f0e1c8b7a6d5c4b3a2d1e0f9e8d7c6b5a4",
            "schnorr_sig_hex":  (
                "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2"
                "c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4"
            ),
        },
    },

    "p2pkh": {
        "id": "p2pkh",
        "label": "P2PKH — Pay to Public Key Hash",
        "txid": "19b59a086d39f61c4067c535a242ead881bc17d9607a68ee3372d6b8466e0a0e",
        "description": "Traditional P2PKH address-to-address transfer, the most classic Bitcoin transaction",
        "background": {
            "description": (
                "P2PKH is the original Bitcoin transaction format (2009). "
                "The spender provides a DER-encoded ECDSA signature and the "
                "corresponding compressed public key.  The script checks that "
                "Hash160(pubkey) matches the address hash."
            ),
            "features": "ECDSA signature, complete script execution, 1-prefix address, most compatible format",
        },
        "network": "testnet4",
        "output_value": "800 sats",
        "input": {
            "scriptSig": (
                "3044022069b3088a1b9e77f2b974ba96e6dfeb3c6c90313150e6f6d0c8339f718778a43f"
                "02201fb660514e04293c3fb737736c27a4b4dda53967ec5f88638d732899a4a072cf01 "
                "023c81375c0f858b623961aed87ba26595f9c41d0841fd49036ad9cd23d73754a8"
            ),
            "prevScript": "OP_DUP OP_HASH160 33928f0cd14aa8a6d22019b4e04c1e44a2556e30 OP_EQUALVERIFY OP_CHECKSIG",
        },
        "output": {
            "script": "OP_DUP OP_HASH160 cd040de1a07381fe759df9fe8e34e5218ac72a4a OP_EQUALVERIFY OP_CHECKSIG",
        },
    },

    "segwit": {
        "id": "segwit",
        "label": "SegWit — P2WPKH",
        "txid": "1b0f6a6165d9df75b82472bfa8efef083c07a9f9ab6dccb88ceef50ab810e3bb",
        "description": "SegWit address transfer, witness data separated, more efficient transaction format",
        "background": {
            "description": (
                "SegWit (activated 2017, BIP141) moves signature data into a separate "
                "witness field.  P2WPKH works like P2PKH but the scriptSig is empty — "
                "the signature and pubkey travel in the witness, solving transaction "
                "malleability and reducing virtual size."
            ),
            "features": "Witness data separation, solved malleability, vbyte calculation, Lightning Network base",
        },
        "network": "testnet4",
        "output_value": "600 sats",
        "input": {
            "witness": [
                "3044022076e2851692527a8bb563f1618c3ea1ba972b505c35a548c4735f56b6f7c8fc65"
                "02202292d3bebf303dd260a846f6fb78650bf517654c3ee77c807b402de0e4ef6e7501",
                "0284b5951609b76619a1ce7f48977b4312ebe226987166ef044bfb374ceef63af5",
            ],
            "prevScript": "OP_0 163177c0585515fd30b8b605155953b4007e5767",
        },
        "output": {
            "script": "OP_1 d57cb4f060303bcef735b7dd6743bf94fc4e650ad1557ec361af5e7561abdd48",
        },
    },

    "p2sh": {
        "id": "p2sh",
        "label": "P2SH — 2-of-2 Multisig",
        "txid": "3f979d5628656d8b0c2cdec4b2714ad227f6032c9593cdd086cd2deb9d9e1955",
        "description": "2-of-2 multisignature transaction, requires both Alice and Bob signatures",
        "background": {
            "description": (
                "P2SH (activated 2012, BIP16) allows complex scripts to be hidden behind "
                "a 20-byte hash.  The spender reveals the redeem script at spend time.  "
                "Here a 2-of-2 multisig requires both Alice and Bob to sign."
            ),
            "features": "Multisig support, script hash hides complexity, 3-prefix address, needs redeem script",
        },
        "network": "testnet4",
        "output_value": "600 sats",
        "input": {
            "scriptSig": (
                "OP_0 "
                "304402205b25957a4b8c855c65d32039575cae9a2bbe2f6bb66a3f724206f88a5ddcfcf3"
                "02204172c0c894910a7e399701dfb49421cb13dded3feb8e47d1d09eecbdf17bfcea01 "
                "30440220092588e6b92426650a90090f754333809d6e960d28766f328987fc36d64884fb"
                "02203cdb8f11ddbaa9cdcd766ef429a08ace78d33357c55fd7ec7ba00a34e98726d501 "
                "52210250be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3"
                "210284b5951609b76619a1ce7f48977b4312ebe226987166ef044bfb374ceef63af552ae"
            ),
            "prevScript": "OP_HASH160 483c8413b41d1079d527cba5fd5be52b4e4305ef OP_EQUAL",
        },
        "output": {
            "script": "OP_DUP OP_HASH160 5cdc28533660ee003aadd5bbd883196cab2ff902 OP_EQUALVERIFY OP_CHECKSIG",
        },
    },
}


def list_transactions() -> list:
    """Return summary metadata for all transactions (used by GET /api/transactions)."""
    phase_counts = {
        "taproot_key": 1,
        "tapscript":   3,
        "p2pkh":       1,
        "segwit":      1,
        "p2sh":        1,
    }
    labels = {
        "taproot_key": "🟠 Taproot — Key Path",
        "tapscript":   "🌿 Taproot — Script Path",
        "p2pkh":       "🔵 P2PKH",
        "segwit":      "🟢 SegWit",
        "p2sh":        "🟣 P2SH Multisig",
    }
    order = ["taproot_key", "tapscript", "p2pkh", "segwit", "p2sh"]
    return [
        {
            "id":          tx_id,
            "label":       labels[tx_id],
            "phase_count": phase_counts[tx_id],
        }
        for tx_id in order
    ]


def get_transaction(tx_id: str) -> dict:
    """Return the full transaction data dict, or raise KeyError if unknown."""
    if tx_id not in _TRANSACTIONS:
        raise KeyError(f"Unknown transaction id: {tx_id!r}")
    return _TRANSACTIONS[tx_id]
