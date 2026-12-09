import boto3
from app.core.config import get_settings


def _s3():
    settings = get_settings()
    return boto3.client(
        "s3",
        region_name=settings.cv_s3_bucket_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


def upload_cv(file_bytes: bytes, s3_key: str, content_type: str = "application/pdf") -> str:
    settings = get_settings()
    _s3().put_object(
        Bucket=settings.cv_s3_bucket,
        Key=s3_key,
        Body=file_bytes,
        ContentType=content_type,
    )
    return s3_key


def get_signed_url(s3_key: str, expires_in: int = 3600) -> str:
    settings = get_settings()
    return _s3().generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.cv_s3_bucket, "Key": s3_key},
        ExpiresIn=expires_in,
    )


def delete_cv(s3_key: str) -> None:
    settings = get_settings()
    _s3().delete_object(Bucket=settings.cv_s3_bucket, Key=s3_key)
