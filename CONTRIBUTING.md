# Contributing to CommerceForge

Thank you for contributing to **CommerceForge**.

## 1. Branching Model

- `main`: Production-ready branch.
- `develop`: Integration branch.
- `feature/<feature-name>`: Feature branches.
- `fix/<fix-name>`: Bugfix branches.

## 2. Commit Message Guidelines

Use conventional commits:
- `feat(catalog): add generic variant attribute support`
- `fix(orders): resolve stock reservation race condition on checkout`
- `docs(api): update OpenAPI response envelopes`
- `test(payments): add Paystack signature verification tests`

## 3. Pull Request Checklist

1. Code adheres to architecture rules (thin views, service/selector pattern).
2. Automated tests are included and passing.
3. Formatter and linter checks pass with zero errors.
4. Documentation and API schemas are updated.
