# EduPredict — FastAPI Authentication and API Design

**Version:** 0.1  
**Date:** 19 December 2026  
**Status:** Initial design; implementation not yet verified.

## 1. Responsibilities

- FastAPI exposes application endpoints and applies request validation.
- MongoDB stores login identities, role definitions, and limited application records.
- Passwords are hashed before storage; plaintext passwords are never persisted.
- Authentication establishes the caller's identity.
- Authorization checks permissions for each protected operation.
- Educational history and analytical files are stored in HDFS, not copied wholesale into MongoDB.

## 2. Initial account and role model

Use the `users` and `roles` collection contracts in `DATA_DICTIONARY.md`.

Initial roles are proposed, not specified by the academic document:
- `admin`: manages accounts, roles, student master records, and application configuration.
- `analyst`: runs approved analytical workflows and reads permitted results.
- `viewer`: reads permitted dashboards and reports.

A user can have more than one role (`role_ids`). Effective permissions are the union of permissions granted by assigned roles. Start with least privilege. Do not create a public administrator-registration endpoint.

## 3. Authentication flow

1. Client sends username/email and password to `POST /api/v1/auth/login` over HTTPS in a deployed environment.
2. FastAPI looks up the normalised account in MongoDB.
3. FastAPI verifies the submitted password against the stored Argon2id hash.
4. Reject disabled/pending accounts and invalid credentials with a generic response.
5. On success, issue a short-lived signed access token containing the user identifier and minimal claims (subject, issued-at, expiry, token identifier).
6. Protected requests provide the bearer token.
7. FastAPI validates signature, expiry, and token claims, loads current account status/permissions as required, then applies permission checks.
8. Logout is client-side token disposal for a stateless access token. If immediate revocation is required, add a revocation/session store in a later security milestone.

Do not place password hashes, personal student details, or a full permission catalogue in the token. Do not log passwords or bearer tokens.

## 4. Initial API surface

| Method | Path | Purpose | Permission |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Authenticate and issue access token | Public, rate-limited |
| `GET` | `/api/v1/auth/me` | Return current account profile and permissions | Authenticated |
| `POST` | `/api/v1/auth/logout` | Client logout acknowledgement; revocation only if implemented | Authenticated |
| `GET` | `/api/v1/users` | List accounts | `users:read` |
| `POST` | `/api/v1/users` | Create account | `users:manage` |
| `PATCH` | `/api/v1/users/{user_id}` | Update status/roles/profile | `users:manage` |
| `GET` | `/api/v1/roles` | List roles | `roles:read` |
| `POST` | `/api/v1/roles` | Create/update role definitions | `roles:manage` |
| `GET` | `/api/v1/students` | List permitted student master records | `students:read` |
| `POST` | `/api/v1/students` | Create student master record | `students:manage` |
| `GET` | `/api/v1/students/{student_id}` | Read student master record | `students:read` |
| `PATCH` | `/api/v1/students/{student_id}` | Update student master record | `students:manage` |
| `GET` | `/health` | Basic service health | Public, no sensitive details |

Add analytics and ingestion endpoints only after the HDFS pipeline contract is implemented.

## 5. Suggested backend structure

```text
backend/
  app/
    main.py
    api/
      routes/
        auth.py
        users.py
        roles.py
        students.py
        health.py
    core/
      config.py
      security.py
      permissions.py
    db/
      mongo.py
      indexes.py
    models/
      user.py
      role.py
      student.py
    schemas/
      auth.py
      user.py
      role.py
      student.py
    services/
      auth_service.py
      user_service.py
      student_service.py
```

Keep database access out of route handlers where practical. Validate inputs with Pydantic schemas. Keep configuration in environment variables and provide `.env.example` with placeholders only.

## 6. Security baseline

- Use Argon2id password hashing through a maintained password-hashing library.
- Use a strong random signing secret from environment configuration; never commit it.
- Require HTTPS when deployed beyond localhost.
- Rate-limit login attempts when feasible.
- Return generic invalid-credential errors to reduce account enumeration.
- Enforce unique indexes for usernames and emails.
- Check account status and permissions on protected operations.
- Validate ObjectId/path inputs and avoid leaking internal database errors.
- Exclude password hashes and secrets from response schemas and logs.
- Use least-privilege MongoDB credentials.
- Back up MongoDB and protect backups.
- Do not expose MongoDB or Hadoop administrative ports publicly.

## 7. Implementation acceptance checks

- A user can be created without returning a password hash.
- A student profile can exist without a login account.
- A staff account can exist without a student profile.
- Correct credentials succeed; incorrect credentials fail.
- Disabled accounts cannot authenticate.
- Expired or invalid tokens are rejected.
- A viewer cannot call an admin-only endpoint.
- An analyst cannot manage user accounts unless explicitly granted that permission.
- Duplicate username/email creation is rejected.
- Secrets and passwords do not appear in logs or Git.
