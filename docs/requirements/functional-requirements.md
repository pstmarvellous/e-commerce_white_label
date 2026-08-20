# Functional Requirements: Accounts & Authentication

## 1. User Registration & Lifecycle
- Customers can create accounts with an email, password, name, and phone number.
- System ensures unique email addresses (case-insensitive).
- Passwords must pass Django's standard validators (minimum 8 characters, common password check, numeric/attribute check).
- Upon registration, an `EmailVerificationToken` is generated and assigned.

## 2. Authentication & Session Management
- Users authenticate via Email and Password.
- On successful login, the system issues a short-lived JWT Access Token (60m) and a long-lived Refresh Token (7d).
- Refreshing tokens rotates the refresh token (`ROTATE_REFRESH_TOKENS = True`) and blacklists previous tokens (`BLACKLIST_AFTER_ROTATION = True`).
- Logout explicitly invalidates the refresh token.

## 3. Account Recovery & Verification
- Password reset requests return standard responses regardless of whether the email exists to prevent user enumeration.
- Valid reset tokens expire after 1 hour and cannot be reused.
- Email verification confirms account ownership and updates `is_verified = True`.

## 4. User Profiles
- Authenticated users can retrieve and patch their personal profile (`first_name`, `last_name`, `phone_number`, `date_of_birth`, `default_currency`, `avatar`).
