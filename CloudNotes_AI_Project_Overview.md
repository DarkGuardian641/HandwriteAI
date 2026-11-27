# CloudNotes AI

## Cloud-Based Digital Document and Handwritten Notes Converter

### 1. Project overview

**CloudNotes AI** is a simple cloud-based application that converts
digital documents into handwritten-style notes and recognizes
handwritten notes to produce editable digital text.

The project should demonstrate **Cloud Computing with AI**, not just a
standalone machine-learning model. AWS should handle file storage,
backend execution, application communication, deployment, and
monitoring. A lightweight pretrained OCR model will provide handwriting
recognition.

### 2. Main features

#### A. Digital documents → Handwritten notes

1.  The user uploads a PDF, DOCX, TXT file, or image.
2.  The backend extracts the document text.
3.  The application formats the text using a handwriting-style font.
4.  The user downloads the result as a PDF or PNG.

#### B. Handwritten notes → Digital text

1.  The user uploads an image or scanned PDF containing handwritten
    notes.
2.  The backend prepares the image for recognition.
3.  A pretrained handwriting OCR model recognizes the writing.
4.  The user can view and download the extracted text as TXT or DOCX.

**Initial scope:** Support PDF, DOCX, and TXT as digital inputs, and
JPG/PNG as handwritten inputs. Add scanned-PDF OCR after the basic image
workflow works.

### 3. Recommended technology stack

  -----------------------------------------------------------------------
  Layer                   Technology              Responsibility
  ----------------------- ----------------------- -----------------------
  Frontend                React + Tailwind CSS    Upload interface,
                                                  conversion options,
                                                  preview, downloads

  Cloud storage           AWS S3                  Store uploaded files
                                                  and generated outputs

  Backend processing      AWS Lambda (Python)     Run document conversion
                                                  and OCR processing

  Backend endpoint        AWS Lambda Function URL Receive requests from
                                                  the frontend

  Handwriting recognition TrOCR (pretrained,      Convert handwritten
                          open-source)            images into digital
                                                  text

  Document processing     Python libraries        Read PDF/DOCX/TXT and
                                                  generate output files

  Monitoring              Amazon CloudWatch       Lambda logs, errors,
                                                  and execution
                                                  monitoring

  Frontend hosting        AWS S3 static website   Host the React
                          hosting                 production build
  -----------------------------------------------------------------------

Avoid a separate database in the first version. Use S3 object prefixes
to organize files, for example:

``` text
cloudnotes-ai/
├── uploads/
│   └── <user-or-session-id>/
├── processed/
│   └── <user-or-session-id>/
└── outputs/
    └── <user-or-session-id>/
```

For a basic academic prototype, a session identifier can be used to
organize files. Do not treat an unguessable folder name as
authentication. Keep S3 private and use short-lived presigned URLs or
backend-mediated access where appropriate.

### 4. High-level architecture

``` text
                         USER
                           |
                           v
                 React + Tailwind Frontend
                   (hosted on AWS S3)
                           |
                           v
                AWS Lambda Function URL
                           |
                           v
                    Python Lambda
                     /         \
                    /           \
                   v             v
             AWS S3 Storage   Processing Logic
             (input/output)   - PDF/DOCX/TXT extraction
                              - Handwriting font rendering
                              - TrOCR handwriting OCR
                    \           /
                     \         /
                           v
                 Generated output file
                           |
                           v
                 Store result in S3
                           |
                           v
                 Download / preview

          Amazon CloudWatch monitors Lambda logs
```

**Typical request flow:** 1. The frontend asks the backend for an upload
location. 2. The file is uploaded to a private S3 bucket, preferably
using a presigned URL. 3. The frontend invokes the processing endpoint
with the S3 object key and conversion type. 4. Lambda processes the file
and saves the result to S3. 5. The frontend receives the result location
and provides a download link.

For larger files or slower OCR jobs, avoid keeping a browser request
open while processing. A simple later improvement is to return a job ID
and let the frontend check the job status. Do not add this complexity
until the basic workflow is working.

### 5. AI and conversion approach

Keep the AI component deliberately simple. Do not train a model or add
an LLM.

#### Handwritten image → text

-   Use **TrOCR**, a pretrained transformer-based OCR model, for
    handwriting recognition.
-   Start with clear, cropped JPG/PNG images containing a small amount
    of handwriting.
-   Apply basic image preprocessing such as resizing, grayscale
    conversion, and contrast adjustment if needed.
-   Return the recognized text for preview and download.

TrOCR is a model, not an AWS service. It must run somewhere. AWS Lambda
has execution-time, memory, package-size, and CPU constraints, so test
whether the chosen model and dependencies fit. If they do not, use a
smaller compatible model or run the OCR worker on a suitable free local
development environment for the prototype. Do not assume that a GPU or
an always-free cloud GPU is available.

#### Digital text → handwritten notes

-   Extract text using Python document-processing libraries.
-   Render the text using an openly licensed handwriting-style font.
-   Use a PDF/image library to lay out pages, margins, line spacing, and
    page breaks.
-   Export the result as PDF or PNG.

This is a formatting/rendering feature, not an AI model. That is
intentional: it keeps the project simple and avoids unnecessary model
complexity.

### 6. AWS services and free-tier strategy

Use AWS services only where they add value to the cloud architecture.

  -----------------------------------------------------------------------
  AWS service             How it is used          Cost-control approach
  ----------------------- ----------------------- -----------------------
  Amazon S3               Store uploads, outputs, Keep files small,
                          and frontend build      delete test files,
                                                  monitor storage and
                                                  requests

  AWS Lambda              Run Python processing   Stay within eligible
                          functions               free usage limits;
                                                  optimize memory and
                                                  execution time

  Lambda Function URL     Expose the backend      Avoid adding API
                          endpoint                Gateway for the basic
                                                  prototype

  Amazon CloudWatch       View Lambda logs and    Keep log retention
                          errors                  short and avoid
                                                  excessive logging

  AWS IAM                 Grant limited           Use least-privilege
                          permissions to Lambda   roles; never place AWS
                                                  credentials in frontend
                                                  code
  -----------------------------------------------------------------------

**Important cost note:** "Free tier" does not mean every AWS account or
every usage pattern is guaranteed to be free. Eligibility and allowances
depend on the account, offer, and current AWS pricing. New-account
credits and free-plan terms can change. Check the AWS Free Tier and
pricing pages before deployment, set an AWS Budget/cost alert, and
verify that the selected services and region are eligible.

Do not use paid services such as Amazon Textract for the core OCR
workflow. Its promotional free allowance is time-limited, and the
project can use an open-source model instead.

### 7. Security and basic safeguards

-   Keep the S3 bucket private; do not enable public access to uploaded
    documents.
-   Give Lambda only the S3 permissions it needs.
-   Never put AWS access keys or secret credentials in React code.
-   Validate file type and file size before processing.
-   Generate unique object names rather than trusting uploaded
    filenames.
-   Use short-lived presigned URLs for uploads/downloads when
    appropriate.
-   Delete temporary files and old uploads to control storage costs.
-   Avoid storing sensitive notes longer than necessary.
-   Configure CloudWatch log retention and do not log document contents.

For a public-facing application, add proper user authentication and
authorization before allowing users to access personal files. The first
academic prototype can remain a controlled demonstration rather than a
public multi-user service.

### 8. Development roadmap

Build and test one part at a time:

1.  **Frontend:** Create a React interface with two options: "Digital to
    Handwritten" and "Handwritten to Text".
2.  **Digital text extraction:** Read TXT, DOCX, and text-based PDF
    files.
3.  **Handwritten output:** Render extracted text with a handwriting
    font and export a PDF.
4.  **Basic OCR:** Run TrOCR locally on sample handwritten images and
    evaluate recognition quality.
5.  **S3 integration:** Create a private bucket and test
    upload/download.
6.  **Lambda backend:** Move compatible processing logic into Python
    Lambda functions.
7.  **Frontend integration:** Connect React to Lambda Function URLs and
    S3.
8.  **Monitoring:** Check Lambda logs and errors in CloudWatch.
9.  **Testing:** Test different handwriting samples, document formats,
    file sizes, failures, and download results.
10. **Cost check:** Review AWS usage and configure a budget alert before
    demonstrating the project.

### 9. Keep the first version small

The minimum viable project should include:

-   PDF, DOCX, and TXT → handwritten-style PDF.
-   JPG/PNG handwritten image → editable TXT.
-   S3 for cloud file storage.
-   Lambda for serverless backend processing, where model constraints
    permit.
-   Lambda Function URL for frontend/backend communication.
-   CloudWatch for monitoring.
-   React frontend hosted on S3.

Do not initially add: - User accounts and complex authentication. - A
separate SQL or NoSQL database. - LLMs, chatbots, or generative AI
APIs. - Model training or fine-tuning. - Kubernetes, containers, or
microservices. - Paid AWS AI services. - Complex job queues or workflow
orchestration.

### 10. What makes this a Cloud Computing with AI project?

The AI component recognizes handwriting using a pretrained OCR model.
The cloud component is responsible for the application's actual
workflow:

-   **Cloud storage:** S3 stores user files and generated documents.
-   **Serverless computing:** Lambda runs backend processing without
    managing servers.
-   **Cloud API:** Lambda Function URL connects the frontend to cloud
    processing.
-   **Cloud hosting:** S3 hosts the frontend build.
-   **Cloud monitoring:** CloudWatch captures logs and execution errors.
-   **AI integration:** The OCR model is integrated into the cloud
    processing workflow.

The goal is not to build the most advanced handwriting model. The goal
is to build a working document-conversion application in which AI
processing is integrated with AWS cloud services.

------------------------------------------------------------------------

## Instructions for implementation

Build this project incrementally. Prioritize a working end-to-end MVP
over extra features. Use free and open-source libraries, avoid paid
APIs, and verify AWS costs before deploying anything. Keep the code
beginner-friendly, modular, and documented. Explain each AWS setup step
and provide exact commands and configuration files when implementing.
