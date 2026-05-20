import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from minio import Minio
from minio.error import S3Error


_ROOT = Path(__file__).resolve().parents[2]


def _load_minio_env() -> None:
    for candidate in (_ROOT / ".env", _ROOT / "BIM" / ".env"):
        if candidate.is_file():
            load_dotenv(candidate, override=False)


def _get_minio_client() -> Minio:
    _load_minio_env()
    endpoint = os.environ.get("MINIO_ENDPOINT")
    access_key = os.environ.get("MINIO_ACCESS_KEY")
    secret_key = os.environ.get("MINIO_SECRET_KEY")
    secure_raw = os.environ.get("MINIO_SECURE", "false").lower()
    secure = secure_raw in ("1", "true", "yes")

    if not endpoint or not access_key or not secret_key:
        raise RuntimeError(
            "Missing MinIO configuration: MINIO_ENDPOINT/MINIO_ACCESS_KEY/MINIO_SECRET_KEY"
        )

    return Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)


def upload_file_to_minio(
    file_path: str,
    object_name: str | None = None,
    bucket: str | None = None,
    expires_days: int = 7,
) -> str:
    if object_name is None:
        object_name = os.path.basename(file_path)
    if bucket is None:
        bucket = os.environ.get("MINIO_BUCKET", "bim-models")

    client = _get_minio_client()

    try:
        found = client.bucket_exists(bucket)
    except Exception as exc:
        raise RuntimeError(f"Failed to check bucket existence: {exc}")

    if not found:
        try:
            client.make_bucket(bucket)
        except Exception as exc:
            try:
                found = client.bucket_exists(bucket)
                if not found:
                    raise
            except Exception:
                raise RuntimeError(f"Failed to create bucket '{bucket}': {exc}")

    try:
        client.fput_object(bucket, object_name, file_path)
    except S3Error as exc:
        raise RuntimeError(f"MinIO upload failed: {exc}")

    try:
        return client.presigned_get_object(bucket, object_name, expires=timedelta(days=expires_days))
    except Exception as exc:
        raise RuntimeError(f"Failed to generate presigned URL: {exc}")
