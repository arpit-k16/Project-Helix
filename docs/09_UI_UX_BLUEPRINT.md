# 09_UI_UX_BLUEPRINT.md

# HELIX UI/UX Blueprint

## Product Experience Goal

HELIX should feel less like a dashboard and more like an AI command
center for understanding and evolving a business.

------------------------------------------------------------------------

# Global Navigation

    ┌──────────────────────────────────────────────┐
    │ Logo │ Search │ Notifications │ Profile      │
    ├──────────────┬───────────────────────────────┤
    │ Sidebar      │ Main Workspace                │
    │ Dashboard    │                               │
    │ Genome       │                               │
    │ AI Doctor    │                               │
    │ Digital Twin │                               │
    │ Reports      │                               │
    │ Settings     │                               │
    └──────────────┴───────────────────────────────┘

------------------------------------------------------------------------

# Screen Flow

1.  Welcome & Data Connection
2.  Genome Generation
3.  Business Dashboard
4.  Genome Explorer
5.  AI Doctor
6.  Scenario Lab
7.  Similar Businesses
8.  Reports
9.  Settings

------------------------------------------------------------------------

# Dashboard Layout

Top Row - Fitness Score - Revenue - Active Risks - Customer Health

Middle Row - Genome Radar - Revenue Trend - Mutation Feed

Bottom Row - AI Summary - Recommended Actions - Recent Simulations

------------------------------------------------------------------------

# Genome Explorer

Interaction: - Hover a gene → confidence + explanation - Click a gene →
evidence panel - Compare with previous genome versions

Visuals: - Radar chart - Trend chart - Feature contribution list

------------------------------------------------------------------------

# AI Doctor

Layout: - Diagnosis - Evidence - Recommendations - Follow-up chat

Every recommendation links to measurable signals.

------------------------------------------------------------------------

# Scenario Lab

Controls: - Slider: Price - Slider: Marketing Spend - Slider: Refund
Rate - Slider: Payment Success - Slider: Delivery Time

Output: - Before vs After Genome - Confidence - Expected directional
impact

------------------------------------------------------------------------

# Motion

-   Page transitions: 200 ms fade
-   KPI count-up animation
-   Smooth card elevation on hover
-   Skeleton loaders for async tasks

------------------------------------------------------------------------

# Empty States

Instead of blank pages: - Explain what the user can do next - Offer
sample datasets - Provide one-click demo mode

------------------------------------------------------------------------

# Error States

Errors should include: - Cause - Suggested action - Retry button -
Support link (future)

------------------------------------------------------------------------

# Responsive Strategy

Desktop: Full experience Tablet: Collapsible sidebar Mobile: Read-only
summary + AI chat

------------------------------------------------------------------------

# Demo Journey

1.  Upload dataset
2.  Generate Genome
3.  Open AI Doctor
4.  Run a simulation
5.  Compare with similar businesses
6.  Export executive report

This sequence is optimized for a 3--5 minute hackathon demonstration.

------------------------------------------------------------------------

# UX Principles

-   Show evidence before conclusions
-   Keep interactions under three clicks
-   Preserve user context between screens
-   Prefer progressive disclosure over dense dashboards
-   Make AI recommendations actionable
