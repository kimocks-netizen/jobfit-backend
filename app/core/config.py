import boto3
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # AWS
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region_data: str = "af-south-1"
    aws_region_bedrock: str = "us-east-1"

    # Supabase
    supabase_url: str = ""
    supabase_secret_key: str = ""
    supabase_jwt_secret: str = ""

    # Job Search APIs
    jsearch_api_key: str = ""
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    careerjet_affid: str = ""

    # App
    jwt_secret: str = ""
    environment: str = "development"

    # S3
    cv_s3_bucket: str = "jobfit-cv-store"
    cv_s3_bucket_region: str = "us-east-1"

    # Bedrock
    bedrock_agent_id: str = ""
    bedrock_agent_alias_id: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


def _load_from_ssm() -> dict:
    """Load all /jobfit/* parameters from SSM Parameter Store."""
    # Maps SSM path suffix -> Settings field name
    KEY_MAP = {
        "apis/jsearch_key":      "jsearch_api_key",
        "apis/adzuna_app_id":    "adzuna_app_id",
        "apis/adzuna_app_key":   "adzuna_app_key",
        "apis/careerjet_affid":  "careerjet_affid",
        "aws/access_key_id":     "aws_access_key_id",
        "aws/secret_access_key": "aws_secret_access_key",
        "aws/region_data":       "aws_region_data",
        "aws/region_bedrock":    "aws_region_bedrock",
        "supabase/url":          "supabase_url",
        "supabase/secret_key":   "supabase_secret_key",
        "supabase/jwt_secret":   "supabase_jwt_secret",
        "app/jwt_secret":        "jwt_secret",
        "app/environment":       "environment",
        "s3/cv_bucket":          "cv_s3_bucket",
        "s3/cv_bucket_region":   "cv_s3_bucket_region",
        "bedrock/agent_id":      "bedrock_agent_id",
        "bedrock/agent_alias_id":"bedrock_agent_alias_id",
    }
    try:
        ssm = boto3.client("ssm", region_name="af-south-1")
        paginator = ssm.get_paginator("get_parameters_by_path")
        params = {}
        for page in paginator.paginate(Path="/jobfit", Recursive=True, WithDecryption=True):
            for p in page["Parameters"]:
                suffix = p["Name"].removeprefix("/jobfit/")
                field = KEY_MAP.get(suffix)
                if field:
                    params[field] = p["Value"]
        print(f"[SSM] Loaded {len(params)} params")
        return params
    except Exception as e:
        print(f"[SSM] Failed: {e}")
        return {}


@lru_cache
def get_settings() -> Settings:
    import os
    use_ssm = (
        os.getenv("USE_SSM") == "true"
        or os.getenv("ENVIRONMENT", "development") not in ("development", "")
    )
    if use_ssm:
        ssm_values = _load_from_ssm()
        env_map = {k.lower(): v for k, v in ssm_values.items()}
        return Settings(**env_map)
    return Settings()
