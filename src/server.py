# File: server.py

import socket
import json
import os
import pandas as pd
import time
import base64
import encryption_utils as eu
import paillier_ops as paillier

# --- Configuration ---
HOST = '172.20.10.3'
PORT = 65432
DATA_DIR = 'data'
PATIENT_REQUESTS_CSV = os.path.join(DATA_DIR, 'patient_requests.csv')
DOCTOR_REQUESTS_CSV = os.path.join(DATA_DIR, 'doctor_requests.csv')
LAB_REPORTS_CSV = os.path.join(DATA_DIR, 'lab_reports.csv')
PATIENT_MESSAGES_CSV = os.path.join(DATA_DIR, 'patient_messages.csv')

MODEL_PATHS = {
    "Disease Risk Stratification": 'models/disease_risk_model.json',
    "Mental Health Check": 'models/mental_health_model.json',
    "Cancer Check": 'models/cancer_check_model.json',
    "Genomic Disease Susceptibility": 'models/genomic_disease_model.json'
}

# --- Load Server Keys ---
try:
    rsa_priv_key_server = eu.load_rsa_private_key('server_rsa.priv')
    rsa_pub_key_client = eu.load_rsa_public_key('client_rsa.pub')
    paillier_pub_key, _ = eu.load_paillier_keys()
    print("🔑 Server-side keys loaded successfully.")
except FileNotFoundError:
    print("❌ ERROR: Keys not found. Please run 'encryption_utils.py' first.")
    exit()

def init_csv(filepath, columns):
    """Initializes a CSV file with headers if it doesn't exist."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    if not os.path.exists(filepath):
        pd.DataFrame(columns=columns).to_csv(filepath, index=False)

# --- Server Logic ---
def process_request(request_data):
    """Processes the decrypted request from a client and returns a response."""
    role = request_data.get('role')
    action = request_data.get('action')

    # PATIENT ACTIONS
    if role == 'patient':
        if action == 'request_test':
            df = pd.read_csv(PATIENT_REQUESTS_CSV)
            new_id = (df['request_id'].max() + 1) if not df.empty else 1
            new_request = pd.DataFrame([{'request_id': new_id, 'patient_id': request_data['patient_id'], 'request_type': request_data['request_type'], 'timestamp': time.time(), 'is_addressed': False}])
            df = pd.concat([df, new_request], ignore_index=True)
            df.to_csv(PATIENT_REQUESTS_CSV, index=False)
            return {"status": "success", "message": "Request submitted successfully."}
        elif action == 'view_messages':
            df = pd.read_csv(PATIENT_MESSAGES_CSV)
            messages = df[df['patient_id'] == request_data['patient_id']].to_dict('records')
            return {"status": "success", "data": messages}

    # DOCTOR ACTIONS
    elif role == 'doctor':
        if action == 'view_patient_requests':
            df = pd.read_csv(PATIENT_REQUESTS_CSV)
            pending = df[df['is_addressed'] == False].to_dict('records')
            return {"status": "success", "data": pending}
        elif action == 'request_lab_work':
            req_id = int(request_data['patient_request_id'])
            df_patient = pd.read_csv(PATIENT_REQUESTS_CSV)
            if req_id not in df_patient['request_id'].values:
                return {"status": "error", "message": "Patient request ID not found."}
            patient_req_data = df_patient[df_patient['request_id'] == req_id].iloc[0]
            df_patient.loc[df_patient['request_id'] == req_id, 'is_addressed'] = True
            df_patient.to_csv(PATIENT_REQUESTS_CSV, index=False)

            df_doctor = pd.read_csv(DOCTOR_REQUESTS_CSV)
            new_id = (df_doctor['doctor_request_id'].max() + 1) if not df_doctor.empty else 1
            new_request = pd.DataFrame([{'doctor_request_id': new_id, 'patient_request_id': req_id, 'patient_id': patient_req_data['patient_id'], 'request_type': patient_req_data['request_type'], 'doctor_name': request_data['doctor_name'], 'is_complete': False}])
            df_doctor = pd.concat([df_doctor, new_request], ignore_index=True)
            df_doctor.to_csv(DOCTOR_REQUESTS_CSV, index=False)
            return {"status": "success", "message": "Lab work requested."}
        elif action == 'view_lab_reports':
            df = pd.read_csv(LAB_REPORTS_CSV)
            return {"status": "success", "data": df.to_dict('records')}
        elif action == 'send_message':
            new_message = pd.DataFrame([{'patient_id': request_data['patient_id'], 'doctor_name': request_data['doctor_name'], 'message': request_data['message']}])
            pd.concat([pd.read_csv(PATIENT_MESSAGES_CSV), new_message]).to_csv(PATIENT_MESSAGES_CSV, index=False)
            return {"status": "success", "message": "Message sent."}

    # LAB ASSISTANT ACTIONS
    elif role == 'lab_assistant':
        if action == 'view_doctor_requests':
            df = pd.read_csv(DOCTOR_REQUESTS_CSV)
            pending = df[df['is_complete'] == False].to_dict('records')
            return {"status": "success", "data": pending}
        elif action == 'upload_lab_results':
            doc_req_id = int(request_data['doctor_request_id'])
            df_doctor = pd.read_csv(DOCTOR_REQUESTS_CSV)
            if doc_req_id not in df_doctor['doctor_request_id'].values:
                return {"status": "error", "message": "Doctor request ID not found."}

            deserialized_data = {k: paillier.deserialize_encrypted_number(paillier_pub_key, v) for k, v in request_data['paillier_data'].items()}
            encrypted_result = paillier.perform_prediction(deserialized_data, MODEL_PATHS[request_data['request_type']])

            df_doctor.loc[df_doctor['doctor_request_id'] == doc_req_id, 'is_complete'] = True
            df_doctor.to_csv(DOCTOR_REQUESTS_CSV, index=False)

            patient_id = df_doctor[df_doctor['doctor_request_id'] == doc_req_id].iloc[0]['patient_id']
            new_report = pd.DataFrame([{"patient_id": patient_id, "request_type": request_data['request_type'], "result": json.dumps(paillier.serialize_encrypted_number(encrypted_result))}])
            pd.concat([pd.read_csv(LAB_REPORTS_CSV), new_report]).to_csv(LAB_REPORTS_CSV, index=False)
            return {"status": "success", "message": "Lab results uploaded securely."}

    return {"status": "error", "message": "Invalid role or action."}

def handle_client(conn, addr):
    print(f"Connected by {addr}")
    with conn:
        response_payload = {}
        try:
            incoming_bytes = conn.recv(8192)
            if not incoming_bytes: return

            wrapper = json.loads(incoming_bytes.decode('utf-8'))
            protocol = wrapper.get('protocol')

            request_payload = {}
            if protocol == 'standard':
                ciphertext_bytes = base64.b64decode(wrapper['payload_encrypted'])
                request_payload = json.loads(eu.rsa_decrypt(ciphertext_bytes, rsa_priv_key_server))
            elif protocol == 'hybrid':
                metadata_bytes = base64.b64decode(wrapper['metadata_encrypted'])
                request_payload = json.loads(eu.rsa_decrypt(metadata_bytes, rsa_priv_key_server))
                request_payload['paillier_data'] = wrapper['paillier_data']
            else:
                raise ValueError("Unknown protocol")

            response_payload = process_request(request_payload)

        except Exception as e:
            print(f"An error occurred while handling client {addr}: {e}")
            response_payload = {"status": "error", "message": f"An unexpected server error occurred: {type(e).__name__}"}

        finally:
            response_wrapper = {}
            if response_payload.get('data'): # Check for large data payload to send
                large_data = response_payload.pop('data')
                encrypted_metadata = eu.rsa_encrypt(json.dumps(response_payload), rsa_pub_key_client)
                response_wrapper = {'protocol': 'hybrid', 'metadata_encrypted': base64.b64encode(encrypted_metadata).decode('utf-8'), 'data_plaintext': large_data}
            else: # Send as a standard, fully encrypted payload
                encrypted_payload = eu.rsa_encrypt(json.dumps(response_payload), rsa_pub_key_client)
                response_wrapper = {'protocol': 'standard', 'payload_encrypted': base64.b64encode(encrypted_payload).decode('utf-8')}

            conn.sendall(json.dumps(response_wrapper).encode('utf-8'))

def main():
    init_csv(PATIENT_REQUESTS_CSV, ['request_id', 'patient_id', 'request_type', 'timestamp', 'is_addressed'])
    init_csv(DOCTOR_REQUESTS_CSV, ['doctor_request_id', 'patient_request_id', 'patient_id', 'request_type', 'doctor_name', 'is_complete'])
    init_csv(LAB_REPORTS_CSV, ['patient_id', 'request_type', 'result'])
    init_csv(PATIENT_MESSAGES_CSV, ['patient_id', 'doctor_name', 'message'])

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT))
        s.listen()
        print(f"Server listening on {HOST}:{PORT}")
        while True:
            conn, addr = s.accept()
            handle_client(conn, addr)

if __name__ == "__main__":
    main()

