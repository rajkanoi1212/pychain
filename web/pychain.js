/* PyChain browser core — mirrors blockchain.py / wallet.py.
   Uses the browser's native SubtleCrypto for real SHA-256 hashing and real
   ECDSA signing (P-256 curve — the Python backend uses secp256k1; both are
   genuine elliptic-curve signatures, just different named curves, since
   secp256k1 isn't exposed by SubtleCrypto). */

const DIFFICULTY = 3; // leading zero hex chars required (kept low so mining is instant in-browser)
const MINING_REWARD = 50;

async function sha256Hex(str) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(str));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
}

function bufToHex(buf) { return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join(""); }
function hexToBuf(hex) { const arr = new Uint8Array(hex.length / 2); for (let i = 0; i < arr.length; i++) arr[i] = parseInt(hex.substr(i * 2, 2), 16); return arr.buffer; }

class Block {
  constructor(index, transactions, previousHash) {
    this.index = index;
    this.timestamp = Date.now();
    this.transactions = transactions;
    this.previousHash = previousHash;
    this.nonce = 0;
    this.hash = null;
  }
  payload() {
    return JSON.stringify({
      index: this.index, timestamp: this.timestamp,
      transactions: this.transactions, previousHash: this.previousHash, nonce: this.nonce,
    });
  }
  async computeHash() { return sha256Hex(this.payload()); }
}

class Wallet {
  constructor(label) { this.label = label; this.keyPair = null; this.address = null; }
  async generate() {
    this.keyPair = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
    const raw = await crypto.subtle.exportKey("raw", this.keyPair.publicKey);
    this.address = bufToHex(raw);
    return this;
  }
  async signTransaction(recipient, amount) {
    const tx = { sender: this.address, recipient, amount, signature: null };
    const payload = JSON.stringify({ sender: tx.sender, recipient: tx.recipient, amount: tx.amount });
    const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, this.keyPair.privateKey, new TextEncoder().encode(payload));
    tx.signature = bufToHex(sig);
    return tx;
  }
}

async function verifyTransaction(tx) {
  if (tx.sender === "network") return true;
  if (!tx.signature) return false;
  try {
    const pubKey = await crypto.subtle.importKey("raw", hexToBuf(tx.sender), { name: "ECDSA", namedCurve: "P-256" }, true, ["verify"]);
    const payload = JSON.stringify({ sender: tx.sender, recipient: tx.recipient, amount: tx.amount });
    return await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, pubKey, hexToBuf(tx.signature), new TextEncoder().encode(payload));
  } catch (e) { return false; }
}

class Blockchain {
  constructor() { this.chain = []; this.pending = []; this.ready = this._initGenesis(); }
  async _initGenesis() {
    const genesis = new Block(0, [], "0".repeat(64));
    genesis.hash = await genesis.computeHash();
    this.chain.push(genesis);
  }
  get lastBlock() { return this.chain[this.chain.length - 1]; }

  addTransaction(tx) { this.pending.push(tx); }

  /* Mines a block, calling onNonceAttempt(nonce) periodically so the UI can
     animate the brute-force search rather than freezing on a tight loop. */
  async mine(minerAddress, onNonceAttempt) {
    const txs = [...this.pending, { sender: "network", recipient: minerAddress, amount: MINING_REWARD, signature: null }];
    const block = new Block(this.lastBlock.index + 1, txs, this.lastBlock.hash);
    const target = "0".repeat(DIFFICULTY);
    let hash = await block.computeHash();
    let attempts = 0;
    while (!hash.startsWith(target)) {
      block.nonce++;
      attempts++;
      if (attempts % 40 === 0 && onNonceAttempt) {
        onNonceAttempt(block.nonce);
        await new Promise(r => setTimeout(r, 0)); // yield to the UI thread
      }
      hash = await block.computeHash();
    }
    block.hash = hash;
    this.chain.push(block);
    this.pending = [];
    return block;
  }

  getBalance(address) {
    let bal = 0;
    for (const block of this.chain) for (const tx of block.transactions) {
      if (tx.recipient === address) bal += tx.amount;
      if (tx.sender === address) bal -= tx.amount;
    }
    return bal;
  }

  /* Returns per-block validity (not just a single boolean) so the UI can
     show exactly where a chain breaks. */
  async validate() {
    const results = [];
    for (let i = 0; i < this.chain.length; i++) {
      if (i === 0) { results.push(true); continue; }
      const block = this.chain[i], prev = this.chain[i - 1];
      const recomputed = await block.computeHash();
      const hashOk = recomputed === block.hash;
      const linkOk = block.previousHash === prev.hash;
      const powOk = block.hash.startsWith("0".repeat(DIFFICULTY));
      results.push(hashOk && linkOk && powOk);
    }
    return results;
  }
}
