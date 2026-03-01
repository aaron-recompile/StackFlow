# Single source of truth for opcode name → byte → human label.
# is_synthetic=True means the op is a BIP341 meta-step, not a real Script opcode.

OPCODES = {
    # ── real Script opcodes ───────────────────────────────────────────────────
    "OP_0":            {"byte": 0x00, "label": "OP_0",             "is_synthetic": False},
    "OP_1":            {"byte": 0x51, "label": "OP_1",             "is_synthetic": False},
    "OP_2":            {"byte": 0x52, "label": "OP_2",             "is_synthetic": False},
    "OP_PUSHBYTES_32": {"byte": 0x20, "label": "OP_PUSHBYTES_32",  "is_synthetic": False},
    "OP_DUP":          {"byte": 0x76, "label": "OP_DUP",           "is_synthetic": False},
    "OP_HASH160":      {"byte": 0xa9, "label": "OP_HASH160",       "is_synthetic": False},
    "OP_EQUAL":        {"byte": 0x87, "label": "OP_EQUAL",         "is_synthetic": False},
    "OP_EQUALVERIFY":  {"byte": 0x88, "label": "OP_EQUALVERIFY",   "is_synthetic": False},
    "OP_CHECKSIG":     {"byte": 0xac, "label": "OP_CHECKSIG",      "is_synthetic": False},
    "OP_VERIFY":       {"byte": 0x69, "label": "OP_VERIFY",        "is_synthetic": False},
    "OP_CHECKMULTISIG":{"byte": 0xae, "label": "OP_CHECKMULTISIG", "is_synthetic": False},

    # ── push helpers (named for display, map to PUSH_DATA internally) ─────────
    "PUSH_SIGNATURE":       {"byte": None, "label": "PUSH <sig>",         "is_synthetic": False},
    "PUSH_SCHNORR_SIG":     {"byte": None, "label": "PUSH <schnorr_sig>", "is_synthetic": False},
    "PUSH_PUBKEY":          {"byte": None, "label": "PUSH <pubkey>",      "is_synthetic": False},
    "PUSH_TAPROOT_PUBKEY":  {"byte": None, "label": "PUSH <taproot_key>", "is_synthetic": False},
    "PUSH_PUBKEY_HASH":     {"byte": None, "label": "PUSH <hash160>",     "is_synthetic": False},
    "PUSH_SCRIPT_HASH":     {"byte": None, "label": "PUSH <script_hash>", "is_synthetic": False},
    "PUSH_OP_0":            {"byte": None, "label": "PUSH OP_0",          "is_synthetic": False},
    "PUSH_ALICE_SIG":       {"byte": None, "label": "PUSH <alice_sig>",   "is_synthetic": False},
    "PUSH_BOB_SIG":         {"byte": None, "label": "PUSH <bob_sig>",     "is_synthetic": False},
    "PUSH_REDEEM_SCRIPT":   {"byte": None, "label": "PUSH <redeem_scr>",  "is_synthetic": False},

    # ── verification helpers (synthetic, named for display) ───────────────────
    "VERIFY_SCHNORR_SIG":    {"byte": None, "label": "VERIFY Schnorr sig",        "is_synthetic": True},
    "VERIFY_WITNESS_PROGRAM":{"byte": None, "label": "VERIFY witness program",    "is_synthetic": True},
    "VERIFY_MULTISIG_2_OF_2":{"byte": None, "label": "VERIFY 2-of-2 multisig",   "is_synthetic": True},

    # ── tapscript / script-path synthetic ops ────────────────────────────────
    "PARSE_WITNESS":         {"byte": None, "label": "PARSE witness stack",        "is_synthetic": True},
    "DECODE_CONTROL_BLOCK":  {"byte": None, "label": "DECODE control block",       "is_synthetic": True},
    "VERIFY_LEAF_VERSION":   {"byte": None, "label": "VERIFY leaf version",        "is_synthetic": True},
    "EXTRACT_PROOF_PATH":    {"byte": None, "label": "EXTRACT merkle proof path",  "is_synthetic": True},
    "COMPUTE_LEAF_HASH":     {"byte": None, "label": "COMPUTE TapLeaf hash",       "is_synthetic": True},
    "TAGGED_HASH_TAPBRANCH": {"byte": None, "label": "COMPUTE TapBranch hash",     "is_synthetic": True},
    "COMPUTE_TWEAK":         {"byte": None, "label": "COMPUTE TapTweak scalar",    "is_synthetic": True},
    "VERIFY_OUTPUT_KEY":     {"byte": None, "label": "VERIFY output key",          "is_synthetic": True},
    "PUSH_TAPSCRIPT_SIG":    {"byte": None, "label": "PUSH <tapscript_sig>",       "is_synthetic": False},
    "PUSH_TAPSCRIPT_PUBKEY": {"byte": None, "label": "PUSH <leaf_pubkey>",         "is_synthetic": False},
    "SCRIPT_SUCCESS":        {"byte": None, "label": "SCRIPT SUCCESS (clean stack)","is_synthetic": True},
}


def get(op_name: str) -> dict:
    return OPCODES.get(op_name, {"byte": None, "label": op_name, "is_synthetic": False})
