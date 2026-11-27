# HandwriteAI: Complete Academic Project Report
**Course / Subject**: Cloud Computing & Distributed Systems  
**Project Title**: HandwriteAI (CloudNotes AI) — Cloud-Based Digital Document & Handwritten Notes Converter  
**Author / Student**: Academic Prototype  
**Date**: November 2026  

---

## 1. Executive Summary

**HandwriteAI** is a cloud-native, serverless web application that bridges the gap between digital text and physical handwriting. It provides two core functionalities:
1. **Digital Document → Handwritten Notes**: Transforms standard digital documents (`.pdf`, `.docx`, `.txt`) into realistic, lined-notebook handwritten PDFs using specialized typography and layout algorithms.
2. **Handwritten Notes → Editable Digital Text**: Utilizes a lightweight, transformer-based OCR model (**TrOCR**) to extract digital text from uploaded photographs or scans of handwriting.

Rather than building a heavy, standalone machine-learning model or complex monolithic server, the primary focus of this project is demonstrating **Cloud Architecture Best Practices on Amazon Web Services (AWS)**. It leverages serverless compute, event-driven integration, object storage with presigned URLs, decoupling of compute and storage, and automated monitoring—all while remaining strictly within the **AWS Free Tier**.

---

## 2. Cloud Architecture & Design Patterns

### 2.1 High-Level Architecture Diagram

```
                                      [ CLIENT BROWSER ]
                                               │
                                               ▼
                              AWS S3 Static Website Hosting
                                (React + Tailwind CSS SPA)
                                               │
             ┌─────────────────────────────────┴─────────────────────────────────┐
             │ Step 1: Request S3 Presigned URL                                  │ Step 2: Upload file directly
             ▼                                                                   ▼
  AWS Lambda Function URL                                              Amazon S3 Storage Bucket
             │                                                          (handwriteai-storage-2026)
             ▼                                                                   │
    AWS Lambda Compute ◄─────────────────────────────────────────────────────────┘
  (Python 3.11 Serverless)                       Step 3: Read raw file from uploads/
  - converter.py (PDF Engine)
  - ocr.py (TrOCR Engine)
             │
             ├─────────────────────────────────┐
             │                                 │
             ▼                                 ▼
   Amazon S3 Storage Bucket            Amazon CloudWatch
   (Write result to outputs/)          (Logs & Metrics Monitoring)
             │
             ▼
    Client Direct Download
  (via S3 Presigned GET URL)
```

### 2.2 Key Cloud Computing Patterns Implemented

1. **Decoupled Storage and Compute (The Presigned URL Pattern)**:
   - *Problem*: Traditional web architectures stream large file uploads directly through API servers, exhausting server memory, hogging network sockets, and causing compute timeouts.
   - *Cloud Solution*: HandwriteAI generates short-lived, signed S3 upload URLs (`PUT`) in Lambda. The client browser streams files directly to **Amazon S3**. Lambda is only invoked with the S3 object key, keeping compute memory minimal and preventing timeout failures.

2. **Serverless Compute (AWS Lambda & Function URL)**:
   - There are zero virtual machines (EC2) or containers running 24/7.
   - Compute resources spin up instantly on request and terminate upon completion, scaling from 0 to thousands of requests with zero idle cost.
   - By utilizing **Lambda Function URLs** with built-in CORS headers, the application completely bypasses the need (and cost) of an Amazon API Gateway.

3. **Static Web Hosting on Object Storage (S3)**:
   - The React single-page application (SPA) is compiled into static HTML, JavaScript, and CSS assets and hosted directly out of an S3 bucket configured for website hosting, eliminating web server maintenance entirely.

4. **Transient Storage Lifecycle Policy**:
   - Files are organized via prefix partitioning: `uploads/{session-id}/` and `outputs/{session-id}/`.
   - S3 Lifecycle expiration rules automatically purge temporary objects after 3 days to eliminate persistent storage costs.

---

## 3. Technology Stack & AWS Services Mapping

| Layer | Technology / AWS Service | Role & Responsibility in Cloud Architecture |
|---|---|---|
| **Frontend UI** | React + Vite + Tailwind CSS | Lightweight, responsive single-page application for user uploads, mode selection, previews, and downloads. |
| **Frontend Hosting** | Amazon S3 (Static Website Hosting) | Global, high-availability distribution of web assets with public-read policy. |
| **API Endpoint** | AWS Lambda Function URL | Native HTTP/HTTPS entrypoint for serverless invocation with CORS management. |
| **Backend Compute** | AWS Lambda (Python 3.11) | Event-driven compute executing document text parsing, PDF rendering, and TrOCR inference. |
| **Object Storage** | Amazon S3 (`handwriteai-storage-2026`) | Highly durable storage for incoming user documents and converted outputs. |
| **Identity & Security** | AWS IAM | Role-based least-privilege access control (execution roles for Lambda, presigned URLs for clients). |
| **Monitoring** | Amazon CloudWatch | Real-time observability: function invocation counts, cold starts, memory usage, and execution duration. |

---

## 4. End-to-End Execution & Data Flow

1. **Initialization**: The user accesses the web app hosted on the S3 website URL.
2. **File Selection**: The user selects a document (`.docx`, `.pdf`, `.txt`) or a handwritten image (`.png`, `.jpg`).
3. **Upload Negotiation**:
   - The frontend calls `POST /get-upload-url` on the Lambda Function URL.
   - Lambda generates a unique session ID and an S3 Presigned URL with a 5-minute expiration.
4. **Direct Cloud Storage**: The frontend uploads the binary payload directly to `s3://handwriteai-storage-2026/uploads/<session-id>/<filename>`.
5. **Asynchronous / Serverless Processing**:
   - The frontend calls `POST /process` with the `mode` and `objectKey`.
   - Lambda retrieves the object from S3:
     - If `doc_to_handwrite`: extracts raw text and uses `reportlab` with the embedded `Caveat` handwriting font to generate a ruled notebook PDF.
     - If `handwrite_to_text`: passes the image through Pillow contrast filtering and TrOCR tokenization, extracting editable text.
   - The output is stored in `s3://handwriteai-storage-2026/outputs/<session-id>/`.
6. **Result Delivery**: Lambda creates an S3 Presigned GET download URL and returns it to the frontend for immediate preview and download.

---

## 5. Security & Cost Optimization Strategy

### 5.1 Security Implementation
- **Zero Hardcoded Credentials**: Neither the client React bundle nor the Lambda function contains AWS access keys or secrets. Lambda authenticates automatically via IAM execution roles.
- **Short-Lived Ephemeral Access**: S3 Presigned URLs expire within 300 to 600 seconds.
- **Private Storage**: S3 storage buckets block public access. Only presigned signatures granted by Lambda can interact with files.
- **Environment Isolation**: `.env` and `.env.local` files are strictly isolated from source control via `.gitignore`.

### 5.2 AWS Free Tier Cost Analysis

| AWS Service | Free Tier Allowance | HandwriteAI Usage Strategy | Estimated Cost |
|---|---|---|---|
| **AWS Lambda** | 1,000,000 requests/month & 3.2M sec compute | 1024 MB memory, ~1-3s execution time | **$0.00** |
| **Amazon S3** | 5 GB standard storage & 20,000 GET / 2,000 PUT | Short-lived files, 3-day auto-expire policy | **$0.00** |
| **CloudWatch** | 5 GB log ingestion & 10 custom metrics | 7-day retention period configured | **$0.00** |
| **Function URL** | Included in Lambda free tier | Replaces paid API Gateway ($1.00/M requests) | **$0.00** |
| **Total Estimated Monthly Cost** | — | — | **$0.00 (100% Free Tier)** |

---

## 6. Testing, Results & Verification

- **Document Conversion**:
  - Sample multi-page `.docx` and text `.pdf` files tested.
  - Generates realistic notebook paper with ruled horizontal lines, red left vertical margin, margin wrapping, and multi-page pagination.
- **Handwriting OCR**:
  - Tested with `microsoft/trocr-small-handwritten` pipeline.
  - Verification test returned accurate text recognition (`'Hello World ...'`) with zero GPU requirements.
- **Cloud Connectivity**:
  - Verified AWS STS authentication under IAM User `handwriteai-user`.
  - Verified `s3:ListObjectsV2` connectivity against bucket `handwriteai-storage-2026`.

---

## 7. Conclusion & Future Enhancements

HandwriteAI successfully demonstrates how core cloud computing principles—serverless execution, direct-to-cloud object storage, security isolation, and observability—can be synthesized into a practical, modern AI-assisted web application without enterprise complexity or infrastructure costs.

### Potential Future Extensions:
1. **Async Job Processing (SQS + Step Functions)**: For processing large multi-page scanned PDF documents asynchronously.
2. **CDN Acceleration (Amazon CloudFront)**: Adding CloudFront edge caching in front of S3 for global low-latency static delivery.
3. **User Authentication (Amazon Cognito)**: Adding user sign-up and per-user personal note history archives.
