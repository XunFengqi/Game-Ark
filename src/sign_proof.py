import sys
import io
import json
import os
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

# Ensure UTF-8 output for console
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ==========================================
# [SYSTEM] Path Configuration
# ==========================================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)
OUTPUT_DIR = os.path.join(ROOT_DIR, "output")

# File Paths
PROOF_PATH = os.path.join(OUTPUT_DIR, "proof.json")
SIGNED_PATH = os.path.join(OUTPUT_DIR, "signed_proof.json")
PRIV_KEY_PATH = os.path.join(OUTPUT_DIR, "private_key.pem")
PUB_KEY_PATH = os.path.join(OUTPUT_DIR, "public_key.pem")

# Ensure output directory exists
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# ==========================================
# [CRYPTO] Key Management
# ==========================================

def load_or_generate_keys():
    """
    Load existing RSA private key or generate a new pair if none exists.
    Persistence is crucial for identity consistency.
    """
    if os.path.exists(PRIV_KEY_PATH):
        print(f"[CRYPTO] Loading existing private key from: {PRIV_KEY_PATH}")
        with open(PRIV_KEY_PATH, "rb") as key_file:
            private_key = serialization.load_pem_private_key(
                key_file.read(),
                password=None
            )
    else:
        print("[CRYPTO] Generating new RSA-2048 Key Pair...")
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048
        )
        
        # Serialize and save private key
        pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        with open(PRIV_KEY_PATH, "wb") as f:
            f.write(pem)
        print(f"[CRYPTO] Private key saved securely to: {PRIV_KEY_PATH}")

    # Generate public key from private key
    public_key = private_key.public_key()
    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    with open(PUB_KEY_PATH, "wb") as f:
        f.write(pub_pem)
        
    return private_key

# ==========================================
# [EXECUTION] Main Process
# ==========================================

print("[SYSTEM] Initializing Digital Signature Protocol...")

# 1. Key Initialization
private_key = load_or_generate_keys()

# 2. Load Data Payload
if not os.path.exists(PROOF_PATH):
    print(f"[FATAL] Source file not found: {PROOF_PATH}")
    print("        Please run 'src/main.py' first.")
    sys.exit(1)

try:
    with open(PROOF_PATH, "r", encoding="utf-8") as f:
        original_data = json.load(f)
        
    # Canonicalize JSON (Strict sorting for consistent hashing)
    print("[IO] Serializing data payload for signing...")
    data_bytes = json.dumps(
        original_data, 
        sort_keys=True, 
        ensure_ascii=False
    ).encode('utf-8')
    
except Exception as e:
    print(f"[FATAL] Data load error: {str(e)}")
    sys.exit(1)

# 3. Compute Signature (SHA256 + RSA-PSS)
print("[CRYPTO] Computing RSA-2048 signature (PSS Padding)...")
signature = private_key.sign(
    data_bytes,
    padding.PSS(
        mgf=padding.MGF1(hashes.SHA256()),
        salt_length=padding.PSS.MAX_LENGTH
    ),
    hashes.SHA256()
)

# 4. Construct Final Certificate
final_certificate = {
    "metadata": {
        "algorithm": "RSA-2048",
        "hash": "SHA-256",
        "padding": "PSS",
        "timestamp": original_data["certificate"]["issue_date"]
    },
    "signature": signature.hex(),
    "data": original_data
}

# 5. Save Artifact
with open(SIGNED_PATH, "w", encoding="utf-8") as f:
    json.dump(final_certificate, f, indent=4, ensure_ascii=False)

print(f"[SUCCESS] Signed Certificate generated: {SIGNED_PATH}")
print("[NEXT OP] Launch 'index.html' via Live Server to visualize assets.")