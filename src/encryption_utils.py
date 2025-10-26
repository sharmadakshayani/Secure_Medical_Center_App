# File: encryption_utils.py

import os
import json
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.backends import default_backend
from phe import paillier

# --- Configuration ---
KEYS_DIR = 'keys'
RSA_KEY_SIZE = 2048
PAILLIER_KEY_SIZE = 1024


# --- Key Generation ---
def generate_and_save_rsa_keys(name):
    """Generates an RSA key pair and saves it to the keys directory."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=RSA_KEY_SIZE,
        backend=default_backend()
    )
    public_key = private_key.public_key()

    pem_priv = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    with open(os.path.join(KEYS_DIR, f'{name}_rsa.priv'), 'wb') as f:
        f.write(pem_priv)

    pem_pub = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    with open(os.path.join(KEYS_DIR, f'{name}_rsa.pub'), 'wb') as f:
        f.write(pem_pub)
    print(f"✅ Generated RSA keys for '{name}'.")

def generate_and_save_paillier_keys():
    """Generates a Paillier key pair and saves it."""
    public_key, private_key = paillier.generate_paillier_keypair(n_length=PAILLIER_KEY_SIZE)

    keys = {
        'public_key': {'n': public_key.n},
        'private_key': {'p': private_key.p, 'q': private_key.q}
    }
    with open(os.path.join(KEYS_DIR, 'paillier_keys.json'), 'w') as f:
        f.write(json.dumps(keys, indent=4))
    print("✅ Generated Paillier keys.")


# --- Key Loading ---
def load_rsa_public_key(filename):
    """Loads an RSA public key from a file."""
    filepath = os.path.join(KEYS_DIR, filename)
    with open(filepath, 'rb') as f:
        return serialization.load_pem_public_key(f.read(), backend=default_backend())

def load_rsa_private_key(filename):
    """Loads an RSA private key from a file."""
    filepath = os.path.join(KEYS_DIR, filename)
    with open(filepath, 'rb') as f:
        return serialization.load_pem_private_key(f.read(), password=None, backend=default_backend())

def load_paillier_keys():
    """Loads Paillier keys from the JSON file."""
    filepath = os.path.join(KEYS_DIR, 'paillier_keys.json')
    with open(filepath, 'r') as f:
        keys = json.load(f)
        pub_n = int(keys['public_key']['n'])
        priv_p = int(keys['private_key']['p'])
        priv_q = int(keys['private_key']['q'])

        public_key = paillier.PaillierPublicKey(n=pub_n)
        private_key = paillier.PaillierPrivateKey(public_key, p=priv_p, q=priv_q)
        return public_key, private_key


# --- Cryptographic Operations ---
def rsa_encrypt(message, public_key):
    """Encrypts a message using an RSA public key."""
    return public_key.encrypt(
        message.encode('utf-8'),
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )

def rsa_decrypt(ciphertext, private_key):
    """Decrypts a message using an RSA private key."""
    decrypted = private_key.decrypt(
        ciphertext,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return decrypted.decode('utf-8')


if __name__ == "__main__":
    os.makedirs(KEYS_DIR, exist_ok=True)
    print("--- 🔑 Generating Cryptographic Keys ---")
    generate_and_save_rsa_keys('server')
    generate_and_save_rsa_keys('client')
    generate_and_save_paillier_keys()
    print("\n✅ All keys have been generated and saved in the 'keys/' directory.")

