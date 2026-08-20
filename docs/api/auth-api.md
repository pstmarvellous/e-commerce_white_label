# Authentication & Accounts API Specification

Base Path: `/api/v1/auth/`

---

## 1. Endpoints

### 1.1 Register User
- **Method / Path:** `POST /api/v1/auth/register/`
- **Auth:** Public
- **Request Body:**
```json
{
  "email": "customer@example.com",
  "password": "SecurePassword123!",
  "first_name": "Jane",
  "last_name": "Doe",
  "phone_number": "+1234567890"
}
```
- **Response (201 Created):**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": "uuid-v4",
      "email": "customer@example.com",
      "first_name": "Jane",
      "last_name": "Doe",
      "phone_number": "+1234567890",
      "is_active": true,
      "is_verified": false,
      "profile": {
        "avatar": null,
        "date_of_birth": null,
        "default_currency": "USD"
      }
    },
    "tokens": {
      "access": "jwt.access.token",
      "refresh": "jwt.refresh.token"
    },
    "verification_token": "random_token_string"
  },
  "message": "Registration successful. Please verify your email."
}
```

---

### 1.2 Login
- **Method / Path:** `POST /api/v1/auth/login/`
- **Auth:** Public
- **Request Body:**
```json
{
  "email": "customer@example.com",
  "password": "SecurePassword123!"
}
```
- **Response (200 OK):**
```json
{
  "success": true,
  "data": {
    "user": { ... },
    "tokens": {
      "access": "jwt.access.token",
      "refresh": "jwt.refresh.token"
    }
  },
  "message": "Login successful."
}
```

---

### 1.3 Refresh Token
- **Method / Path:** `POST /api/v1/auth/refresh/`
- **Auth:** Public
- **Request Body:**
```json
{
  "refresh": "jwt.refresh.token"
}
```
- **Response (200 OK):**
```json
{
  "success": true,
  "data": {
    "access": "new.jwt.access.token",
    "refresh": "new.rotated.jwt.refresh.token"
  },
  "message": "Token refreshed successfully."
}
```

---

### 1.4 Logout
- **Method / Path:** `POST /api/v1/auth/logout/`
- **Auth:** Bearer Token
- **Request Body:**
```json
{
  "refresh": "jwt.refresh.token"
}
```
- **Response (200 OK):**
```json
{
  "success": true,
  "data": {},
  "message": "Logged out successfully."
}
```

---

### 1.5 Verify Email
- **Method / Path:** `POST /api/v1/auth/verify-email/`
- **Auth:** Public
- **Request Body:**
```json
{
  "token": "verification_token_string"
}
```
- **Response (200 OK):**
```json
{
  "success": true,
  "data": {
    "user": { ... }
  },
  "message": "Email verified successfully."
}
```

---

### 1.6 Password Reset Request
- **Method / Path:** `POST /api/v1/auth/password-reset/`
- **Auth:** Public
- **Request Body:**
```json
{
  "email": "customer@example.com"
}
```
- **Response (200 OK):**
```json
{
  "success": true,
  "data": {},
  "message": "If an account with this email exists, a password reset link has been sent."
}
```

---

### 1.7 Password Reset Confirm
- **Method / Path:** `POST /api/v1/auth/password-reset-confirm/`
- **Auth:** Public
- **Request Body:**
```json
{
  "token": "reset_token_string",
  "new_password": "NewSecurePassword123!"
}
```
- **Response (200 OK):**
```json
{
  "success": true,
  "data": {},
  "message": "Password has been successfully reset. You can now login with your new password."
}
```

---

### 1.8 Profile Details & Update
- **Method / Path:** `GET /api/v1/auth/profile/` or `GET /api/v1/auth/me/`
- **Auth:** Bearer Token
- **Method / Path:** `PATCH /api/v1/auth/profile/`
- **Request Body:**
```json
{
  "first_name": "Jane",
  "last_name": "Doe",
  "phone_number": "+1234567890",
  "default_currency": "USD"
}
```
