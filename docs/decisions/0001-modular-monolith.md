# ADR 0001: Modular Monolith Architecture

## Status
Accepted

## Context
We need a reusable single-vendor e-commerce platform that can be deployed cleanly for different commercial clients while keeping operational costs and maintenance overhead low.

## Decision
Adopt a **Modular Monolith** pattern using Django and Django REST Framework for backend business domains, combined with a React + TypeScript frontend.

## Consequences
- **Positive:** Single database transaction boundary, straightforward deployments, zero microservice network latency, simplified local development and testing.
- **Negative:** Requires rigorous discipline to ensure Django apps do not create cyclic cross-domain dependencies; enforced by service/selector layer separation.
