# 04_API_SPEC.md

# HELIX API Specification (v1.0)

## Base URL

    /api/v1

Authentication: JWT Bearer Token

Content-Type: application/json

------------------------------------------------------------------------

# Health

## GET /health

Returns API status.

Response

``` json
{
  "status":"ok",
  "version":"1.0.0"
}
```

------------------------------------------------------------------------

# Merchants

## POST /merchants

Create merchant.

Body

``` json
{
  "name":"FreshMart",
  "industry":"Retail",
  "country":"IN"
}
```

Response

``` json
{
  "merchant_id":"uuid"
}
```

------------------------------------------------------------------------

## GET /merchants/{merchant_id}

Returns merchant profile.

------------------------------------------------------------------------

## GET /merchants

List merchants.

------------------------------------------------------------------------

# Dataset Ingestion

## POST /datasets/upload

Multipart CSV upload.

Supported:

-   Olist
-   PaySim
-   IEEE-CIS
-   Online Retail II
-   M5
-   Custom CSV (mapped)

Response

``` json
{
  "job_id":"uuid",
  "status":"processing"
}
```

------------------------------------------------------------------------

## GET /datasets/jobs/{job_id}

Returns ingestion status.

------------------------------------------------------------------------

# Genome

## POST /genome/generate/{merchant_id}

Triggers Business Genome Engine.

Response

``` json
{
  "status":"generated",
  "genome_version":"v1"
}
```

------------------------------------------------------------------------

## GET /genome/{merchant_id}

Returns latest genome.

Example

``` json
{
  "growth":91,
  "cash_flow":77,
  "customer":84,
  "operations":73,
  "risk":69,
  "adaptability":88,
  "fitness":82,
  "confidence":0.93
}
```

------------------------------------------------------------------------

## GET /genome/{merchant_id}/history

Historical genome snapshots.

------------------------------------------------------------------------

# Features

## GET /features/{merchant_id}

Returns engineered feature set.

Supports filtering by feature group.

------------------------------------------------------------------------

# Embeddings

## GET /embeddings/{merchant_id}/neighbors

Returns similar merchants.

Query Parameters

-   top_k
-   industry
-   country

------------------------------------------------------------------------

# AI Doctor

## POST /ai/diagnose/{merchant_id}

Response

``` json
{
  "summary":"Business remains healthy...",
  "risks":[...],
  "recommendations":[...],
  "evidence":[...]
}
```

------------------------------------------------------------------------

# Simulation

## POST /simulation/run

Body

``` json
{
  "merchant_id":"uuid",
  "changes":{
      "payment_success":0.98,
      "refund_rate":0.02
  }
}
```

Response

``` json
{
 "before":{},
 "after":{},
 "delta":{},
 "confidence":0.88
}
```

------------------------------------------------------------------------

# Reports

## GET /reports/{merchant_id}

Returns generated AI reports.

------------------------------------------------------------------------

# Authentication

POST /auth/register

POST /auth/login

POST /auth/refresh

GET /auth/me

------------------------------------------------------------------------

# Error Format

``` json
{
  "error":{
    "code":"GENOME_NOT_FOUND",
    "message":"Genome has not been generated."
  }
}
```

------------------------------------------------------------------------

# Versioning

All endpoints are versioned:

    /api/v1

Future versions:

    /api/v2

------------------------------------------------------------------------

# API Principles

-   REST-first
-   OpenAPI documented
-   Typed request/response models (Pydantic)
-   Idempotent generation endpoints where applicable
-   Async background jobs for ingestion and heavy ML tasks
-   Consistent JSON error responses
