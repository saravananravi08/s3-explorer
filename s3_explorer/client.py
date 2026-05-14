"""
S3 Client wrapper for S3 Explorer
Handles all S3 operations with pagination
"""

import boto3
from botocore.exceptions import ClientError


class S3Client:
    """Wrapper for boto3 S3 client"""

    def __init__(self, access_key, secret_key, region):
        self.client = boto3.client(
            "s3",
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )

    def test_connection(self, bucket):
        """Verify credentials and bucket access using head_bucket (no ListAllMyBuckets needed)."""
        self.client.head_bucket(Bucket=bucket)

    def list_buckets(self):
        """List all S3 buckets (requires s3:ListAllMyBuckets permission)."""
        response = self.client.list_buckets()
        return [bucket["Name"] for bucket in response["Buckets"]]

    def list_objects(self, bucket, prefix="", max_keys=1000):
        """
        List objects in a bucket with optional prefix
        Returns (folders, files) tuples
        """
        folders = []
        files = []

        paginator = self.client.get_paginator("list_objects_v2")
        pages = paginator.paginate(
            Bucket=bucket,
            Prefix=prefix,
            Delimiter="/",
            MaxKeys=max_keys
        )

        for page in pages:
            # Get folders (CommonPrefixes)
            if "CommonPrefixes" in page:
                folders.extend([p["Prefix"] for p in page["CommonPrefixes"]])

            # Get files
            if "Contents" in page:
                for obj in page["Contents"]:
                    key = obj["Key"]
                    # Skip the prefix itself and folder markers
                    if key != prefix and not key.endswith("/"):
                        files.append({
                            "key": key,
                            "size": obj.get("Size", 0),
                            "last_modified": obj.get("LastModified")
                        })

        return folders, files

    def search_objects(self, bucket, query, max_results=50, extensions=None):
        """
        Search objects by key prefix/match
        Returns list of matching objects
        """
        results = []

        paginator = self.client.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=bucket, MaxKeys=1000)

        for page in pages:
            if "Contents" in page:
                for obj in page["Contents"]:
                    key = obj["Key"]

                    # Skip folders
                    if key.endswith("/"):
                        continue

                    # Apply extension filter
                    if extensions:
                        ext = key.split(".")[-1].lower() if "." in key else ""
                        if ext not in extensions:
                            continue

                    # Simple contains search (case-insensitive)
                    if query.lower() in key.lower():
                        results.append({
                            "key": key,
                            "size": obj.get("Size", 0),
                            "last_modified": obj.get("LastModified")
                        })

                        if len(results) >= max_results:
                            break

            if len(results) >= max_results:
                break

        return results

    def get_object_url(self, bucket, key, expires_in=3600):
        """Generate a presigned URL for downloading an object"""
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=expires_in
        )

    def download_object(self, bucket, key, destination):
        """Download an object to a local file"""
        self.client.download_file(bucket, key, destination)

    def get_object_metadata(self, bucket, key):
        """Get metadata for a specific object"""
        return self.client.head_object(Bucket=bucket, Key=key)

    def list_all_keys(self, bucket, prefix=""):
        """
        Generator that yields all keys in a bucket
        Useful for full traversal
        """
        paginator = self.client.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=bucket, Prefix=prefix, MaxKeys=1000)

        for page in pages:
            if "Contents" in page:
                for obj in page["Contents"]:
                    yield obj["Key"]