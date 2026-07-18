"""
Wallet: generates an ECDSA keypair and uses it to sign/verify transactions.

The public key (hex-encoded) doubles as the wallet's "address". Signing
proves a transaction was authorized by whoever holds the private key,
without ever revealing that private key.
"""

import json
from dataclasses import dataclass, asdict

from ecdsa import SigningKey, VerifyingKey, SECP256k1, BadSignatureError


@dataclass
class Transaction:
    sender: str        # public key hex, or "network" for mining rewards
    recipient: str      # public key hex
    amount: float
    signature: str = None

    def to_dict(self, include_signature=True) -> dict:
        d = {"sender": self.sender, "recipient": self.recipient, "amount": self.amount}
        if include_signature:
            d["signature"] = self.signature
        return d

    def signing_payload(self) -> bytes:
        """The exact bytes that get signed / verified (excludes the signature itself)."""
        return json.dumps(self.to_dict(include_signature=False), sort_keys=True).encode()


class Wallet:
    def __init__(self):
        self._private_key = SigningKey.generate(curve=SECP256k1)
        self._public_key = self._private_key.get_verifying_key()

    @property
    def address(self) -> str:
        return self._public_key.to_string().hex()

    def sign_transaction(self, recipient_address: str, amount: float) -> Transaction:
        tx = Transaction(sender=self.address, recipient=recipient_address, amount=amount)
        signature = self._private_key.sign(tx.signing_payload())
        tx.signature = signature.hex()
        return tx


def verify_transaction(tx: Transaction) -> bool:
    """Check the signature matches the sender's claimed public key."""
    if tx.sender == "network":
        return True  # mining rewards aren't signed by anyone
    if not tx.signature:
        return False
    try:
        public_key = VerifyingKey.from_string(bytes.fromhex(tx.sender), curve=SECP256k1)
        return public_key.verify(bytes.fromhex(tx.signature), tx.signing_payload())
    except (BadSignatureError, ValueError):
        return False
