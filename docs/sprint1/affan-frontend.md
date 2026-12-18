# NutriSolve — Sprint 1 Frontend Implementation

**Team Member:** Affan Bin Rizwan  
**Role:** Frontend Developer  
**Technology:** Vue.js 3, Vite, JavaScript  
**Sprint:** Sprint 1 — Foundation & Core Architecture  
**GitHub Branch:** `development/affan`  
**Verification Date:** December 19, 2026

---

## 1. Overview

Sprint 1 focused on establishing the frontend foundation of NutriSolve and integrating the initial patient and dietitian interfaces with the backend.

The frontend implementation is included in the shared Sprint 1 source-code commit. This document records the frontend responsibilities assigned to Affan, design deliverables, implementation details, and verification evidence.

The initial frontend supports account registration, user login, patient information management, role-specific navigation, and an initial dietitian dashboard.

## 2. Assigned Jira Tasks

| Jira ID | Description | Jira Status |
|---|---|---|
| KAN-64 | Set up Vue 3/Vite project and shared navigation | Done |
| KAN-65 | Design Figma login and registration screens | Done |
| KAN-66 | Implement Vue login and registration forms | Done |
| KAN-67 | Design and implement dietitian dashboard shell | Done |
| KAN-68 | Design patient information form and connect to API | Done |
| KAN-42 | PB-034 — Login & Registration Pages | Done |

KAN-65 was verified against the existing NutriSolve Figma design file, and its design evidence was recorded in Jira.

KAN-42 was completed following manual testing reported by the project lead, confirming that the login and registration acceptance criteria were satisfied.

## 3. Frontend Architecture

The frontend uses Vue.js 3 with Vite and JavaScript.

Relevant implementation files include:

- `frontend/src/App.vue`
- `frontend/src/main.js`
- `frontend/package.json`
- `frontend/vite.config.js`
- `frontend/index.html`

The application communicates with the FastAPI backend through HTTP requests.

The frontend is responsible for presenting application forms, capturing user input, displaying validation and authentication feedback, and rendering appropriate application interfaces.

### 3.1 Frontend–Backend Integration

The frontend integrates with backend authentication and patient profile APIs.

The application supports registration and login workflows, authenticated patient profile access, and authorized dietitian access to assigned patient information.

Backend authorization remains responsible for enforcing access restrictions independently of frontend navigation.

## 4. Implemented Functionality

### 4.1 Vue Application Foundation — KAN-64

The project includes a Vue 3 application configured with Vite.

The frontend establishes the application structure and provides the foundation for authentication and role-specific interfaces.

**Jira Status:** Done

### 4.2 Login and Registration — KAN-66

The application includes user authentication forms connected to the backend.

The frontend supports account registration and login using the available authentication APIs.

The implemented functionality includes:

- User registration.
- User authentication through login.
- Email and password inputs.
- Registration form data collection.
- Client-side and backend validation feedback.
- Authentication error handling.
- Navigation to appropriate application interfaces.

**Jira Status:** Done

### 4.3 Dietitian Dashboard — KAN-67

The application includes an initial dietitian dashboard interface.

The dashboard supports viewing patient information made available through the backend's authorized patient-assignment workflow.

This implementation represents the initial dashboard foundation. Additional meal-planning features and dashboard improvements remain part of subsequent development.

**Jira Status:** Done

### 4.4 Patient Information Form — KAN-68

The frontend provides patient information forms connected to the patient profile APIs.

These forms support entering and updating patient details through the implemented backend endpoints.

**Jira Status:** Done

### 4.5 Figma Login and Registration Designs — KAN-65

The NutriSolve authentication screens were verified in the connected Figma design file.

**Design File:** [NutriSolve — Warm Nutrition Studio](https://www.figma.com/design/XGFf7mLWvKjDlN42FsocKv)

**Verified Design Frames:**

**PID-01 — Sign in**
- NutriSolve branding.
- Email address field.
- Password field.
- Sign-in button.
- Authentication page layout.

**PID-02 — Create an Account**
- NutriSolve branding.
- Full name field.
- Email address field.
- Password field.
- Create account button.
- Registration page layout.

Both design frames were inspected using the connected Figma integration on December 19, 2026.

The review confirmed that the required login and registration design deliverables existed in the Figma file.

The Figma inspection did not independently establish design authorship, responsive behavior, or working frontend functionality. These are separate from the design-deliverable verification.

**Jira Issue:** [KAN-65](https://moeenmirza26.atlassian.net/browse/KAN-65)

**Jira Status:** Done

## 5. Testing and Verification

Sprint 1 frontend verification includes design evidence, implementation review, and functional testing.

### 5.1 Authentication Testing — KAN-42

**User Story:** PB-034 — Login & Registration Pages

**Verification Date:** December 19, 2026

**Testing Method:** Manual functional testing.

**Test Confirmation:** Project lead.

The project lead reported completing the login and registration test scenarios and confirmed that the tested functionality was working.

| Test Case | Expected Result | Reported Result |
|---|---|---|
| Empty registration submission | Required field validation appears | Passed |
| Invalid email registration | Invalid email is rejected | Passed |
| Short password registration | Password validation appears | Passed |
| Valid user registration | Registration succeeds | Passed |
| Login with valid credentials | Authentication succeeds | Passed |
| Login with incorrect credentials | Authentication is rejected | Passed |
| Login error-message handling | Appropriate feedback is displayed | Passed |
| Backend authentication integration | API requests are processed successfully | Passed |

**Result:** All listed authentication scenarios were reported as passed during manual verification.

These results are based on the project lead's confirmation. They are not presented as a separately executed automated test suite.

### 5.2 Parent User Story Acceptance Criteria

KAN-42 specifies the following acceptance criteria:

**1. Inputs validated**

Reported as passed during manual testing of required fields, email format, and password validation.

**2. Errors shown**

Reported as passed during negative login and registration scenarios.

**3. Backend connected**

Reported as passed during successful registration and login workflows.

**Acceptance Review:** Passed based on the reported manual functional verification.

**Jira Status:** Done

### 5.3 Other Frontend Verification

The following areas are part of the broader frontend quality-assurance scope:

- Frontend installation and Vite build.
- Patient profile submission and retrieval.
- Authorized dietitian dashboard access.
- Role-specific navigation.
- Form error handling.
- Responsive layout behavior.

Completion of KAN-42 does not automatically establish that every broader frontend test has passed. These areas should retain their own test evidence as appropriate.

## 6. Outstanding Work and Future Improvements

The Figma authentication design task (KAN-65) and the parent login and registration story (KAN-42) have been completed in Jira.

Further improvements planned for subsequent development include:

- Additional automated frontend testing.
- Expanded negative and boundary-value test coverage.
- Responsive design improvements.
- Further authentication user-experience refinements.
- Role-specific dashboard enhancements.
- Improved accessibility and user feedback.
- Integration of upcoming dietary requirements and meal-planning features.

The broader dietitian dashboard and application permissions should continue to be verified against their respective parent user-story acceptance criteria.

## 7. GitHub Evidence

The original Sprint 1 frontend implementation was included in the shared integration history and merged into `main` through Pull Request #3.

The frontend documentation is maintained in:

`docs/sprint1/affan-frontend.md`

The existing documentation records the implemented frontend foundation and Affan's assigned responsibilities.

This revision additionally records:

- KAN-65 Figma design verification.
- Verified authentication design frames.
- KAN-42 manual functional test results.
- Updated Jira completion statuses.
- Links to supporting Figma and Jira evidence.

This documentation update records verification evidence and does not replace, modify, or retroactively attribute the original shared implementation commits.

## 8. References

**Figma Design File:**  
https://www.figma.com/design/XGFf7mLWvKjDlN42FsocKv

**Jira KAN-42 — Login & Registration Pages:**  
https://moeenmirza26.atlassian.net/browse/KAN-42

**Jira KAN-65 — Figma Authentication Designs:**  
https://moeenmirza26.atlassian.net/browse/KAN-65

**Jira KAN-66 — Vue Authentication Forms:**  
https://moeenmirza26.atlassian.net/browse/KAN-66

**GitHub Repository:**  
https://github.com/moeenmirza26-jpg/NutriSolve

## 9. Conclusion

Sprint 1 established the initial Vue frontend architecture for NutriSolve, including authentication forms, a patient information interface, and the dietitian dashboard foundation.

The Figma login and registration designs were verified through the connected Figma integration.

The login and registration workflows were reported as successfully tested by the project lead, and the parent user story KAN-42 was marked Done following the acceptance review.

This document provides a consolidated record of Sprint 1 frontend implementation responsibilities, design evidence, and reported functional verification.

Further user-interface improvements, extended testing, and feature integrations will continue in subsequent sprints.