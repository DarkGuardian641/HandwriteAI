# HandwriteAI: Complete AWS Cloud Deployment Guide

This guide walks you through deploying **HandwriteAI** onto AWS using either the **AWS Management Console (GUI)** or the **AWS CLI / CloudFormation**.

---

## Architecture Overview

```
                                  [ USER ]
                                     │
                                     ▼
                      AWS S3 Static Website Hosting
                         (React + Tailwind UI)
                                     │
             ┌───────────────────────┴───────────────────────┐
             │ 1. Request presigned URL                      │ 2. Upload file directly
             ▼                                               ▼
  AWS Lambda Function URL                          Private AWS S3 Bucket
             │                                        (uploads/ & outputs/)
             ▼                                               ▲
  AWS Lambda (Python 3.11) ──────────────────────────────────┘
  - converter.py (PDF generation)            3. Read input & write output
  - ocr.py (TrOCR inference)
             │
             ▼
     Amazon CloudWatch
   (Logs & Cost Safeguards)
```

---

## Option A: One-Command CloudFormation Deployment (Recommended)

### Prerequisites:
You can provide your AWS credentials in either of two ways:

#### Method 1: Using a `.env` file (No `aws configure` needed)
1. Copy `.env.example` at the root of the project to `.env`:
   ```powershell
   cp .env.example .env
   ```
2. Put your keys into `.env`:
   ```env
   AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
   AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
   AWS_DEFAULT_REGION=us-east-1
   AWS_REGION=us-east-1
   ```
3. Load them into your PowerShell session:
   ```powershell
   .\infra\load_aws_env.ps1
   ```
   *(This immediately sets standard environment variables that both the `aws` CLI and Python `boto3` recognize automatically without writing anything into global system config).*

#### Method 2: Standard AWS CLI
```powershell
aws configure
```

### 1. Provision Cloud Infrastructure:
Run CloudFormation to deploy S3 buckets, IAM roles, Lambda function, and Function URL:
```powershell
aws cloudformation deploy `
  --template-file infra/template.json `
  --stack-name handwriteai-stack `
  --capabilities CAPABILITY_NAMED_IAM `
  --region us-east-1
```

### 2. Retrieve Generated Outputs:
```powershell
aws cloudformation describe-stacks `
  --stack-name handwriteai-stack `
  --query "Stacks[0].Outputs" `
  --output table
```
This gives you:
- `FrontendWebsiteURL`: Your live website link.
- `LambdaFunctionUrl`: Your live serverless API URL.
- `StorageBucketName`: Your private S3 storage bucket.

### 3. Deploy Backend Code:
Run the automated packaging script:
```powershell
.\infra\package_lambda.ps1
```
Then update the Lambda function code:
```powershell
aws lambda update-function-code `
  --function-name handwriteai-backend `
  --zip-file fileb://infra/handwriteai-backend.zip `
  --region us-east-1
```

### 4. Deploy Frontend Web App:
1. Update `frontend/.env` with your `LambdaFunctionUrl`:
   ```env
   VITE_API_BASE_URL=https://<your-lambda-function-url-id>.lambda-url.us-east-1.on.aws
   ```
2. Run the frontend deployment script:
   ```powershell
   .\infra\deploy_frontend.ps1 -BucketName "<your-frontend-bucket-name>"
   ```

---

## Option B: AWS Management Console (Step-by-Step GUI)

If you or your professors prefer deploying manually through the AWS Web Console:

### Step 1: Create the Private S3 Storage Bucket
1. Open **Amazon S3** in the AWS Console.
2. Click **Create bucket**.
   - **Name**: e.g. `handwriteai-storage-<yourname>`
   - **Region**: `us-east-1` (or your preferred region)
   - **Block Public Access**: Keep **all blocked** checked (Private bucket).
3. Under the **Permissions** tab → **Cross-origin resource sharing (CORS)**, paste:
   ```json
   [
     {
       "AllowedHeaders": ["*"],
       "AllowedMethods": ["GET", "PUT", "POST", "HEAD"],
       "AllowedOrigins": ["*"],
       "MaxAgeSeconds": 3000
     }
   ]
   ```

### Step 2: Create IAM Role for Lambda
1. Open **IAM** → **Roles** → **Create role**.
2. Select **AWS Service** → **Lambda**.
3. Attach policy with permissions for CloudWatch logs (`AWSLambdaBasicExecutionRole`) and Amazon S3 Full/Limited access for your bucket.
4. Name the role `handwriteai-lambda-role`.

### Step 3: Create AWS Lambda Function & Function URL
1. Open **AWS Lambda** → **Create function**.
   - **Function name**: `handwriteai-backend`
   - **Runtime**: `Python 3.11`
   - **Architecture**: `x86_64`
   - **Execution role**: Choose the `handwriteai-lambda-role` created in Step 2.
2. In **Configuration**:
   - **General configuration**: Set **Timeout** to `1 min` and **Memory** to `1024 MB` or `2048 MB`.
   - **Environment variables**: Add `S3_BUCKET_NAME` = `<your-storage-bucket-name>`.
3. In **Configuration** → **Function URL**:
   - Click **Create Function URL**.
   - **Auth type**: `NONE`.
   - Check **Configure cross-origin resource sharing (CORS)**:
     - Allow origins: `*`
     - Allow methods: `GET, POST, OPTIONS`
     - Allow headers: `*`
4. Upload the zip file generated by `infra\package_lambda.ps1`.

### Step 4: Host Frontend on S3 Static Website
1. Create a second S3 bucket: `handwriteai-frontend-<yourname>`.
2. Uncheck **Block all public access** (for static web hosting).
3. Under **Properties** → **Static website hosting**:
   - Enable it.
   - Index document: `index.html`, Error document: `index.html`.
4. Under **Permissions** → **Bucket policy**, paste:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Sid": "PublicReadGetObject",
         "Effect": "Allow",
         "Principal": "*",
         "Action": "s3:GetObject",
         "Resource": "arn:aws:s3:::<your-frontend-bucket-name>/*"
       }
     ]
   }
   ```
5. In your project, set `VITE_API_BASE_URL` in `frontend/.env` to the Lambda Function URL.
6. Run `npm run build` inside `frontend/` and upload all files from `frontend/dist/` into the S3 bucket.
7. Open the S3 website endpoint URL in your browser!

---

## Monitoring & Free-Tier Cost Controls

1. **CloudWatch Logs**:
   - Lambda logs appear automatically under **CloudWatch** → **Log groups** → `/aws/lambda/handwriteai-backend`.
   - In Log group actions, set **Expire events after 7 days** to avoid lingering storage fees.
2. **AWS Budget**:
   - Go to **AWS Budgets** → **Create budget**.
   - Set a Cost Budget threshold of **$1.00 - $5.00** with email notification alerts.
