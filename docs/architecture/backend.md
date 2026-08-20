# Backend Architecture & Domain Standards

## 1. Domain Structure & Layer Rules

Each domain application lives under `backend/apps/<domain>/` and implements:
- `models.py`: Persistent database entities and model invariants.
- `services.py`: State-changing business logic, external API calls, and transactions.
- `selectors.py`: Read queries and data retrievals.
- `serializers.py`: Data input validation and output serialization.
- `views.py`: Thin HTTP view classes handling status codes and invoking services/selectors.
- `exceptions.py`: Domain-specific application errors inheriting from `ApplicationError`.

## 2. Authentication & Accounts Domain (`apps/accounts`)
- **Identity Model:** Custom `User` model using normalized `email` as unique username.
- **Tokens:** SimpleJWT for stateless access/refresh tokens with rotation and blacklist revocation.
- **Verification & Password Reset:** Dedicated single-use `EmailVerificationToken` and `PasswordResetToken` entities with expiration timestamps.
- **Security:** Enumeration-resistant password reset responses and Django validator enforcement on registration/password updates.
