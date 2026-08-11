# 05_ML_PIPELINE.md

# HELIX Machine Learning Pipeline (v1.0)

## Purpose

The ML Pipeline transforms raw business events into an explainable
Business Genome. The LLM does not compute business health---it explains
the structured outputs produced by this pipeline.

------------------------------------------------------------------------

# Pipeline Overview

    Raw Datasets
          │
          ▼
    Dataset Adapters
          │
          ▼
    Canonical Business Model
          │
          ▼
    Feature Engineering
          │
          ▼
    ML Models
          │
          ▼
    Business Genome Engine
          │
          ▼
    Business Embeddings
          │
          ▼
    Digital Twin
          │
          ▼
    AI Reasoning Layer

------------------------------------------------------------------------

# Data Sources

-   Olist E-commerce
-   IEEE-CIS Fraud Detection
-   PaySim
-   Online Retail II
-   M5 Forecasting
-   Telco Customer Churn

Each dataset is mapped into the Canonical Business Model.

------------------------------------------------------------------------

# Feature Engineering

Target: 120--150 explainable features.

## Transaction

-   Payment success rate
-   Average order value
-   Transaction velocity
-   Refund ratio
-   Failed payment ratio

## Customer

-   RFM score
-   Customer lifetime value
-   Churn probability
-   Repeat purchase interval

## Revenue

-   7/30/90 day revenue
-   Revenue volatility
-   Seasonality
-   Growth trend

## Operations

-   Delivery delay
-   Cancellation rate
-   Inventory turnover
-   Fulfillment efficiency

## Risk

-   Fraud score
-   Chargeback rate
-   Anomaly score
-   Refund spike index

------------------------------------------------------------------------

# Model Layer

## Fraud Detection

Model: - XGBoost

Input: Transaction + payment features

Output: Fraud probability

------------------------------------------------------------------------

## Churn Prediction

Model: - LightGBM

Output: Customer churn probability

------------------------------------------------------------------------

## Revenue Forecast

Model: - Prophet (or equivalent)

Output: Short-term revenue forecast

------------------------------------------------------------------------

## Anomaly Detection

Model: - Isolation Forest

Output: Operational anomaly score

------------------------------------------------------------------------

## Merchant Segmentation

Model: - K-Means

Output: Merchant archetype cluster

------------------------------------------------------------------------

# Business Genome Engine

Inputs: - Engineered features - ML model outputs

Produces six explainable systems:

  System         Description
  -------------- ------------------------------
  Growth         Sustainable expansion
  Cash Flow      Financial stability
  Customer       Loyalty & retention
  Operations     Operational efficiency
  Risk           Fraud & operational exposure
  Adaptability   Readiness for change

Each score includes: - Value (0--100) - Confidence - Top contributing
features - Historical trend

------------------------------------------------------------------------

# Genome Vector

Example

    Growth        91
    Cash Flow     78
    Customer      84
    Operations    73
    Risk          68
    Adaptability  89

Stored as both structured fields and a normalized numeric vector.

------------------------------------------------------------------------

# Business Embeddings

Genome vectors are projected into dense embeddings (pgvector).

Applications: - Similar merchant search - Benchmarking - Clustering -
Recommendations

------------------------------------------------------------------------

# Digital Twin

The Digital Twin is generated from: - Current genome - Historical
trends - Forecast outputs

Supports simulations such as: - Reduce refunds - Increase payment
success - Price changes - Expansion scenarios

Outputs directional impacts with confidence estimates.

------------------------------------------------------------------------

# Explainability

Every prediction must expose: - Input features - Feature importance -
Model confidence - Timestamp - Model version

No opaque scores.

------------------------------------------------------------------------

# Evaluation

## Classification

-   Precision
-   Recall
-   F1
-   ROC-AUC

## Forecasting

-   MAE
-   RMSE

## Genome

-   Stability
-   Consistency
-   Explainability coverage

------------------------------------------------------------------------

# Model Registry

Track: - Model version - Training dataset - Hyperparameters - Metrics -
Deployment status

------------------------------------------------------------------------

# Guiding Principles

-   Explainability first
-   Modular models
-   Reproducible pipelines
-   Dataset-agnostic design
-   LLMs consume evidence, not raw data
-   Every genome score must be traceable to measurable business signals
