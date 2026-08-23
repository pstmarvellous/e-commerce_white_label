# Changelog

All notable changes to the **CommerceForge** platform will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Monorepo foundation setup (Phase 0).
- Root documentation files (`README.md`, `ARCHITECTURE.md`, `DEVELOPMENT.md`, `SECURITY.md`, `API.md`, `AGENTS.md`).
- Docker Compose development and production specifications.
- Makefile for developer workflows.
- Multi-image file upload support in backoffice `ProductFormModal` with primary thumbnail selection and deletion.
- Role and permission serialization (`roles`, `permissions`, `is_staff`, `is_superuser`) in `UserProfileSerializer`.
- Product image upload (`uploadProductImage`) and deletion (`deleteProductImage`) endpoints in admin API client.

### Fixed
- Django 5.0 template context shallow-copy compatibility for Python 3.14 in `django.template.context.BaseContext.__copy__`.
- Stale JWT token request poisoning on public and authentication endpoints in frontend `api-client.ts`.
- Token extraction and navigation redirect in `AdminLoginPage.tsx`.
- Admin backoffice API client endpoint URL mapping to match Django backend REST routes (`/catalog/admin/categories/`, `/catalog/admin/products/`, `/catalog/admin/attributes/`, `/inventory/admin/`, `/orders/admin/list/`).
- Product creation modal response parsing and variant/image chaining.
