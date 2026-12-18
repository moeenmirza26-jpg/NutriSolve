# NutriSolve — Sprint 1 Backend Implementation

**Team Member:** Moeen Mirza  
**Role:** Backend Developer  
**Sprint:** Sprint 1 — Foundation & Core Architecture  
**Technology:** Python, FastAPI, PostgreSQL, JWT Authentication  
**GitHub Branch:** `development/moeen`

## 1. Overview

Sprint 1 focused on establishing NutriSolve's backend foundation, including authentication, role-based authorization, PostgreSQL integration, and patient profile management.

The backend implementation was included in the shared Sprint 1 Git history and integrated into the main repository through Pull Request #3.

This document records the backend responsibilities assigned to Moeen and provides technical evidence references.

## 2. Assigned Jira Tasks

| Jira ID | Description | Recorded Jira Status |
|---|---|---|
| KAN-57 | Set up FastAPI authentication module | Done |
| KAN-58 | Implement registration and login endpoints with password hashing | Done |
| KAN-59 | Implement role-based route authorization | In Progress |
| KAN-60 | Design PostgreSQL user and patient schemas | Done |
| KAN-61 | Implement patient profile APIs | Done |

## 3. Backend Architecture

NutriSolve uses a Python FastAPI backend connected to a PostgreSQL database.

The primary backend modules include:

- `backend/main.py` — FastAPI application and route configuration.
- `backend/auth.py` — User authentication and authorization.
- `backend/database.py` — PostgreSQL connection management.
- `backend/patients.py` — Patient profile and assigned-patient endpoints.
- `backend/auth_schema.sql` — Authentication database schema.
- `backend/patient_schema.sql` — Patient profile database schema.

## 4. Authentication Implementation

**Related Tasks:** KAN-57, KAN-58

The authentication module provides account registration and login functionality.

Passwords are hashed using Argon2 through the `pwdlib` library.

JWT tokens support authenticated API requests.

The backend distinguishes patient and dietitian roles.

## 5. Role-Based Authorization

**Related Task:** KAN-59

The backend includes role-aware access restrictions for protected endpoints.

Patient and dietitian functionality is separated using authentication and authorization checks.

Dietitian access to patient records is based on patient assignments.

### Outstanding Verification

KAN-59 remains In Progress because additional negative authorization tests are required.

These should verify that:

- Unauthenticated requests cannot access protected endpoints.
- Patients cannot access dietitian-only endpoints.
- Dietitians cannot access unassigned patient records.
- Invalid or expired tokens are rejected.

## 6. PostgreSQL Database

**Related Task:** KAN-60

The backend uses PostgreSQL to store authentication and patient information.

Relevant tables include:

- `auth_users`
- `patient_profiles`
- `dietitian_patient_assignments`

Database connection settings are supplied through environment variables.

Sensitive credentials must not be stored in GitHub.

## 7. Patient Management APIs

**Related Task:** KAN-61

The backend includes patient profile management functionality.

Relevant endpoints include:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/patients/me` | Retrieve authenticated patient's profile |
| PUT | `/patients/me` | Create or update authenticated patient's profile |
| GET | `/patients/assigned` | Retrieve assigned patients for a dietitian |
| GET | `/patients/assigned/{patient_id}` | Retrieve an authorized assigned patient |

These endpoints support the initial patient and dietitian workflows.

## 8. Testing and Verification

The backend contains automated authentication and nutrition-related tests.

Relevant files include:

- `backend/tests/test_auth_core.py`
- `backend/tests/test_nutrition.py`

The existing test suite provides preliminary verification of implemented functionality.

Additional authorization and integration tests remain necessary.

This documentation does not claim that new tests were executed during its creation.

## 9. Known Limitations

- Role-based access requires additional negative testing.
- Administrative account management requires further development.
- Google authentication is not yet implemented.
- Dietitian self-registration and approval workflows are planned for later development.
- The system is not yet a complete clinical meal-planning application.

## 10. GitHub Evidence

The original backend implementation was integrated into the shared repository through Pull Request #3.

This documentation is a new contribution recording the existing backend implementation and assigned Jira responsibilities.

It does not change the authorship or date of the original Sprint 1 implementation.

## 11. Conclusion

Sprint 1 established the core backend architecture of NutriSolve.

The implementation provides a foundation for secure authentication, patient management, database integration, and future nutrition-planning functionality.

Remaining authorization verification and additional features will be addressed through subsequent development and testing.