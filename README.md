# Medical Centre Scheme (Work-in-Progress)

**CURRENT STATUS:** ⚠️ This is an incomplete project. It is currently in active development.

## About The Project

This project is a proof-of-concept for a secure medical system with three primary roles: Patient, Doctor, and Lab Assistant. The core goal is to demonstrate privacy-preserving machine learning, where ML models are trained and run on **encrypted patient data**.

The system is built in Python and uses Flask, sockets, and various encryption libraries.

## System Roles

* **Patient**: Can register and access a menu of services (e.g., Disease Risk Stratification, Mental Health Check).
* **Doctor**: Attends patients, reviews requests, requests lab work, and provides prescriptions based on encrypted ML model predictions.
* **Lab Assistant**: Handles lab tasks (e.g., blood tests, sentimental analysis), collects data, performs tests, and uploads results to the doctor.

## Key Features (Implemented & Planned)

The main application (`hosp_app.py`) integrates three modules: `patient_helper`, `doctor_helper`, and `lab_helper`.

* **Privacy-Preserving ML**: The server trains ML models on encrypted data. When a doctor requests a prediction, the server performs the prediction on the encrypted data and sends the encrypted result back.
* **Encryption**: Uses Paillier (in `paillier_ops.py`) and other methods (in `encryption_utils.py`) to secure data.
* **Modular Code**:
    * `train_models.py`: Script for training the ML models.
    * `encrypt_datasets.py`: Script to prepare and encrypt raw datasets.
    * `server.py` & `client.py`: Core logic for communication.

## Future Improvements / To-Do List

- [ ] Implement a full UI (User Interface).
- [ ] Add OTP (One-Time Password) for security.
- [ ] Refine and integrate all helper modules.
- [ ] Finalize the "Disease Risk Stratification" feature.
- [ ] Finalize the "Mental Health Check" feature.

## How to Run (Development)

1.  Clone this repository:
    `https://github.com/sharmadakshayani/Secure_Medical_Center_App.git`

2.  Navigate to the project directory:
    `cd Secure_Medical_Center_App`

3.  Create and activate a Python virtual environment:
    `python -m venv .venv`
    `source .venv/bin/activate` (or `.\.venv\Scripts\activate` on Windows)

4.  Install the required packages:
    `pip install -r requirements.txt`

5.  **Important:** This project requires several data folders that are not on GitHub for security and privacy. You must create them manually inside the `src/` folder:
    * `src/data/`
    * `src/encrypted_data/`
    * `src/keys/` (and generate your own encryption keys)
    * `src/models/`
    * `src/server_data/`

6.  Run the model training script:
    `python src/train_models.py`

7.  Run the main application:
    `python src/hosp_app.py`
