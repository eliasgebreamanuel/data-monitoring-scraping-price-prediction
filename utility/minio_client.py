import os
from pathlib import Path
from datetime import timedelta
from minio import Minio
from minio.error import S3Error
from dotenv import load_dotenv


_ROOT = Path(__file__).resolve().parents[1]


def _load_minio_env() -> None:
    """Load env vars from conventional locations if present."""
    for candidate in (_ROOT / ".env", _ROOT / "BIM" / ".env"):
        if candidate.is_file():
            load_dotenv(candidate, override=False)


def _get_minio_client():
    _load_minio_env()
    endpoint = os.environ.get("MINIO_ENDPOINT")
    access_key = os.environ.get("MINIO_ACCESS_KEY")
    secret_key = os.environ.get("MINIO_SECRET_KEY")
    secure_raw = os.environ.get("MINIO_SECURE", "false").lower()
    secure = secure_raw in ("1", "true", "yes")

    if not endpoint or not access_key or not secret_key:
        raise RuntimeError("Missing MinIO configuration: MINIO_ENDPOINT/MINIO_ACCESS_KEY/MINIO_SECRET_KEY")

    return Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)


def upload_file_to_minio(file_path: str, object_name: str | None = None, bucket: str | None = None, expires_days: int = 7) -> str:
    """Upload a local file to MinIO and return a presigned GET URL.

    - `file_path`: path to local file
    - `object_name`: object name in bucket; defaults to basename(file_path)
    - `bucket`: bucket name; defaults to MINIO_BUCKET env var or 'bim-models'
    - returns: presigned GET URL (string)
    """
    if object_name is None:
        object_name = os.path.basename(file_path)
    if bucket is None:
        bucket = os.environ.get("MINIO_BUCKET", "bim-models")

    client = _get_minio_client()

    # Ensure bucket exists
    try:
        found = client.bucket_exists(bucket)
    except Exception as e:
        raise RuntimeError(f"Failed to check bucket existence: {e}")

    if not found:
        try:
            client.make_bucket(bucket)
        except Exception as e:
            # Possible race condition if bucket created concurrently
            try:
                found = client.bucket_exists(bucket)
                if not found:
                    raise
            except Exception:
                raise RuntimeError(f"Failed to create bucket '{bucket}': {e}")

    # Upload file
    try:
        client.fput_object(bucket, object_name, file_path)
    except S3Error as e:
        raise RuntimeError(f"MinIO upload failed: {e}")

    # Generate presigned GET URL
    try:
        url = client.presigned_get_object(bucket, object_name, expires=timedelta(days=expires_days))
    except Exception as e:
        raise RuntimeError(f"Failed to generate presigned URL: {e}")

    return url
