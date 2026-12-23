---
title: "Acme Cloud Storage: Technical Documentation"
category: "Knowledge Base"
version: "2.4"
last_updated: "2026-12-23"
tags: ["cloud-storage", "api", "pricing", "security", "faq"]
---

# Acme Cloud Storage: Technical Documentation

## 1. Overview

Acme Cloud Storage is a globally distributed object storage service designed for high durability, low latency, and seamless scalability. It enables developers and enterprises to store, retrieve, and manage unstructured data—such as images, videos, backups, and application logs—from anywhere in the world.

### 1.1 Key Features

* **High Durability:** Data is automatically replicated across three geographically distinct availability zones, providing 99.999999999% (11 nines) annual durability.
* **Global Edge Caching:** Built-in CDN integration reduces latency by caching frequently accessed objects closer to end users.
* **Lifecycle Management:** Automated policies allow you to transition older objects to lower-cost archival tiers or delete them after a specified retention period.
* **Versioning:** Protect against accidental overwrites and deletions by retaining multiple variants of an object in the same bucket.

---

## 2. Pricing and Storage Tiers

Acme Cloud Storage offers three distinct storage tiers tailored to different access patterns. Choosing the right tier helps optimize storage costs without sacrificing performance.

| Storage Tier | Best Use Case | Cost per GB / Month | Retrieval Fee | Minimum Storage Duration |
| :--- | :--- | :--- | :--- | :--- |
| **Standard** | Frequently accessed data, websites, mobile apps | $0.020 | Free | None |
| **Infrequent Access (IA)** | Backups, disaster recovery, monthly reports | $0.010 | $0.01 / GB | 30 days |
| **Archive** | Long-term compliance records, cold backups | $0.002 | $0.03 / GB | 90 days |

> **Note:** Deleting or transitioning an object from the Infrequent Access or Archive tier before the minimum storage duration expires will incur a prorated early-deletion fee.

---

## 3. Quickstart Guide

Follow these steps to install the official Python SDK, authenticate your client, and upload your first file to an Acme Cloud Storage bucket.

### 3.1 Installation

Install the SDK using `pip`:

```bash
pip install acme-cloud-storage
```

### 3.2 Uploading a File

Set your `ACME_API_KEY` environment variable, then run the following script to upload a local file:

```python
import os
from acme_storage import StorageClient

# Initialize the client using your API key
client = StorageClient(api_key=os.environ.get("ACME_API_KEY"))

# Define bucket and file details
bucket_name = "my-app-assets"
local_file_path = "./sample_image.png"
destination_key = "uploads/2026/sample_image.png"

# Upload the file
response = client.upload_file(
    bucket=bucket_name,
    file_path=local_file_path,
    key=destination_key,
    tier="standard"
)

print(f"Upload successful! Object URL: {response.url}")
```

---

## 4. Security and Compliance

Security is built into every layer of Acme Cloud Storage to protect sensitive enterprise and customer data.

### 4.1 Encryption

All data is encrypted in transit using TLS 1.3. At rest, objects are automatically encrypted using AES-256 server-side encryption (SSE). Enterprise customers may also supply their own encryption keys via our Customer-Managed Keys (CMK) integration.

### 4.2 Access Control

Buckets are private by default. Access can be granted using Role-Based Access Control (RBAC) policies or temporary Pre-Signed URLs that expire after a configurable duration (ranging from 60 seconds to 7 days).

### 4.3 Compliance Certifications

Acme Cloud Storage maintains annual third-party audits and complies with the following standards:

1. **SOC 2 Type II**
2. **ISO/IEC 27001**
3. **GDPR (General Data Protection Regulation)**
4. **HIPAA** (with a signed Business Associate Agreement)

---

## 5. Frequently Asked Questions (FAQ)

### What is the maximum size for a single object?

A single object can be up to 5 TB in size. For files larger than 100 MB, we strongly recommend using our Multipart Upload API to improve throughput and enable resumable uploads.

### How do I recover a deleted file?

If bucket versioning was enabled prior to deletion, you can restore the file by removing the "Delete Marker" associated with the object's latest version. If versioning was disabled, deleted objects cannot be recovered.

### Are there limits on the number of buckets per account?

By default, each account can create up to 100 buckets. Enterprise accounts can request a quota increase to up to 1,000 buckets through the support portal.

---

## 6. Troubleshooting

### Common Error Codes

* **`403 Forbidden (AccessDenied)`:** Your API key lacks the required permissions for the target bucket. Verify your RBAC policy and ensure the key has not expired.
* **`404 Not Found (NoSuchKey)`:** The specified object key does not exist in the bucket. Object keys are case-sensitive; double-check the exact path.
* **`429 Too Many Requests (SlowDown)`:** Your application has exceeded the default rate limit of 3,500 PUT/POST/DELETE requests or 5,500 GET requests per second per prefix. Implement exponential backoff in your retry logic.