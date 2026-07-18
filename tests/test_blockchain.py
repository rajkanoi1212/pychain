import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pychain import Blockchain, Wallet, verify_transaction


def test_genesis_block():
    chain = Blockchain()
    assert len(chain.chain) == 1
    assert chain.chain[0].previous_hash == "0" * 64


def test_mining_produces_valid_pow():
    chain = Blockchain()
    miner = Wallet()
    block = chain.mine_pending_transactions(miner.address)
    assert block.hash.startswith("0" * chain.DIFFICULTY)
    assert block.hash == block.compute_hash()


def test_mining_reward_credited():
    chain = Blockchain()
    miner = Wallet()
    chain.mine_pending_transactions(miner.address)
    assert chain.get_balance(miner.address) == chain.MINING_REWARD


def test_wallet_signs_and_verifies():
    alice = Wallet()
    bob = Wallet()
    tx = alice.sign_transaction(bob.address, 10.0)
    assert verify_transaction(tx)


def test_tampered_signature_fails_verification():
    alice = Wallet()
    bob = Wallet()
    tx = alice.sign_transaction(bob.address, 10.0)
    tx.amount = 999.0  # change payload after signing
    assert not verify_transaction(tx)


def test_transfer_updates_balances():
    chain = Blockchain()
    alice = Wallet()
    bob = Wallet()
    miner = Wallet()

    chain.mine_pending_transactions(alice.address)  # fund alice
    tx = alice.sign_transaction(bob.address, 20.0)
    chain.add_transaction(tx.to_dict())
    chain.mine_pending_transactions(miner.address)

    assert chain.get_balance(alice.address) == 30.0
    assert chain.get_balance(bob.address) == 20.0


def test_chain_valid_initially():
    chain = Blockchain()
    miner = Wallet()
    chain.mine_pending_transactions(miner.address)
    chain.mine_pending_transactions(miner.address)
    assert chain.is_chain_valid()


def test_tampering_invalidates_chain():
    chain = Blockchain()
    miner = Wallet()
    chain.mine_pending_transactions(miner.address)
    chain.chain[1].transactions[0]["amount"] = 99999.0
    assert not chain.is_chain_valid()


def test_broken_link_invalidates_chain():
    chain = Blockchain()
    miner = Wallet()
    chain.mine_pending_transactions(miner.address)
    chain.mine_pending_transactions(miner.address)
    chain.chain[2].previous_hash = "f" * 64
    assert not chain.is_chain_valid()


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL {t.__name__}: {e}")
        except Exception as e:
            print(f"ERROR {t.__name__}: {e}")
    print(f"\n{passed}/{len(tests)} passed")
