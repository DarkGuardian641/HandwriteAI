# Cloud Infrastructure & Deployment

Contains deployment scripts and configuration templates to quickly provision AWS resources.

## AWS Resources Needed:
1. **S3 Bucket (Storage)**: Private bucket for user uploads and generated outputs.
2. **S3 Bucket (Frontend)**: Static website hosting for the React production build.
3. **AWS Lambda**: Serverless Python backend function.
4. **Lambda Function URL**: Exposes HTTP endpoints without requiring a dedicated API Gateway.
5. **IAM Role & Policies**: Least-privilege permissions for Lambda to access S3 and CloudWatch.
6. **CloudWatch**: Logs and execution monitoring.
