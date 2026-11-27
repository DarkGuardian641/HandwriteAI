import os
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from typing import Optional, Dict, Any

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "handwriteai-storage-2026")
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")

_s3_client = None

def get_s3_client():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client(
            "s3",
            region_name=AWS_REGION,
            endpoint_url=f"https://s3.{AWS_REGION}.amazonaws.com",
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "virtual"}
            )
        )
    return _s3_client


def ensure_bucket_exists(bucket_name: str = S3_BUCKET_NAME, region: str = AWS_REGION) -> None:
    client = get_s3_client()
    try:
        client.head_bucket(Bucket=bucket_name)
        return
    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code")
        if error_code in ("404", "NoSuchBucket"):
            print(f"Bucket {bucket_name} does not exist. Creating...")
            if region == "us-east-1":
                client.create_bucket(Bucket=bucket_name)
            else:
                client.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={"LocationConstraint": region}
                )
        elif error_code in ("403", "AccessDenied"):
            print(f"Bucket {bucket_name} exists (head_bucket responded with {error_code}).")
        else:
            raise e


def generate_presigned_upload_url(
    object_key: str,
    content_type: str,
    expiration: int = 300,
    bucket_name: str = S3_BUCKET_NAME
) -> Dict[str, Any]:
    client = get_s3_client()
    try:
        url = client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": bucket_name,
                "Key": object_key,
                "ContentType": content_type
            },
            ExpiresIn=expiration
        )
        return {
            "upload_url": url,
            "object_key": object_key,
            "bucket": bucket_name,
            "expires_in": expiration
        }
    except ClientError as e:
        print(f"Error generating presigned upload URL: {e}")
        raise e


def generate_presigned_download_url(
    object_key: str,
    download_filename: Optional[str] = None,
    expiration: int = 600,
    bucket_name: str = S3_BUCKET_NAME
) -> str:
    client = get_s3_client()
    params = {
        "Bucket": bucket_name,
        "Key": object_key
    }
    if download_filename:
        params["ResponseContentDisposition"] = f'attachment; filename="{download_filename}"'

    try:
        url = client.generate_presigned_url(
            ClientMethod="get_object",
            Params=params,
            ExpiresIn=expiration
        )
        return url
    except ClientError as e:
        print(f"Error generating presigned download URL: {e}")
        raise e


def get_file_from_s3(object_key: str, bucket_name: str = S3_BUCKET_NAME) -> bytes:
    client = get_s3_client()
    response = client.get_object(Bucket=bucket_name, Key=object_key)
    return response["Body"].read()


def put_file_to_s3(
    file_bytes: bytes,
    object_key: str,
    content_type: str = "application/octet-stream",
    bucket_name: str = S3_BUCKET_NAME
) -> None:
    client = get_s3_client()
    client.put_object(
        Bucket=bucket_name,
        Key=object_key,
        Body=file_bytes,
        ContentType=content_type
    )
