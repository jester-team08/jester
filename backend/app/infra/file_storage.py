"""FileStorage implementations (SDD Figure 19). S3FileStorage talks to Amazon S3 on staging
and to MinIO locally; InMemoryFileStorage is for tests and for running without MinIO."""

import logging

log = logging.getLogger(__name__)


class S3FileStorage:
    def __init__(
        self,
        bucket: str,
        endpoint_url: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        region: str = "eu-central-1",
        client: object | None = None,
    ) -> None:
        import boto3

        self.bucket = bucket
        self.client = client or boto3.client(
            "s3",
            endpoint_url=endpoint_url or None,
            aws_access_key_id=access_key or None,
            aws_secret_access_key=secret_key or None,
            region_name=region,
        )
        self._bucket_checked = False

    def _ensure_bucket(self) -> None:
        if self._bucket_checked:
            return
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except Exception:  # noqa: BLE001 - MinIO starts without the bucket
            log.info("creating bucket %s", self.bucket)
            self.client.create_bucket(
                Bucket=self.bucket,
                CreateBucketConfiguration={"LocationConstraint": self.client.meta.region_name},
            )
        self._bucket_checked = True

    def put(self, key: str, content: bytes) -> None:
        self._ensure_bucket()
        self.client.put_object(Bucket=self.bucket, Key=key, Body=content)

    def delete(self, key: str) -> None:
        self._ensure_bucket()
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def copy(self, source_key: str, target_key: str) -> None:
        self._ensure_bucket()
        self.client.copy_object(
            Bucket=self.bucket,
            Key=target_key,
            CopySource={"Bucket": self.bucket, "Key": source_key},
        )

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:  # noqa: BLE001
            return False


class InMemoryFileStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def put(self, key: str, content: bytes) -> None:
        self.objects[key] = content

    def delete(self, key: str) -> None:
        self.objects.pop(key, None)

    def copy(self, source_key: str, target_key: str) -> None:
        if source_key in self.objects:
            self.objects[target_key] = self.objects[source_key]

    def exists(self, key: str) -> bool:
        return key in self.objects
