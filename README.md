# HELIX
Business Intelligence / Business Genome Platform

## Current implementation:
- data ingestion
- canonical business data
- validation
- normalization
- feature engineering
- explainable evidence
- confidence scoring
- Redis ingestion worker
- feature APIs

## CURRENT STATUS:
Phase 1–5 implemented.
Phase 6 feature-engineering foundation implemented.
Some production SQL-backed feature calculations / runtime verification may still be incomplete.

## Architecture
Data Sources
    ↓
Ingestion
    ↓
Canonical Business Model
    ↓
Feature Engine
    ↓
Evidence + Confidence
    ↓
Future Business Genome
    ↓
Future AI Doctor / Digital Twin