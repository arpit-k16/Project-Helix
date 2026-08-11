# HELIX System Architecture (v1.0)

## Vision

HELIX is built as a layered AI platform rather than a traditional
dashboard.

                    Frontend (Next.js)
                           │
                    API Gateway (FastAPI)
                           │
         ┌─────────────────┼──────────────────┐
         │                 │                  │
     Genome Engine    AI Reasoner      Simulation Engine
         │                 │                  │
         └──────────────┬──┴──────────────────┘
                        │
                Feature Store Service
                        │
            Canonical Business Schema
                        │
                 Dataset Adapters
                        │
       Olist | PaySim | IEEE | Retail | M5

------------------------------------------------------------------------

# Components

## 1. Frontend

Responsibilities: - Business Genome dashboard - Health scans - Timeline
evolution - Gene editor - Simulation UI - AI Doctor chat

Technology: - Next.js - Tailwind CSS - Framer Motion - Three.js - D3.js

------------------------------------------------------------------------

## 2. API Layer

FastAPI exposes REST endpoints and OpenAPI documentation.

Responsibilities: - Authentication - Merchant CRUD - Genome generation -
Simulation requests - AI reasoning - Dataset ingestion

------------------------------------------------------------------------

## 3. Canonical Business Schema

Every external dataset is mapped into a unified schema.

Core entities: - Merchant - Customer - Transaction - Order - Product -
Review - Refund

Adapters isolate source-specific logic.

------------------------------------------------------------------------

## 4. Feature Store

Produces \~120 explainable features.

Groups: - Transaction - Customer - Revenue - Operations - Risk -
Forecast

Output:

    merchant_id
    feature_name
    feature_value
    timestamp

------------------------------------------------------------------------

## 5. Business Genome Engine

Inputs: - Engineered features

Outputs: - Growth - Cash Flow - Customer - Operations - Risk -
Adaptability

Also produces: - confidence - feature contributions - genome vector

This service is the core intellectual property of HELIX.

------------------------------------------------------------------------

## 6. Embedding Service

Converts genome vectors into dense business embeddings.

Uses: - Similarity search - Merchant clustering - Recommendations -
Retrieval

Database: - PostgreSQL + pgvector

------------------------------------------------------------------------

## 7. ML Services

Independent models:

-   Fraud Detection
-   Churn Prediction
-   Revenue Forecasting
-   Merchant Segmentation
-   Anomaly Detection

Model outputs are consumed by the Genome Engine.

------------------------------------------------------------------------

## 8. Simulation Engine

Supports what-if analysis.

Example scenarios: - Reduce refunds - Improve payment success - Increase
marketing - Raise prices

Outputs projected directional impacts and confidence.

------------------------------------------------------------------------

## 9. AI Reasoning Layer

LLM never calculates metrics.

It receives: - genome - model outputs - feature importance - simulation
results

Produces: - diagnosis - explanations - recommendations - executive
summaries

------------------------------------------------------------------------

## 10. Storage

Primary Database - PostgreSQL

Vector Store - pgvector

Cache - Redis

Object Storage - S3-compatible bucket (future)

------------------------------------------------------------------------

## Deployment

Frontend - Vercel

Backend - Railway or Render

Database - Neon PostgreSQL

Containerization - Docker

CI/CD - GitHub Actions

------------------------------------------------------------------------

## Security

-   JWT Authentication
-   Role-based access
-   API validation
-   Audit logs
-   Secrets via environment variables

------------------------------------------------------------------------

## Development Principles

-   Modular services
-   Explainable AI
-   Reproducible ML
-   Strong typing
-   API-first design
-   Test-driven backend

------------------------------------------------------------------------

## Phase-wise Build Order

1.  Canonical schema
2.  Dataset adapters
3.  Database
4.  Feature engineering
5.  Genome Engine
6.  ML services
7.  FastAPI
8.  Frontend
9.  AI reasoning
10. Deployment
