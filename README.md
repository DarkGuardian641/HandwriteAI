# HandwriteAI (CloudNotes AI)

A serverless, cloud-first application demonstrating **Cloud Computing with AI** on AWS.

Converts digital documents (PDF, DOCX, TXT) into realistic handwritten notebook notes, and extracts editable digital text from handwritten images using lightweight open-source OCR (TrOCR).

---

## 🌐 Live Cloud Deployment
Your application is deployed and live 24/7 on AWS:
👉 **[Open HandwriteAI Live Website](http://handwriteai-frontend-2026.s3-website.ap-south-1.amazonaws.com)**

*(You can also double-click [`Open_Live_Website.url`](Open_Live_Website.url) right in your project folder to open it instantly).*

---

## Architecture Overview
- **Frontend**: React + Vite (JS) + Tailwind CSS (Hosted on **AWS S3 Static Website Hosting**)
- **Storage**: **AWS S3** private bucket organized into `uploads/` and `outputs/`
- **Compute**: **AWS Lambda** (Python 3.11) with **Lambda Function URL** (Serverless REST API)
- **Monitoring**: **Amazon CloudWatch** logs and cost alarms

---

## Quickstart: One-Click Launchers

You can run the entire project with a single double-click:

- **`start_local.bat`**: Automatically starts both the local Python backend simulator (`http://localhost:8000`) and the React + Vite frontend (`http://localhost:5173`) in separate windows.
- **`start_cloud.bat`**: Loads your AWS credentials from `.env`, verifies AWS authentication, and gives you a menu to deploy/update the Lambda backend, deploy the frontend to S3, or open the live website.

---

## Quickstart: How to Run After Cloning

### 1. Prerequisites
- **Git**
- **Python 3.11+**
- **Node.js 18+** & npm
- *(Optional for cloud deployment)*: **AWS CLI** configured (`aws configure`)

---

### 2. Setup Backend

1. **Navigate to project root and create virtual environment**:
   ```bash
   python -m venv .venv
   ```

2. **Activate the virtual environment**:
   - **Windows (PowerShell)**:
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS**:
     ```bash
     source .venv/bin/activate
     ```

3. **Install dependencies**:
   ```bash
   pip install -r backend/requirements.txt
   ```

4. **Run the local backend simulator**:
   ```bash
   python backend/dev_server.py
   ```
   *The local server will start on `http://localhost:8000` mimicking the AWS Lambda Function URL contract.*

---

### 3. Setup Frontend

1. **Open a new terminal and navigate to `frontend/`**:
   ```bash
   cd frontend
   ```

2. **Install Node dependencies**:
   ```bash
   npm install
   ```

3. **Configure environment variable**:
   Create a `.env` file inside `frontend/` (or copy from `.env.example`):
   ```bash
   cp .env.example .env
   ```
   Ensure it points to the backend:
   ```env
   VITE_API_BASE_URL=http://localhost:8000
   ```

4. **Start the development server**:
   ```bash
   npm run dev
   ```
   *Open the URL shown in your terminal (usually `http://localhost:5173`) in your browser.*

---

## Cloud Deployment (AWS)

When you are ready to deploy the project to AWS, follow the step-by-step guide in:
📄 **[AWS Deployment Guide](docs/AWS_Deployment_Guide.md)**

Summary of deployment steps:
1. `aws configure` (Set your AWS keys & region).
2. Deploy cloud resources with CloudFormation:
   ```powershell
   aws cloudformation deploy --template-file infra/template.json --stack-name handwriteai-stack --capabilities CAPABILITY_NAMED_IAM
   ```
3. Package & deploy Lambda:
   ```powershell
   .\infra\package_lambda.ps1
   ```
4. Build & deploy frontend to S3:
   ```powershell
   .\infra\deploy_frontend.ps1 -BucketName "<your-frontend-bucket>"
   ```

---

## Project Structure

```text
HandwriteAI/
├── frontend/                     # React + Vite + Tailwind CSS Web UI
│   ├── src/                      # App.jsx, styles, assets
│   ├── .env.example              # Frontend environment config template
│   └── package.json
├── backend/                      # Python Serverless Backend
│   ├── lambda_handler.py         # AWS Lambda Function URL entrypoint
│   ├── converter.py              # Document-to-handwriting PDF engine
│   ├── ocr.py                    # TrOCR handwriting OCR pipeline
│   ├── s3_utils.py               # S3 Presigned URL utilities
│   ├── dev_server.py             # Local dev server simulator
│   ├── fonts/                    # Caveat handwriting TTF font
│   └── requirements.txt          # Python dependencies
├── infra/                        # Cloud Infrastructure as Code (IaC)
│   ├── template.json             # AWS CloudFormation template
│   ├── package_lambda.ps1        # Packaging script for AWS Lambda
│   └── deploy_frontend.ps1       # S3 Static Website sync script
└── docs/                         # Guides and Roadmaps
    ├── AWS_Deployment_Guide.md   # Step-by-step AWS deployment walkthrough
    └── Implementation_Roadmap.md # Project phase plan and specifications
```
