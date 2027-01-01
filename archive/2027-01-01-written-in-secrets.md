# Lines replaced on 2027-01-01: written-in passwords and keys

Values are masked; the originals are in commit a66518812.

## src/registry/file_registry.py

```python
_REGISTRY_KEY = os.getenv("REGISTRY_SIGNING_KEY", os.getenv("SECRET_KEY", "<published default>"))
```

## src/security/ip_protection.py

```python
_IP_KEY = os.getenv("IP_PROTECTION_KEY", os.getenv("SECRET_KEY", "<published default>"))
```

## src/security/ip_protection.py

```python
    def __init__(self):
        self._key = _IP_KEY[:16].encode()
```

## deploy/cuckoo/init.py

```python
SECRET = os.getenv("ICEBOX_SECRET", "<published default>")
```

## workers/analytics-service/worker.py

```python
os.environ.get("MINIO_ROOT_USER", "<published default>")
MINIO_SECRET_KEY = os.environ.get("MINIO_ROOT_PASSWORD", "<published default>")
```

## workers/storage-service/worker.py

```python
os.environ.get("MINIO_ROOT_USER", "<published default>")
MINIO_SECRET_KEY = os.environ.get("MINIO_ROOT_PASSWORD", "<published default>")
```

## workers/storage-service/config.py

```python
os.environ.get("MINIO_ROOT_USER", "<published default>")
MINIO_SECRET_KEY = os.environ.get("MINIO_ROOT_PASSWORD", "<published default>")
```

## Dimensionals/architecture/smart_storage.py

```python
        access_key: str = "<published default>",
        secret_key: str = "<published default>",
```

## Dimensionals/architecture/smart_storage.py

```python
        minio_provider = MinIOStorageProvider(
            endpoint=kwargs.get("minio_endpoint", os.getenv("MINIO_ENDPOINT", "localhost:9000")),
            access_key=kwargs.get("minio_access_key", os.getenv("MINIO_ACCESS_KEY", "<published default>")),
            secret_key=kwargs.get("minio_secret_key", os.getenv("MINIO_SECRET_KEY", "<published default>")),
            bucket=kwargs.get("minio_bucket", os.getenv("MINIO_BUCKET", "tranc3")),
        )
```

## Dimensionals/architecture/oci_adaptive_provider.py

```python
            minio=MinioConfig(
                endpoint=os.getenv("MINIO_ENDPOINT", "http://localhost:9000"),
                access_key=os.getenv("MINIO_ACCESS_KEY", "<published default>"),
                secret_key=os.getenv("MINIO_SECRET_KEY", "<published default>"),  # pragma: allowlist secret
                bucket=os.getenv("MINIO_BUCKET", "tranc3-local"),
                secure=os.getenv("MINIO_SECURE", "true").lower() == "true",
            ),
```
