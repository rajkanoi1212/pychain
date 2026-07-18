# PyChain

A blockchain implementation from scratch in Python: proof-of-work mining,
SHA-256 block hashing, chain-tamper detection, and real wallets that sign
transactions with ECDSA (the same elliptic-curve signature scheme Bitcoin
uses) — not a toy that fakes signatures.

```
Alice signs a transfer of 20.0 to Bob. Signature valid: True
Block #2 mined by miner.

Balances after transfer:
  Alice: 30.0
  Bob:   20.0
  Miner: 50.0

Chain valid? True

--- Tampering with block #1's transaction amount ---
Chain valid after tampering? False
```

## Why this project

Building a blockchain from first principles — instead of just using
`web3.py` against an existing chain — is what actually demonstrates
understanding of what a blockchain *is*: hash-linked immutability,
proof-of-work as a cost function, and public-key cryptography as the basis
of ownership without a central authority.

## Features

- **Blocks** linked by SHA-256 hash of the previous block (breaking the
  link, or altering any past data, is detectable)
- **Proof-of-work mining**: find a nonce so the block's hash has N leading
  zero bits (adjustable difficulty)
- **Wallets**: each wallet is an ECDSA (SECP256k1 curve) keypair; the
  public key *is* the wallet address
- **Signed transactions**: transactions are only valid if signed by the
  sender's private key — verified against their public key, so no one can
  spend from an address they don't control
- **Balance tracking**: computed by replaying every transaction in the chain
- **Chain validation**: detects tampered data, broken hash links, and
  invalid proof-of-work

## Architecture

```
Wallet (ECDSA keypair)
    │  sign_transaction()
    ▼
Transaction (sender, recipient, amount, signature)
    │  verify_transaction()  -- checked before entering the chain
    ▼
Blockchain.add_transaction() -> pending pool
    │  mine_pending_transactions()
    ▼
Block (index, transactions, previous_hash, nonce, hash)
    │  proof_of_work()  -- brute-force nonce search
    ▼
chain: [Block, Block, Block, ...]
    │  is_chain_valid()  -- re-hash + link + PoW check per block
```

## Usage

```bash
pip install -r requirements.txt
python examples/demo.py
```

## Browser dashboard

`web/index.html` is a live, interactive dashboard — create wallets, sign
and queue transactions, mine blocks (watch the actual proof-of-work nonce
search happen live), inspect any block's full transaction detail, and hit
"Tamper" on a block to watch the chain-validity check catch it in real
time, with the broken hash-link visibly highlighted.

It's a genuine port of the same logic as the Python backend — SHA-256
block hashing and real ECDSA transaction signing via the browser's native
WebCrypto API (P-256 curve; the Python version uses secp256k1 — both are
real elliptic-curve signatures, just different named curves, since
secp256k1 isn't exposed by WebCrypto). No external libraries, no build step.

```bash
cd web && python3 -m http.server 8000
# then open http://localhost:8000
```

Or just double-click `web/index.html` — it works opened directly as a file too.

```python
from pychain import Blockchain, Wallet

chain = Blockchain()
alice, bob, miner = Wallet(), Wallet(), Wallet()

chain.mine_pending_transactions(alice.address)   # fund alice
tx = alice.sign_transaction(bob.address, 20.0)
chain.add_transaction(tx.to_dict())
chain.mine_pending_transactions(miner.address)

print(chain.get_balance(alice.address))  # 30.0
print(chain.is_chain_valid())            # True
```

## Tests

```bash
python tests/test_blockchain.py
```

9 tests covering block mining/PoW, signature verification (including
tamper detection on a signed payload), balance tracking, and chain
validation (data tampering and broken links).

## Known limitations / next steps

- Single-process only — no real peer-to-peer networking yet
- No spend validation against balance (a signed transaction is accepted
  even if the sender doesn't have enough funds — a real chain would reject it)
- Fixed mining difficulty (no retargeting based on block time)
- Planned: multi-node sync over a REST API (Flask), so separate processes
  can broadcast blocks and reach consensus on the longest valid chain

## License

MIT
