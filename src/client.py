# File: client.py

import socket
import json
import encryption_utils as eu

# --- Configuration ---
HOST = '172.20.10.2'
PORT = 65432
BUFFER_SIZE = 4096  # Increased buffer size for larger encrypted data

# --- Load RSA Keys ---
# In a real application, the client would have its own private key
# and the server's public key. For simplicity, we use one set.
try:
    private_key, public_key = eu.load_rsa_keys()
except FileNotFoundError:
    print("🔑 RSA keys not found. Generating new keys...")
    eu.generate_rsa_keys()
    private_key, public_key = eu.load_rsa_keys()

# --- Load Paillier Keys ---
try:
    paillier_pub_key, paillier_priv_key = eu.load_paillier_keys()
except FileNotFoundError:
    print("🔑 Paillier keys not found. Generating new keys...")
    eu.generate_paillier_keys()
    paillier_pub_key, paillier_priv_key = eu.load_paillier_keys()


def send_request(data):
    """
    Connects to the server, sends an encrypted request, and returns the response.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.connect((HOST, PORT))

            # Encrypt data based on its type
            if data.get('action') == 'upload_lab_results':
                # Paillier encrypts only the datapoints
                datapoints = data.get('datapoints', {})
                encrypted_datapoints = eu.encrypt_datapoints_paillier(datapoints, paillier_pub_key)
                data['datapoints'] = encrypted_datapoints

            # Use RSA for all communications
            message = json.dumps(data)
            encrypted_message = eu.encrypt_rsa(message, public_key)

            s.sendall(encrypted_message)

            # --- Receive and decrypt response ---
            encrypted_response = s.recv(BUFFER_SIZE)
            if not encrypted_response:
                return {"status": "error", "message": "No response from server."}

            decrypted_response_str = eu.decrypt_rsa(encrypted_response, private_key)
            response = json.loads(decrypted_response_str)

            # If the response contains a prediction, decrypt it
            if 'prediction' in response and response['prediction'] is not None:
                encrypted_pred = response['prediction']

                # The prediction from the server is a float, handle its decryption
                decrypted_pred = eu.decrypt_paillier_float(encrypted_pred, paillier_priv_key)
                response['prediction'] = decrypted_pred

            return response

        except ConnectionRefusedError:
            return {"status": "error", "message": "Connection refused. Is the server running?"}
        except Exception as e:
            return {"status": "error", "message": f"An unexpected error occurred: {e}"}


def check_patient_exists(patient_id):
    """Checks if a patient ID is registered with the server."""
    response = send_request({
        "role": "patient",
        "action": "check_existence",
        "patient_id": patient_id
    })
    return response.get('exists', False)


def get_service_type_for_request(lab_request_id):
    """Fetches the service type associated with a lab request ID."""
    response = send_request({
        "action": "get_service_type",
        "lab_request_id": lab_request_id
    })
    return response.get("service")
