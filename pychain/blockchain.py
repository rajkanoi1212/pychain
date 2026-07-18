"""
Core blockchain data structures: Block and Blockchain.

Each Block bundles a list of Transactions, links to the previous block via
its hash, and is "mined" via simple proof-of-work (find a nonce such that
the block's hash has N leading zero bits).
"""

import hashlib
import json
import time
from dataclasses import dataclass, field


@dataclass
class Block:
    index: int
    timestamp: float
    transactions: list          # list of Transaction.to_dict()
    previous_hash: str
    nonce: int = 0
    hash: str = ""

    def compute_hash(self) -> str:
        """Hash everything except the stored hash itself."""
        block_data = {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
        }
        block_string = json.dumps(block_data, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()


class Blockchain:
    DIFFICULTY = 4  # number of leading zeros required in a valid hash
    MINING_REWARD = 50.0

    def __init__(self):
        self.chain: list[Block] = []
        self.pending_transactions: list[dict] = []
        self._create_genesis_block()

    def _create_genesis_block(self):
        genesis = Block(index=0, timestamp=time.time(), transactions=[],
                         previous_hash="0" * 64)
        genesis.hash = genesis.compute_hash()
        self.chain.append(genesis)

    @property
    def last_block(self) -> Block:
        return self.chain[-1]

    # --- transactions ---

    def add_transaction(self, transaction_dict: dict):
        """Queue a (already-verified) transaction for the next block."""
        self.pending_transactions.append(transaction_dict)

    # --- mining (proof-of-work) ---

    def proof_of_work(self, block: Block) -> str:
        """Increment nonce until the block's hash has DIFFICULTY leading zeros."""
        target = "0" * self.DIFFICULTY
        block.nonce = 0
        computed_hash = block.compute_hash()
        while not computed_hash.startswith(target):
            block.nonce += 1
            computed_hash = block.compute_hash()
        return computed_hash

    def mine_pending_transactions(self, miner_address: str) -> Block:
        """Mine a new block with all pending transactions, rewarding the miner."""
        reward_tx = {
            "sender": "network",
            "recipient": miner_address,
            "amount": self.MINING_REWARD,
            "signature": None,
        }
        transactions = self.pending_transactions + [reward_tx]

        new_block = Block(
            index=self.last_block.index + 1,
            timestamp=time.time(),
            transactions=transactions,
            previous_hash=self.last_block.hash,
        )
        new_block.hash = self.proof_of_work(new_block)

        self.chain.append(new_block)
        self.pending_transactions = []
        return new_block

    # --- balances ---

    def get_balance(self, address: str) -> float:
        balance = 0.0
        for block in self.chain:
            for tx in block.transactions:
                if tx["recipient"] == address:
                    balance += tx["amount"]
                if tx["sender"] == address:
                    balance -= tx["amount"]
        return balance

    # --- validation ---

    def is_chain_valid(self, chain: list[Block] = None) -> bool:
        chain = chain if chain is not None else self.chain

        for i in range(1, len(chain)):
            current = chain[i]
            previous = chain[i - 1]

            if current.hash != current.compute_hash():
                return False  # block was tampered with
            if current.previous_hash != previous.hash:
                return False  # chain link broken
            if not current.hash.startswith("0" * self.DIFFICULTY):
                return False  # invalid proof-of-work

        return True
