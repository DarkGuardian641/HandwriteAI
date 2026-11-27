import json
import os
import uuid
from io import BytesIO
import traceback
from typing import Dict, Any

from converter import (
    extract_text_from_file,
    generate_handwritten_pdf,
    generate_standard_pdf,
    generate_docx_document
)
from ocr import recognize_handwriting
import s3_utils

RESPONSE_HEADERS = {
    "Content-Type": "application/json"
}


def build_response(status_code: int, body_dict: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": RESPONSE_HEADERS,
        "body": json.dumps(body_dict)
    }


def handle_get_upload_url(payload: Dict[str, Any]) -> Dict[str, Any]:
    filename = payload.get("filename", "uploaded_file")
    content_type = payload.get("contentType", "application/octet-stream")

    session_id = str(uuid.uuid4())[:8]
    sanitized_filename = os.path.basename(filename).replace(" ", "_")
    object_key = f"uploads/{session_id}/{sanitized_filename}"

    upload_info = s3_utils.generate_presigned_upload_url(
        object_key=object_key,
        content_type=content_type
    )

    return build_response(200, {
        "sessionId": session_id,
        "objectKey": object_key,
        "uploadUrl": upload_info["upload_url"],
        "expiresIn": upload_info["expires_in"]
    })


def handle_process_document(payload: Dict[str, Any]) -> Dict[str, Any]:
    mode = payload.get("mode")
    object_key = payload.get("objectKey")
    target_format = payload.get("targetFormat", "txt").lower().strip()

    if not mode or not object_key:
        return build_response(400, {"error": "Missing 'mode' or 'objectKey' parameter."})

    # Download source file from S3
    file_bytes = s3_utils.get_file_from_s3(object_key)
    session_id = object_key.split("/")[1] if "/" in object_key else str(uuid.uuid4())[:8]
    base_name = os.path.splitext(os.path.basename(object_key))[0]

    if mode == "doc_to_handwrite":
        text = extract_text_from_file(file_bytes, object_key)

        output_buffer = BytesIO()
        generate_handwritten_pdf(text, output_buffer)
        output_pdf_bytes = output_buffer.getvalue()

        output_key = f"outputs/{session_id}/{base_name}_handwritten.pdf"
        s3_utils.put_file_to_s3(
            file_bytes=output_pdf_bytes,
            object_key=output_key,
            content_type="application/pdf"
        )

        download_url = s3_utils.generate_presigned_download_url(
            object_key=output_key,
            download_filename=f"{base_name}_handwritten.pdf"
        )

        return build_response(200, {
            "mode": mode,
            "status": "success",
            "outputKey": output_key,
            "downloadUrl": download_url,
            "previewText": text[:400] + ("..." if len(text) > 400 else "")
        })

    elif mode == "handwrite_to_text":
        recognized_text = recognize_handwriting(file_bytes)

        if target_format == "docx":
            output_buffer = BytesIO()
            generate_docx_document(recognized_text, output_buffer)
            output_bytes = output_buffer.getvalue()
            output_ext = "docx"
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif target_format == "pdf":
            output_buffer = BytesIO()
            generate_standard_pdf(recognized_text, output_buffer)
            output_bytes = output_buffer.getvalue()
            output_ext = "pdf"
            content_type = "application/pdf"
        else:
            # Default TXT
            output_bytes = recognized_text.encode("utf-8")
            output_ext = "txt"
            content_type = "text/plain; charset=utf-8"

        output_key = f"outputs/{session_id}/{base_name}_text.{output_ext}"
        s3_utils.put_file_to_s3(
            file_bytes=output_bytes,
            object_key=output_key,
            content_type=content_type
        )

        download_url = s3_utils.generate_presigned_download_url(
            object_key=output_key,
            download_filename=f"{base_name}_text.{output_ext}"
        )

        return build_response(200, {
            "mode": mode,
            "targetFormat": output_ext,
            "status": "success",
            "outputKey": output_key,
            "downloadUrl": download_url,
            "recognizedText": recognized_text
        })

    else:
        return build_response(400, {"error": f"Unknown mode: {mode}"})


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    http_method = event.get("requestContext", {}).get("http", {}).get("method") or event.get("httpMethod", "GET")
    if http_method == "OPTIONS":
        return build_response(200, {"message": "CORS preflight OK"})

    raw_path = event.get("rawPath") or event.get("path") or "/"
    body_raw = event.get("body") or "{}"

    if event.get("isBase64Encoded", False):
        import base64
        body_raw = base64.b64decode(body_raw).decode("utf-8")

    try:
        payload = json.loads(body_raw) if isinstance(body_raw, str) else body_raw
    except Exception:
        payload = {}

    try:
        if "/get-upload-url" in raw_path:
            return handle_get_upload_url(payload)
        elif "/process" in raw_path:
            return handle_process_document(payload)
        elif raw_path in ("/", "/health"):
            return build_response(200, {
                "service": "HandwriteAI Lambda Backend",
                "status": "healthy",
                "cloud": "AWS Lambda + S3"
            })
        else:
            return build_response(404, {"error": f"Endpoint not found: {raw_path}"})

    except Exception as e:
        traceback.print_exc()
        return build_response(500, {
            "error": "Internal Server Error",
            "details": str(e)
        })
