# NutriSolve — Sprint 1 Frontend Implementation

**Team Member:** Affan Bin Rizwan  
**Role:** Frontend Developer  
**Technology:** Vue.js 3, Vite, JavaScript  
**Sprint:** Sprint 1 — Foundation & Core Architecture  
**GitHub Branch:** `development/affan`

## 1. Overview

Sprint 1 focused on establishing the frontend foundation of NutriSolve and integrating the initial patient and dietitian interfaces with the backend.

The frontend implementation is included in the shared Sprint 1 source-code commit. This document records the frontend responsibilities assigned to Affan and provides a reference for reviewing the implementation.

## 2. Assigned Jira Tasks

| Jira ID | Description | Recorded Jira Status |
|---|---|---|
| KAN-64 | Set up Vue 3/Vite project and shared navigation | Done |
| KAN-65 | Design Figma login and registration screens | To Do |
| KAN-66 | Implement Vue login and registration forms | Done |
| KAN-67 | Design and implement dietitian dashboard shell | Done |
| KAN-68 | Design patient information form and connect to API | Done |

## 3. Frontend Architecture

The frontend uses Vue.js with Vite.

Relevant implementation files include:

- `frontend/src/App.vue`
- `frontend/src/main.js`
- `frontend/package.json`
- `frontend/vite.config.js`
- `frontend/index.html`

The application communicates with the FastAPI backend through HTTP requests.

## 4. Implemented Functionality

### 4.1 Vue Application Foundation — KAN-64

The project includes a Vue 3 application configured with Vite.

The initial frontend provides the foundation for authentication and role-specific application interfaces.

### 4.2 Login and Registration — KAN-66

The application includes user authentication forms connected to the backend.

The frontend supports account registration and login using the available authentication APIs.

### 4.3 Dietitian Dashboard — KAN-67

The application includes an initial dietitian dashboard interface.

The dashboard supports viewing patient information made available through the backend's authorized patient-assignment workflow.

### 4.4 Patient Information Form — KAN-68

The frontend provides patient information forms connected to the patient profile APIs.

These forms support entering and updating patient details.

## 5. Testing and Verification

The following checks should be performed and their results recorded during the Sprint 1 review:

- Verify frontend installation and successful Vite build.
- Verify registration and login behavior.
- Verify patient profile submission and retrieval.
- Verify authorized dietitian dashboard access.
- Verify role-specific navigation and error handling.

Test results must be recorded separately. A listed check does not imply that it has passed.

## 6. Outstanding Work

The following items require additional verification or completion:

- KAN-65: Provide and verify the Figma authentication design evidence.
- KAN-66: Review login validation messages and resolve the previously identified error-handling issue.
- Confirm the parent user stories satisfy their complete acceptance criteria.

## 7. GitHub Evidence

The original Sprint 1 frontend implementation was included in the shared integration history and merged into `main` through Pull Request #3.

This documentation commit records the frontend implementation and assigned responsibilities. It does not replace or alter the original implementation commit.

## 8. Conclusion

Sprint 1 established NutriSolve's initial Vue frontend, authentication forms, patient information interface, and dietitian dashboard foundation.

Further UI redesign, testing, and feature improvements are planned for subsequent development work.