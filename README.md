#  Secure Medical Center Application

### Privacy-Preserving AI System using Homomorphic Encryption

---

##  Overview

This project is a **privacy-preserving healthcare system** that enables secure medical analysis using machine learning **without exposing sensitive patient data**.

It implements a **zero-trust architecture**, where:

* The computation server never sees plaintext data
* All predictions are performed directly on **encrypted inputs**

This project demonstrates how **cryptography + AI** can be combined to build secure, real-world systems.



##  Key Highlights

*  **Homomorphic Encryption (Paillier)** for ML on encrypted data
*  **RSA Digital Signatures** for secure inter-server communication
*  **Biometric Two-Factor Authentication (DeepFace)**
*  **Dual-Server Zero-Trust Architecture**
*  ML models trained for:

  * Disease Risk Prediction
  * Mental Health Analysis
  * Cancer Detection
  * Genomic Risk Assessment
*  Fully automated setup pipeline


## System Architecture

The system follows a **two-server model**:

### App Server (Client-Facing)

* Handles user authentication (password + face recognition)
* Encrypts user data using Paillier encryption
* Signs requests using RSA private key
* Decrypts final results before displaying


### Main Server (Computation Server)

* Receives only **encrypted data**
* Verifies request authenticity using RSA signatures
* Performs ML predictions on encrypted inputs
* Returns encrypted results


## End-to-End Workflow

1. User logs in using **password + face authentication**
2. Input data is **encrypted on App Server**
3. Request is **digitally signed (RSA)**
4. Encrypted data is sent to Main Server
5. Main Server performs **ML inference on encrypted data**
6. Encrypted result is returned
7. App Server decrypts and displays result


## Machine Learning Details

* Model: **Logistic Regression**
* Training:

  * Data is first encrypted
  * Decrypted in a trusted environment for training
* Inference:

  * Performed **directly on encrypted data** using Paillier properties


##  Security Features

| Feature                 | Description                            |
| ----------------------- | -------------------------------------- |
| Homomorphic Encryption  | Enables computation without decryption |
| RSA Signatures          | Ensures request authenticity           |
| Zero-Trust Architecture | Server never accesses plaintext data   |
| Biometric 2FA           | Face + password authentication         |
| Session Security        | Secure session handling using Flask    |


##  Tech Stack

### Backend

* Python
* Flask

### Machine Learning

* Scikit-learn

### Cryptography

* Paillier Homomorphic Encryption (`phe` library)
* RSA (cryptography library)

### Authentication

* DeepFace (Face Recognition)
* OpenCV

### Others

* Pandas, NumPy

## 📁 Project Structure

```
secure-medical-center/
│
├── app/                # Frontend + authentication server
├── server/             # Main computation server
├── encryption/         # Cryptographic utilities
├── ml/                 # Model training & dataset encryption
│
├── datasets/           # Raw datasets
├── models/             # Trained ML models
│
├── data/               # Generated user data (ignored in Git)
├── keys/               # Cryptographic keys (ignored)
├── encrypted_data/     # Encrypted datasets (ignored)
│
├── index.html
├── run.bat
├── requirements.txt
└── README.md
```


## ⚙️ Setup & Execution

###  Step 1: Clone Repository

```bash
git clone https://github.com/your-username/secure-medical-center.git
cd secure-medical-center
```

---

###  Step 2: Create Virtual Environment

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
```

---

###  Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

---

###  Step 4: Generate Cryptographic Keys

```bash
python -m encryption.encryption_utils
```

---

###  Step 5: Encrypt Datasets

```bash
python -m ml.encrypt_datasets
```

---

###  Step 6: Train Models

```bash
python -m ml.train_models
```

---

###  Step 7: Start Servers

#### Start Main Server

```bash
python -m server.main_server
```

#### Start App Server (new terminal)

```bash
python -m app.app
```

---

###  Step 8: Open Application

```
http://127.0.0.1:5000
```

---

##  Important Notes

*  **Keys are NOT stored in the repository**
  → Generated locally for security

*  **Encrypted data and user data are excluded**
  → Generated during runtime

*  Ensure `datasets/` folder is present before running

##  Sample Use Cases

* Secure disease risk prediction
* Privacy-preserving mental health analysis
* Encrypted medical data processing
* Secure doctor-patient-lab workflow

##  Future Improvements

* Fully Homomorphic Encryption (FHE) support
* Cloud deployment (AWS/GCP)
* Database integration (PostgreSQL)
* Role-based dashboards with modern UI
* Performance optimization for encrypted inference

##  Key Learning Outcomes

* Designing secure distributed systems
* Applying cryptography in real-world applications
* Integrating ML with encryption
* Building scalable backend architectures

