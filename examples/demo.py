"""
Demo: create wallets, sign transactions, mine them into blocks, check
balances, and demonstrate that tampering invalidates the chain.

Run: python examples/demo.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pychain import Blockchain, Wallet, verify_transaction


def main():
    chain = Blockchain()

    alice = Wallet()
    bob = Wallet()
    miner = Wallet()

    print(f"Alice's address: {alice.address[:16]}...")
    print(f"Bob's address:   {bob.address[:16]}...")
    print()

    # Miner mines an empty block first just to earn some coins to work with.
    print("Mining initial block to fund Alice indirectly is skipped —")
    print("instead we mine a block crediting Alice via a signed genesis-style grant:\n")

    # Alice needs funds first — simulate a mined block rewarding Alice.
    chain.mine_pending_transactions(miner_address=alice.address)
    print(f"Block #{chain.last_block.index} mined. Alice's balance: {chain.get_balance(alice.address)}")

    # Alice signs a transaction sending 20 coins to Bob.
    tx = alice.sign_transaction(recipient_address=bob.address, amount=20.0)
    assert verify_transaction(tx), "signature should verify"
    print(f"\nAlice signs a transfer of 20.0 to Bob. Signature valid: {verify_transaction(tx)}")

    chain.add_transaction(tx.to_dict())
    chain.mine_pending_transactions(miner_address=miner.address)
    print(f"Block #{chain.last_block.index} mined by miner.")

    print(f"\nBalances after transfer:")
    print(f"  Alice: {chain.get_balance(alice.address)}")
    print(f"  Bob:   {chain.get_balance(bob.address)}")
    print(f"  Miner: {chain.get_balance(miner.address)}")

    print(f"\nChain valid? {chain.is_chain_valid()}")

    # Tamper with a transaction amount and show validation catches it.
    print("\n--- Tampering with block #1's transaction amount ---")
    chain.chain[1].transactions[0]["amount"] = 999999.0
    print(f"Chain valid after tampering? {chain.is_chain_valid()}")


if __name__ == "__main__":
    main()
