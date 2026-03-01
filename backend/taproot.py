"""
BIP341 pure-function primitives.
All functions are stateless and accept/return bytes or hex strings.
"""
import hashlib
import struct


# ── tagged hash ────────────────────────────────────────────────────────────────

def _sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def tagged_hash(tag: str, data: bytes) -> bytes:
    """BIP340 tagged hash: SHA256(SHA256(tag) || SHA256(tag) || data)."""
    tag_hash = _sha256(tag.encode("utf-8"))
    return _sha256(tag_hash + tag_hash + data)


# ── control block ──────────────────────────────────────────────────────────────

def parse_control_block(cb_hex: str) -> dict:
    """
    Parse a Taproot control block (BIP341 §Script path spending).

    Returns:
        {
          "version_byte":   int,   # full first byte, e.g. 0xc0
          "leaf_version":   int,   # version_byte & 0xfe, e.g. 0xc0 → Tapscript
          "parity_bit":     int,   # version_byte & 0x01
          "internal_key":   str,   # 32-byte x-only internal pubkey (hex)
          "proof_path":     list,  # list of 32-byte proof hashes (hex strings)
        }
    """
    cb = bytes.fromhex(cb_hex)
    if len(cb) < 33:
        raise ValueError("Control block too short")
    if (len(cb) - 33) % 32 != 0:
        raise ValueError("Control block length invalid: proof path must be multiple of 32 bytes")

    version_byte = cb[0]
    leaf_version = version_byte & 0xfe
    parity_bit   = version_byte & 0x01
    internal_key = cb[1:33].hex()
    proof_path   = [cb[33 + i*32 : 33 + (i+1)*32].hex()
                    for i in range((len(cb) - 33) // 32)]

    return {
        "version_byte": version_byte,
        "leaf_version":  leaf_version,
        "parity_bit":    parity_bit,
        "internal_key":  internal_key,
        "proof_path":    proof_path,
    }


# ── leaf hash ──────────────────────────────────────────────────────────────────

def _compact_size(n: int) -> bytes:
    if n < 0xfd:
        return struct.pack("B", n)
    elif n <= 0xffff:
        return b"\xfd" + struct.pack("<H", n)
    elif n <= 0xffffffff:
        return b"\xfe" + struct.pack("<I", n)
    else:
        return b"\xff" + struct.pack("<Q", n)


def compute_leaf_hash(leaf_version: int, script_hex: str) -> str:
    """
    TapLeaf hash = tagged_hash("TapLeaf", leaf_version_byte || compact_size(len(script)) || script)
    Returns hex string.
    """
    script = bytes.fromhex(script_hex)
    payload = bytes([leaf_version]) + _compact_size(len(script)) + script
    return tagged_hash("TapLeaf", payload).hex()


# ── merkle root ────────────────────────────────────────────────────────────────

def compute_merkle_root(leaf_hash_hex: str, proof_path: list) -> str:
    """
    Walk the proof path.  At each level:
        node = tagged_hash("TapBranch", lex_sort(current, sibling))
    Returns the final merkle root as a hex string.
    """
    current = bytes.fromhex(leaf_hash_hex)
    for sibling_hex in proof_path:
        sibling = bytes.fromhex(sibling_hex)
        if current <= sibling:
            left, right = current, sibling
        else:
            left, right = sibling, current
        current = tagged_hash("TapBranch", left + right)
    return current.hex()


# ── output-key tweak ───────────────────────────────────────────────────────────

def compute_tweak_scalar(internal_key_hex: str, merkle_root_hex: str) -> str:
    """
    t = tagged_hash("TapTweak", internal_key || merkle_root)
    Returns the 32-byte tweak scalar as a hex string.
    """
    payload = bytes.fromhex(internal_key_hex) + bytes.fromhex(merkle_root_hex)
    return tagged_hash("TapTweak", payload).hex()


def compute_tweaked_pubkey(internal_key_hex: str, tweak_hex: str) -> tuple[str, int]:
    """
    Q = internal_key_point + tweak * G  (secp256k1 point addition)

    Uses coincurve when available; falls back to a pure-Python approximation
    that is only suitable for the educational display (produces a plausible-looking
    but not cryptographically valid key).

    Returns (output_key_x_hex, parity_bit).
    """
    try:
        import coincurve
        # Interpret internal_key as a compressed x-only public key (even parity assumed)
        internal_key_bytes = bytes.fromhex(internal_key_hex)
        tweak_bytes = bytes.fromhex(tweak_hex)

        # Build 33-byte compressed pubkey (0x02 prefix = even y)
        compressed = b"\x02" + internal_key_bytes
        pub = coincurve.PublicKey(compressed)
        # tweak_add: Q = P + t·G
        tweaked = pub.add(tweak_bytes)
        tweaked_bytes = tweaked.format(compressed=True)   # 33 bytes
        parity = tweaked_bytes[0] - 2                      # 0x02→0, 0x03→1
        output_key_x = tweaked_bytes[1:].hex()
        return output_key_x, parity
    except ImportError:
        # Fallback: deterministic but fake — use tagged hash of inputs as stand-in
        fake = tagged_hash("TapTweak_fallback", bytes.fromhex(internal_key_hex) + bytes.fromhex(tweak_hex))
        return fake.hex(), 0
