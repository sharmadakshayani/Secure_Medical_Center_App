# File: hosp_app.py

import socket
import json
import base64
import encryption_utils as eu
import paillier_ops as paillier
import math

# --- Configuration ---
HOST = '172.20.10.2'
PORT = 65432
DATA_REQUIREMENTS = {
    "Disease Risk Stratification": ['age', 'sex', 'trestbps', 'chol'],
    "Mental Health Check": ['Age', 'Gender'],
    "Cancer Check": ['radius_mean', 'texture_mean', 'perimeter_mean', 'area_mean'],
    "Genomic Disease Susceptibility": ['totChol', 'sysBP', 'glucose', 'age']
}
PROMPTS = {
    'age': "Enter age", 'sex': "Enter sex (0=F, 1=M)", 'trestbps': "Enter resting BP (e.g., 120)", 'chol': "Enter cholesterol (e.g., 200)",
    'Age': "Enter Age", 'Gender': "Enter Gender (0=F, 1=M, 0.5=Other)", 'radius_mean': "Enter radius_mean", 'texture_mean': "Enter texture_mean",
    'perimeter_mean': "Enter perimeter_mean", 'area_mean': "Enter area_mean", 'totChol': "Enter total cholesterol",
    'sysBP': "Enter systolic BP", 'glucose': "Enter glucose"
}

def sigmoid(x):
    return 1 / (1 + math.exp(-x))


# --- Load Client Keys ---
try:
    rsa_pub_key_server = eu.load_rsa_public_key('server_rsa.pub')
    rsa_priv_key_client = eu.load_rsa_private_key('client_rsa.priv')
    paillier_pub_key, paillier_priv_key = eu.load_paillier_keys()
    print("🔑 Client-side keys loaded successfully.")
except FileNotFoundError:
    print("❌ ERROR: Keys not found. Please run 'encryption_utils.py' first.")
    exit()

def send_request(request_data):
    """Sends a request to the server using the appropriate protocol and returns the response."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.connect((HOST, PORT))

            protocol = request_data.get('protocol', 'standard')
            wrapper = {'protocol': protocol}

            if protocol == 'hybrid':
                metadata = {k: v for k, v in request_data.items() if k not in ['paillier_data', 'protocol']}
                encrypted_metadata = eu.rsa_encrypt(json.dumps(metadata), rsa_pub_key_server)
                wrapper['metadata_encrypted'] = base64.b64encode(encrypted_metadata).decode('utf-8')
                wrapper['paillier_data'] = request_data['paillier_data']
            else:
                encrypted_payload = eu.rsa_encrypt(json.dumps(request_data), rsa_pub_key_server)
                wrapper['payload_encrypted'] = base64.b64encode(encrypted_payload).decode('utf-8')

            s.sendall(json.dumps(wrapper).encode('utf-8'))

            response_wrapper_bytes = s.recv(8192)
            if not response_wrapper_bytes: return {"status": "error", "message": "No response"}

            response_wrapper = json.loads(response_wrapper_bytes.decode('utf-8'))
            response_protocol = response_wrapper.get('protocol')

            if response_protocol == 'hybrid':
                encrypted_metadata = base64.b64decode(response_wrapper['metadata_encrypted'])
                response_data = json.loads(eu.rsa_decrypt(encrypted_metadata, rsa_priv_key_client))
                response_data['data'] = response_wrapper['data_plaintext'] # Re-attach large data
                return response_data
            else: # Standard protocol
                encrypted_payload = base64.b64decode(response_wrapper['payload_encrypted'])
                return json.loads(eu.rsa_decrypt(encrypted_payload, rsa_priv_key_client))

        except ConnectionRefusedError:
            return {"status": "error", "message": "Connection refused. Is the server running?"}
        except Exception as e:
            return {"status": "error", "message": f"An error occurred: {e}"}

# --- Role-based Menus ---
def patient_menu():
    patient_id = input("Enter your Patient ID: ")
    while True:
        print(f"\n--- 🏥 Patient Portal (ID: {patient_id}) ---")
        options = { "1": "Disease Risk Stratification", "2": "Mental Health Check", "3": "Cancer Check", "4": "Genomic Disease Susceptibility"}
        for k, v in options.items(): print(f"[{k}] {v}")
        print("[5] View Messages\n[6] Back to Main Menu")
        choice = input("Select an option: ")

        if choice in options:
            response = send_request({"role": "patient", "action": "request_test", "patient_id": patient_id, "request_type": options[choice]})
            print(f"Server Response: {response.get('message', 'An error occurred.')}")
        elif choice == '5':
            response = send_request({"role": "patient", "action": "view_messages", "patient_id": patient_id})
            if response.get("status") == "success" and response.get("data"):
                print("\n--- 📬 Your Messages ---")
                for msg in response["data"]: print(f"  - From Dr. {msg['doctor_name']}: \"{msg['message']}\"")
            else: print("--- No new messages. ---")
        elif choice == '6': return
        else: print("Invalid option.")

def doctor_menu():
    doctor_name = input("Enter your Name, Dr.: ")
    while True:
        print(f"\n--- 👨‍⚕️ Doctor Portal (Dr. {doctor_name}) ---")
        print("[1] View Patient Requests\n[2] Request Lab Work\n[3] View Lab Reports\n[4] Send Message\n[5] Back to Main Menu")
        choice = input("Select an option: ")

        if choice == '1':
            response = send_request({"role": "doctor", "action": "view_patient_requests"})
            if response.get("status") == "success" and response.get("data"):
                print("\n--- 📝 Pending Patient Requests ---")
                for req in response["data"]: print(f"  - Request ID: {req['request_id']}, Patient ID: {req['patient_id']}, Type: {req['request_type']}")
            else: print("--- No pending patient requests. ---")
        elif choice == '2':
            req_id = input("Enter Patient Request ID to order lab work for: ")
            response = send_request({"role": "doctor", "action": "request_lab_work", "patient_request_id": req_id, "doctor_name": doctor_name})
            print(f"Server Response: {response.get('message', 'An error occurred.')}")
        elif choice == '3':
            response = send_request({"role": "doctor", "action": "view_lab_reports"})
            if response.get("status") == "success" and response.get("data"):
                print("\n--- 🔬 Completed Lab Reports ---")
                for report in response["data"]:
                    try:
                        enc_result = paillier.deserialize_encrypted_number(paillier_pub_key, json.loads(report['result']))
                        decrypted_result = paillier_priv_key.decrypt(enc_result)
                        decrypted_result = sigmoid(decrypted_result)
                        print(f"  - Patient ID: {report['patient_id']}, Test: {report['request_type']}, Result: {decrypted_result:.4f} (Risk Score)")
                        if decrypted_result > 0.5:
                            print("patient not at risk")
                        else:
                            print("Contact doc immediately!!!")
                    except: print(f"  - Patient ID: {report['patient_id']}, Test: {report['request_type']}, Result: [Could not decrypt]")
            else: print("--- No completed lab reports. ---")
        elif choice == '4':
            patient_id = input("Enter Patient ID to message: ")
            message = input("Enter your message: ")
            response = send_request({"role": "doctor", "action": "send_message", "patient_id": patient_id, "doctor_name": doctor_name, "message": message})
            print(f"Server Response: {response.get('message', 'An error occurred.')}")
        elif choice == '5': return
        else: print("Invalid option.")

def lab_assistant_menu():
    while True:
        print("\n--- 🔬 Lab Assistant Portal ---")
        print("[1] View Doctor Requests\n[2] Upload Lab Results\n[3] Back to Main Menu")
        choice = input("Select an option: ")

        if choice == '1':
            response = send_request({"role": "lab_assistant", "action": "view_doctor_requests"})
            if response.get("status") == "success" and response.get("data"):
                print("\n--- 📋 Pending Lab Work Requests ---")
                for req in response["data"]: print(f"  - Doctor Request ID: {req['doctor_request_id']}, Patient ID: {req['patient_id']}, Type: {req['request_type']}")
            else: print("--- No pending lab work requests. ---")
        elif choice == '2':
            req_id = input("Enter Doctor Request ID to conduct work for: ")
            req_type = input("Confirm the request type (e.g., Cancer Check): ")
            if req_type not in DATA_REQUIREMENTS:
                print("Error: Invalid request type specified.")
                continue
            try:
                encrypted_data = {}
                print(f"--- Enter data for '{req_type}' ---")
                for feature in DATA_REQUIREMENTS[req_type]:
                    val = float(input(f"  {PROMPTS.get(feature, feature)}: "))
                    encrypted_data[feature] = paillier.serialize_encrypted_number(paillier_pub_key.encrypt(val))
                response = send_request({"protocol": "hybrid", "role": "lab_assistant", "action": "upload_lab_results", "doctor_request_id": req_id, "request_type": req_type, "paillier_data": encrypted_data})
                print(f"Server Response: {response.get('message', 'An error occurred.')}")
            except ValueError: print("Invalid input. Please enter numeric values.")
            except Exception as e: print(f"An error occurred: {e}")
        elif choice == '3': return
        else: print("Invalid option.")

if __name__ == "__main__":
    while True:
        print("\n--- Welcome to the Secure Hospital Application ---")
        print("[1] Patient\n[2] Doctor\n[3] Lab Assistant\n[4] Exit")
        role_choice = input("Select your role: ")
        if role_choice == '1': patient_menu()
        elif role_choice == '2': doctor_menu()
        elif role_choice == '3': lab_assistant_menu()
        elif role_choice == '4':
            print("Exiting application. Goodbye!")
            break
        else: print("Invalid role selected.")

