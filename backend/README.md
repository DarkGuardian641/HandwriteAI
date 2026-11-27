# Backend (AWS Lambda - Python)

This directory contains the serverless function code and handlers designed to run on AWS Lambda.

## Planned Structure
- `lambda_handler.py`: Entry point for AWS Lambda Function URL requests.
- `converter.py`: Digital text extraction (PDF, DOCX, TXT) and handwriting-style PDF generation.
- `ocr.py`: Pretrained lightweight OCR (TrOCR) pipeline for handwritten images.
- `s3_utils.py`: Presigned URL generation and S3 file operations.
- `requirements.txt`: Python package dependencies.
