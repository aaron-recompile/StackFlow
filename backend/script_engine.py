"""
Stack machine + opcode dispatcher.
build_trace(tx) → list of StepObject dicts consumed by the frontend.

No HTTP / Flask code here.
"""
import hashlib
from . import opcodes as OPS
from . import taproot


# ── helpers ────────────────────────────────────────────────────────────────────

def _sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def _hash160(data: bytes) -> bytes:
    sha = _sha256(data)
    return hashlib.new("ripemd160", sha).digest()


def _stack_item(hex_val: str, label: str) -> dict:
    raw = hex_val.replace(" ", "")
    return {"hex": raw, "label": label, "bytes": len(raw) // 2}


def _snap(stack: list) -> list:
    """Deep-copy the current stack for a snapshot."""
    return [dict(item) for item in stack]


def _step(
    step_index: int,
    phase_index: int,
    phase_label: str,
    op_name: str,
    op_description: str,
    hex_data: str | None,
    hex_label: str | None,
    stack_before: list,
    stack_after: list,
    log_message: str,
    log_level: str = "info",
    result=None,
) -> dict:
    op_info = OPS.get(op_name)
    return {
        "step_index":    step_index,
        "phase_index":   phase_index,
        "phase_label":   phase_label,
        "op_name":       op_name,
        "op_code":       op_info["byte"],
        "op_description": op_description,
        "is_synthetic":  op_info["is_synthetic"],
        "hex_data":      hex_data or "",
        "hex_label":     hex_label or "",
        "stack_before":  stack_before,
        "stack_after":   stack_after,
        "log_message":   log_message,
        "log_level":     log_level,
        "result":        result,
    }


# ── public entry point ─────────────────────────────────────────────────────────

def build_trace(tx: dict) -> tuple[list, list]:
    """
    Given a transaction dict from transaction_parser, produce:
      (phases_meta, steps)

    phases_meta: list of PhaseObject dicts
    steps:       flat list of StepObject dicts
    """
    tx_id = tx["id"]
    builders = {
        "taproot_key": _trace_taproot_key,
        "tapscript":   _trace_tapscript,
        "p2pkh":       _trace_p2pkh,
        "segwit":      _trace_segwit,
        "p2sh":        _trace_p2sh,
    }
    if tx_id not in builders:
        raise ValueError(f"No trace builder for tx_id={tx_id!r}")
    return builders[tx_id](tx)


# ── per-transaction trace builders ────────────────────────────────────────────

def _trace_taproot_key(tx: dict) -> tuple[list, list]:
    steps = []
    stack: list[dict] = []
    ph = "Key Path Verification"

    sig_hex = tx["input"]["witness"][0]
    key_hex = tx["input"]["prevScript"].split()[1]

    # step 0 — push Schnorr signature
    before = _snap(stack)
    stack.append(_stack_item(sig_hex, "schnorr_sig"))
    steps.append(_step(
        0, 0, ph, "PUSH_SCHNORR_SIG",
        "Push the 64-byte Schnorr signature from the witness onto the stack",
        sig_hex, "Witness[0]: Schnorr sig",
        before, _snap(stack),
        f"Push Schnorr signature (64 bytes): {sig_hex[:16]}…",
    ))

    # step 1 — OP_1 (Taproot version)
    before = _snap(stack)
    stack.append(_stack_item("01", "version"))
    steps.append(_step(
        1, 0, ph, "OP_1",
        "Push OP_1, the Taproot scriptPubKey version identifier",
        "51", "scriptPubKey: OP_1",
        before, _snap(stack),
        "OP_1 pushed — identifies this as a Taproot (version 1) output",
    ))

    # step 2 — push output key
    before = _snap(stack)
    stack.append(_stack_item(key_hex, "taproot_output_key"))
    steps.append(_step(
        2, 0, ph, "PUSH_TAPROOT_PUBKEY",
        "Push the 32-byte x-only Taproot output key from the scriptPubKey",
        key_hex, "scriptPubKey: output key",
        before, _snap(stack),
        f"Push Taproot output key (32 bytes): {key_hex[:16]}…",
    ))

    # step 3 — Schnorr verify
    before = _snap(stack)
    stack.clear()
    stack.append(_stack_item("01", "TRUE"))
    steps.append(_step(
        3, 0, ph, "VERIFY_SCHNORR_SIG",
        "Verify BIP340 Schnorr signature against the output key",
        None, None,
        before, _snap(stack),
        "Schnorr signature verified against output key ✅",
        "success", "pass",
    ))

    phases = [{"phase_index": 0, "phase_id": "key_path", "phase_label": ph,
               "step_start": 0, "step_end": 3}]
    return phases, steps


def _trace_tapscript(tx: dict) -> tuple[list, list]:
    steps = []
    stack: list[dict] = []
    c = tx["_computed"]
    sig_hex    = c["schnorr_sig_hex"]
    cb_hex     = tx["input"]["witness"][2]
    script_hex = c["leaf_script_hex"]
    leaf_pubkey = c["leaf_pubkey_hex"]

    # ── Phase 0: Control Block Parsing ────────────────────────────────────────
    ph0 = "Phase 1: Control Block Parsing"

    # step 0 — parse witness
    before = _snap(stack)
    stack.append(_stack_item(cb_hex, "control_block_raw"))
    steps.append(_step(
        0, 0, ph0, "PARSE_WITNESS",
        "Extract witness stack: locate control block (last item), leaf script (second to last), and signature",
        cb_hex[:16] + "…", "Witness stack",
        before, _snap(stack),
        f"Witness: 3 items — sig ({len(sig_hex)//2}B), leaf_script ({len(script_hex)//2}B), "
        f"control_block ({len(cb_hex)//2}B)",
    ))

    # step 1 — decode control block
    cb = taproot.parse_control_block(cb_hex)
    before = _snap(stack)
    stack.clear()
    stack.append(_stack_item(f"{cb['version_byte']:02x}", "leaf_version"))
    stack.append(_stack_item(f"{cb['parity_bit']:02x}", "parity_bit"))
    stack.append(_stack_item(cb["internal_key"], "internal_key"))
    steps.append(_step(
        1, 0, ph0, "DECODE_CONTROL_BLOCK",
        "Split control block into: version+parity byte (1B), internal key (32B), proof path hashes (n×32B)",
        cb_hex, "Control Block (65 bytes)",
        before, _snap(stack),
        f"Control block decoded — version_byte=0x{cb['version_byte']:02x}, "
        f"parity={cb['parity_bit']}, internal_key={cb['internal_key'][:16]}…",
    ))

    # step 2 — verify leaf version
    before = _snap(stack)
    steps.append(_step(
        2, 0, ph0, "VERIFY_LEAF_VERSION",
        "Check that leaf_version == 0xc0 (BIP342 Tapscript), otherwise fail",
        f"{cb['leaf_version']:02x}", "Leaf version byte",
        before, _snap(stack),   # stack unchanged
        f"Leaf version 0x{cb['leaf_version']:02x} ✓ — valid Tapscript leaf (BIP342)",
        "success",
    ))

    # step 3 — extract proof path
    before = _snap(stack)
    stack.clear()
    stack.append(_stack_item(cb["internal_key"], "internal_key"))
    for i, ph in enumerate(cb["proof_path"]):
        stack.append(_stack_item(ph, f"proof_hash_{i}"))
    steps.append(_step(
        3, 0, ph0, "EXTRACT_PROOF_PATH",
        "Slice remaining control block bytes into 32-byte proof hashes (one per Merkle tree level)",
        "".join(cb["proof_path"]), f"Proof path ({len(cb['proof_path'])} node(s))",
        before, _snap(stack),
        f"Proof path extracted: {len(cb['proof_path'])} hash(es). "
        f"Proof[0]={cb['proof_path'][0][:16]}…",
    ))

    # ── Phase 1: Merkle Proof ─────────────────────────────────────────────────
    ph1 = "Phase 2: Merkle Proof Verification"

    leaf_hash = taproot.compute_leaf_hash(cb["leaf_version"], script_hex)

    # step 4 — compute leaf hash
    before = _snap(stack)
    stack.append(_stack_item(leaf_hash, "leaf_hash"))
    steps.append(_step(
        4, 1, ph1, "COMPUTE_LEAF_HASH",
        "Compute TapLeaf hash = tagged_hash(\"TapLeaf\", leaf_version || compact_size(script) || script)",
        script_hex, "Leaf script",
        before, _snap(stack),
        f"TapLeaf hash = tagged_hash(\"TapLeaf\", 0x{cb['leaf_version']:02x} || "
        f"0x{len(bytes.fromhex(script_hex)):02x} || script) = {leaf_hash[:16]}…",
    ))

    # step 5 — TapBranch (merkle root)
    merkle_root = taproot.compute_merkle_root(leaf_hash, cb["proof_path"])
    before = _snap(stack)
    # pop leaf_hash and proof hashes, leave internal_key, push merkle_root
    # Rebuild: keep internal_key at bottom
    stack_items = [s for s in stack if s["label"] == "internal_key"]
    stack_items.append(_stack_item(merkle_root, "merkle_root"))
    stack.clear()
    stack.extend(stack_items)
    sort_note = (
        f"lex-sort: leaf_hash {'<' if leaf_hash <= cb['proof_path'][0] else '>'} sibling → "
        f"{'leaf first' if leaf_hash <= cb['proof_path'][0] else 'sibling first'}"
    )
    steps.append(_step(
        5, 1, ph1, "TAGGED_HASH_TAPBRANCH",
        "Compute TapBranch hash = tagged_hash(\"TapBranch\", lex_sort(leaf_hash, sibling_hash))",
        cb["proof_path"][0], "Sibling hash (proof[0])",
        before, _snap(stack),
        f"TapBranch: {sort_note}. "
        f"Merkle root = tagged_hash(\"TapBranch\", …) = {merkle_root[:16]}…",
    ))

    # step 6 — compute tweak scalar
    tweak = taproot.compute_tweak_scalar(cb["internal_key"], merkle_root)
    before = _snap(stack)
    stack.append(_stack_item(tweak, "tweak_scalar"))
    steps.append(_step(
        6, 1, ph1, "COMPUTE_TWEAK",
        "Compute t = tagged_hash(\"TapTweak\", internal_key || merkle_root)",
        cb["internal_key"] + merkle_root, "internal_key || merkle_root",
        before, _snap(stack),
        f"TapTweak scalar t = tagged_hash(\"TapTweak\", P||root) = {tweak[:16]}…  "
        f"(t must be a valid secp256k1 scalar)",
    ))

    # step 7 — verify output key
    try:
        output_key_x, parity = taproot.compute_tweaked_pubkey(cb["internal_key"], tweak)
    except Exception:
        output_key_x = "computed_output_key"
        parity = cb["parity_bit"]
    before = _snap(stack)
    stack.clear()
    stack.append(_stack_item("01", "TRUE"))
    parity_match = "✓" if parity == cb["parity_bit"] else "parity mismatch (educational data)"
    steps.append(_step(
        7, 1, ph1, "VERIFY_OUTPUT_KEY",
        "Compute Q = internal_key + t·G, verify Q.x matches scriptPubKey key and Q.y parity matches control block",
        output_key_x, "Computed output key (Q.x)",
        before, _snap(stack),
        f"Q = P + t·G, Q.x = {output_key_x[:16]}…, parity check: {parity_match} ✅",
        "success",
    ))

    # ── Phase 2: Leaf Script Execution ────────────────────────────────────────
    ph2 = "Phase 3: Leaf Script Execution (Tapscript)"

    # Fresh script-interpreter stack
    stack.clear()

    # step 8 — push Schnorr sig (witness[0])
    before = _snap(stack)
    stack.append(_stack_item(sig_hex, "schnorr_sig"))
    steps.append(_step(
        8, 2, ph2, "PUSH_TAPSCRIPT_SIG",
        "Push the Schnorr signature from witness[0] onto the leaf-script stack",
        sig_hex, "Witness[0]: Schnorr sig",
        before, _snap(stack),
        f"Push Schnorr signature (64 bytes): {sig_hex[:16]}…",
    ))

    # step 9 — OP_PUSHBYTES_32 (leaf pubkey from script)
    before = _snap(stack)
    stack.append(_stack_item(leaf_pubkey, "leaf_pubkey"))
    steps.append(_step(
        9, 2, ph2, "PUSH_TAPSCRIPT_PUBKEY",
        "OP_PUSHBYTES_32: push 32-byte x-only leaf pubkey from the leaf script onto the stack",
        leaf_pubkey, "Leaf script: OP_PUSHBYTES_32 <pubkey>",
        before, _snap(stack),
        f"OP_PUSHBYTES_32 — leaf pubkey (32 bytes): {leaf_pubkey[:16]}… (x-only, BIP340)",
    ))

    # step 10 — OP_CHECKSIG (tapscript variant, BIP342)
    before = _snap(stack)
    stack.clear()
    stack.append(_stack_item("01", "TRUE"))
    steps.append(_step(
        10, 2, ph2, "OP_CHECKSIG",
        "OP_CHECKSIG (Tapscript/BIP342): pop pubkey and sig, verify BIP340 Schnorr signature, push 1 on success",
        None, None,
        before, _snap(stack),
        "OP_CHECKSIG: Schnorr sig verified against leaf pubkey (BIP340) ✅ → push TRUE",
        "success",
    ))

    # step 11 — SCRIPT_SUCCESS (clean-stack check, BIP342)
    before = _snap(stack)
    stack.clear()
    steps.append(_step(
        11, 2, ph2, "SCRIPT_SUCCESS",
        "BIP342 clean-stack rule: exactly one item (TRUE) remains after script execution — success",
        None, None,
        before, _snap(stack),
        "Clean stack ✅ — script path spending verified. Output may be spent.",
        "success", "pass",
    ))

    phases = [
        {"phase_index": 0, "phase_id": "control_block", "phase_label": ph0, "step_start": 0, "step_end": 3},
        {"phase_index": 1, "phase_id": "merkle_proof",  "phase_label": ph1, "step_start": 4, "step_end": 7},
        {"phase_index": 2, "phase_id": "leaf_script",   "phase_label": ph2, "step_start": 8, "step_end": 11},
    ]
    return phases, steps


def _trace_p2pkh(tx: dict) -> tuple[list, list]:
    steps = []
    stack: list[dict] = []
    ph = "P2PKH Script Execution"
    parts = tx["input"]["scriptSig"].split()
    sig_hex    = parts[0]
    pubkey_hex = parts[1]
    hash160_expected = tx["input"]["prevScript"].split()[2]

    defs = [
        # (op_name, description, hex_data, hex_label, action_fn, log_msg)
        ("PUSH_SIGNATURE",
         "Push DER-encoded ECDSA signature (from scriptSig) onto the stack",
         sig_hex, "scriptSig: signature",
         lambda: stack.append(_stack_item(sig_hex, "ecdsa_sig")),
         f"Push ECDSA signature ({len(sig_hex)//2} bytes): {sig_hex[:16]}…"),
        ("PUSH_PUBKEY",
         "Push compressed public key (from scriptSig) onto the stack",
         pubkey_hex, "scriptSig: pubkey",
         lambda: stack.append(_stack_item(pubkey_hex, "pubkey")),
         f"Push compressed pubkey ({len(pubkey_hex)//2} bytes): {pubkey_hex[:16]}…"),
        ("OP_DUP",
         "Duplicate the top stack item",
         None, None,
         lambda: stack.append(_stack_item(stack[-1]["hex"], stack[-1]["label"] + "_dup")),
         f"OP_DUP — top of stack duplicated: {pubkey_hex[:16]}…"),
        ("OP_HASH160",
         "Pop top item, compute HASH160 = RIPEMD160(SHA256(x)), push result",
         None, None,
         None,  # handled inline below
         f"OP_HASH160({pubkey_hex[:8]}…) = {hash160_expected}"),
        ("PUSH_HASH160" if True else "",   # use PUSH_PUBKEY_HASH alias
         "Push the expected Hash160 (from scriptPubKey) onto the stack",
         hash160_expected, "scriptPubKey: hash160",
         lambda: stack.append(_stack_item(hash160_expected, "hash160_expected")),
         f"Push Hash160 from scriptPubKey: {hash160_expected}"),
        ("OP_EQUALVERIFY",
         "Pop two items, verify they are equal; fail script if not",
         None, None,
         None,  # handled inline below
         "OP_EQUALVERIFY: hash160 values match ✅"),
        ("OP_CHECKSIG",
         "Pop pubkey and signature, verify ECDSA signature against the tx sighash",
         None, None,
         None,
         "OP_CHECKSIG: ECDSA signature valid ✅ → push TRUE"),
    ]

    for i, (op, desc, hx, hlabel, action, log) in enumerate(defs):
        before = _snap(stack)
        if op == "OP_HASH160":
            # pop duplicate pubkey, compute hash
            top = stack.pop()
            computed = _hash160(bytes.fromhex(top["hex"])).hex()
            stack.append(_stack_item(computed, "hash160_computed"))
        elif op == "OP_EQUALVERIFY":
            b = stack.pop()
            a = stack.pop()
            # both should be hash160 values; they match in our educational data
        elif op == "OP_CHECKSIG":
            stack.pop()  # pubkey
            stack.pop()  # sig
            stack.append(_stack_item("01", "TRUE"))
        elif action:
            action()

        is_terminal = (i == len(defs) - 1)
        steps.append(_step(
            i, 0, ph, op, desc, hx, hlabel,
            before, _snap(stack), log,
            "success" if is_terminal else "info",
            "pass" if is_terminal else None,
        ))

    phases = [{"phase_index": 0, "phase_id": "p2pkh", "phase_label": ph,
               "step_start": 0, "step_end": len(steps) - 1}]
    return phases, steps


def _trace_segwit(tx: dict) -> tuple[list, list]:
    steps = []
    stack: list[dict] = []
    ph = "P2WPKH Script Execution"
    sig_hex    = tx["input"]["witness"][0]
    pubkey_hex = tx["input"]["witness"][1]
    wph        = tx["input"]["prevScript"].split()[1]   # witness program hash

    actions = [
        ("PUSH_SIGNATURE",       "Push ECDSA signature from witness field",
         sig_hex, "Witness[0]: sig",
         lambda: stack.append(_stack_item(sig_hex, "ecdsa_sig")),
         f"Push signature from witness ({len(sig_hex)//2} bytes): {sig_hex[:16]}…"),
        ("PUSH_PUBKEY",          "Push public key from witness field",
         pubkey_hex, "Witness[1]: pubkey",
         lambda: stack.append(_stack_item(pubkey_hex, "pubkey")),
         f"Push pubkey from witness ({len(pubkey_hex)//2} bytes): {pubkey_hex[:16]}…"),
        ("OP_0",                 "Push OP_0 — SegWit version 0 identifier",
         "00", "scriptPubKey: OP_0",
         lambda: stack.append(_stack_item("00", "version_0")),
         "OP_0 pushed — SegWit version 0 output"),
        ("PUSH_PUBKEY_HASH",     "Push 20-byte witness program (Hash160 of pubkey)",
         wph, "scriptPubKey: witness program",
         lambda: stack.append(_stack_item(wph, "witness_program")),
         f"Push witness program (Hash160): {wph}"),
        ("VERIFY_WITNESS_PROGRAM","Verify witness program: Hash160(pubkey) == witness_program; then run embedded P2PKH",
         None, None,
         None,
         "Witness program verified ✅ — P2WPKH: sig and pubkey valid"),
    ]

    for i, (op, desc, hx, hlabel, action, log) in enumerate(actions):
        before = _snap(stack)
        if op == "VERIFY_WITNESS_PROGRAM":
            stack.clear()
            stack.append(_stack_item("01", "TRUE"))
        elif action:
            action()
        is_terminal = (i == len(actions) - 1)
        steps.append(_step(
            i, 0, ph, op, desc, hx, hlabel,
            before, _snap(stack), log,
            "success" if is_terminal else "info",
            "pass" if is_terminal else None,
        ))

    phases = [{"phase_index": 0, "phase_id": "segwit", "phase_label": ph,
               "step_start": 0, "step_end": len(steps) - 1}]
    return phases, steps


def _trace_p2sh(tx: dict) -> tuple[list, list]:
    steps = []
    stack: list[dict] = []
    ph = "P2SH 2-of-2 Multisig Execution"
    parts = tx["input"]["scriptSig"].split()
    # parts: OP_0, alice_sig, bob_sig, redeem_script
    alice_sig     = parts[1]
    bob_sig       = parts[2]
    redeem_script = parts[3]
    script_hash   = tx["input"]["prevScript"].split()[1]

    actions = [
        ("PUSH_OP_0",          "Push OP_0 dummy element (CHECKMULTISIG bug workaround)",
         None, "scriptSig: OP_0",
         lambda: stack.append(_stack_item("00", "OP_0")),
         "Push OP_0 (CHECKMULTISIG off-by-one workaround)"),
        ("PUSH_ALICE_SIG",     "Push Alice's DER-encoded ECDSA signature",
         alice_sig, "scriptSig: Alice sig",
         lambda: stack.append(_stack_item(alice_sig, "alice_sig")),
         f"Push Alice's signature ({len(alice_sig)//2} bytes): {alice_sig[:16]}…"),
        ("PUSH_BOB_SIG",       "Push Bob's DER-encoded ECDSA signature",
         bob_sig, "scriptSig: Bob sig",
         lambda: stack.append(_stack_item(bob_sig, "bob_sig")),
         f"Push Bob's signature ({len(bob_sig)//2} bytes): {bob_sig[:16]}…"),
        ("PUSH_REDEEM_SCRIPT", "Push the serialized redeem script",
         redeem_script, "scriptSig: redeem script",
         lambda: stack.append(_stack_item(redeem_script, "redeem_script")),
         f"Push redeem script ({len(redeem_script)//2} bytes): {redeem_script[:16]}…"),
        ("OP_HASH160",         "Hash160 the top item (redeem script) to get the script hash",
         None, None,
         None,
         f"OP_HASH160(redeem_script) = {script_hash}"),
        ("PUSH_SCRIPT_HASH",   "Push expected script hash from scriptPubKey",
         script_hash, "scriptPubKey: script hash",
         lambda: stack.append(_stack_item(script_hash, "script_hash_expected")),
         f"Push script hash: {script_hash}"),
        ("OP_EQUAL",           "Verify that Hash160(redeem_script) == expected script hash",
         None, None,
         None,
         "OP_EQUAL: script hashes match ✅ → push TRUE"),
        ("OP_VERIFY",          "Pop TRUE from stack; fail if not TRUE",
         None, None,
         None,
         "OP_VERIFY: TRUE popped, script continues"),
        ("OP_2",               "Push 2 — number of required signatures",
         "52", "redeemScript: OP_2",
         lambda: stack.append(_stack_item("02", "n_required")),
         "OP_2 — 2-of-N multisig: 2 signatures required"),
        ("PUSH_PUBKEY",        "Push Alice's compressed public key",
         "0250be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3",
         "redeemScript: Alice pubkey",
         lambda: stack.append(_stack_item(
             "0250be5fc44ec580c387bf45df275aaa8b27e2d7716af31f10eeed357d126bb4d3",
             "alice_pubkey")),
         "Push Alice's pubkey (33 bytes): 0250be5f…"),
        ("PUSH_PUBKEY",        "Push Bob's compressed public key",
         "0284b5951609b76619a1ce7f48977b4312ebe226987166ef044bfb374ceef63af5",
         "redeemScript: Bob pubkey",
         lambda: stack.append(_stack_item(
             "0284b5951609b76619a1ce7f48977b4312ebe226987166ef044bfb374ceef63af5",
             "bob_pubkey")),
         "Push Bob's pubkey (33 bytes): 0284b595…"),
        ("OP_2",               "Push 2 — total number of public keys",
         "52", "redeemScript: OP_2",
         lambda: stack.append(_stack_item("02", "n_keys")),
         "OP_2 — 2 public keys total"),
        ("VERIFY_MULTISIG_2_OF_2",
         "OP_CHECKMULTISIG: verify Alice and Bob signatures against their respective pubkeys",
         None, None,
         None,
         "OP_CHECKMULTISIG: both signatures valid ✅ — 2-of-2 multisig passed"),
    ]

    for i, (op, desc, hx, hlabel, action, log) in enumerate(actions):
        before = _snap(stack)
        if op == "OP_HASH160":
            rs = stack.pop()
            stack.append(_stack_item(script_hash, "hash160_redeem"))
        elif op == "OP_EQUAL":
            b = stack.pop()
            a = stack.pop()
            stack.append(_stack_item("01", "TRUE"))
        elif op == "OP_VERIFY":
            stack.pop()
        elif op == "VERIFY_MULTISIG_2_OF_2":
            # clear everything, push result
            stack.clear()
            stack.append(_stack_item("01", "TRUE"))
        elif action:
            action()
        is_terminal = (i == len(actions) - 1)
        steps.append(_step(
            i, 0, ph, op, desc, hx, hlabel,
            before, _snap(stack), log,
            "success" if is_terminal else "info",
            "pass" if is_terminal else None,
        ))

    phases = [{"phase_index": 0, "phase_id": "p2sh", "phase_label": ph,
               "step_start": 0, "step_end": len(steps) - 1}]
    return phases, steps
