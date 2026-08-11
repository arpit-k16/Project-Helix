# 03_DATABASE_DESIGN.md

# HELIX Database Design (v1.0)

## Overview

HELIX uses PostgreSQL as the primary relational database and pgvector
for business embeddings. All external datasets are transformed into a
canonical schema before storage.

------------------------------------------------------------------------

# High-Level Domains

-   Identity
-   Commerce
-   Payments
-   Customer
-   Risk
-   Features
-   Genome
-   Simulation
-   AI

------------------------------------------------------------------------

# Core Tables

## merchants

  Column          Type        Notes
  --------------- ----------- ----------------------
  merchant_id     UUID (PK)   Unique merchant
  name            TEXT        Merchant name
  industry        TEXT        Industry
  country         TEXT        Country
  business_size   TEXT        SMB, Mid, Enterprise
  currency        TEXT        ISO currency
  created_at      TIMESTAMP   Created time

## customers

  Column             Type
  ------------------ ------
  customer_id (PK)   UUID
  merchant_id (FK)   UUID
  segment            TEXT
  signup_date        DATE
  city               TEXT

## products

  Column             Type
  ------------------ ---------
  product_id (PK)    UUID
  merchant_id (FK)   UUID
  category           TEXT
  price              NUMERIC
  margin             NUMERIC
  inventory_qty      INTEGER

## orders

  Column             Type
  ------------------ -----------
  order_id (PK)      UUID
  merchant_id (FK)   UUID
  customer_id (FK)   UUID
  order_status       TEXT
  total_amount       NUMERIC
  shipping_days      INTEGER
  delivered_at       TIMESTAMP

## transactions

  Column                Type
  --------------------- -----------
  transaction_id (PK)   UUID
  order_id (FK)         UUID
  merchant_id (FK)      UUID
  amount                NUMERIC
  payment_method        TEXT
  status                TEXT
  timestamp             TIMESTAMP

## refunds

  Column                Type
  --------------------- -----------
  refund_id (PK)        UUID
  transaction_id (FK)   UUID
  amount                NUMERIC
  reason                TEXT
  processed_at          TIMESTAMP

## reviews

  Column           Type
  ---------------- ---------
  review_id (PK)   UUID
  order_id (FK)    UUID
  rating           INTEGER
  sentiment        TEXT

------------------------------------------------------------------------

# Feature Store

## merchant_features

Stores engineered features used by ML.

  Column          Type
  --------------- ------------------
  merchant_id     UUID
  feature_name    TEXT
  feature_value   DOUBLE PRECISION
  generated_at    TIMESTAMP

Primary Key: (merchant_id, feature_name, generated_at)

------------------------------------------------------------------------

# Genome Store

## merchant_genome

  Column         Type
  -------------- -----------
  merchant_id    UUID
  growth         REAL
  cash_flow      REAL
  customer       REAL
  operations     REAL
  risk           REAL
  adaptability   REAL
  fitness        REAL
  confidence     REAL
  generated_at   TIMESTAMP

------------------------------------------------------------------------

# Embeddings

## merchant_embeddings

Requires pgvector.

  Column         Type
  -------------- -------------
  merchant_id    UUID
  embedding      VECTOR(512)
  generated_at   TIMESTAMP

Used for: - similarity search - clustering - recommendations

------------------------------------------------------------------------

# Simulations

## simulation_runs

  Column          Type
  --------------- -----------
  simulation_id   UUID
  merchant_id     UUID
  scenario        JSONB
  genome_before   JSONB
  genome_after    JSONB
  created_at      TIMESTAMP

------------------------------------------------------------------------

# AI Insights

## ai_reports

  Column        Type
  ------------- -----------
  report_id     UUID
  merchant_id   UUID
  report_type   TEXT
  summary       TEXT
  evidence      JSONB
  created_at    TIMESTAMP

------------------------------------------------------------------------

# Relationships

merchants ├── customers ├── products ├── orders │ ├── transactions │ │
└── refunds │ └── reviews ├── merchant_features ├── merchant_genome ├──
merchant_embeddings ├── simulation_runs └── ai_reports

------------------------------------------------------------------------

# Index Strategy

-   transactions(merchant_id, timestamp)
-   orders(customer_id)
-   merchant_features(merchant_id, feature_name)
-   merchant_genome(merchant_id, generated_at)
-   merchant_embeddings USING ivfflat (pgvector)

------------------------------------------------------------------------

# Design Principles

-   UUID primary keys
-   JSONB for flexible AI artifacts
-   Immutable feature snapshots
-   Versioned genome generations
-   Canonical schema independent of source datasets

This schema is the foundation for the Business Genome Engine and future
live integrations.
