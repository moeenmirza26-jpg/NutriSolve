# KAN-104 test cases: weight goal field

Tester: Muddassar. Screen built by Affan.

Accounts (made-up, local database): `dietitian@example.com` and `patient@example.com`, assigned to each other.

Automated tests to run first, from `frontend`: `node --test tests/*.test.js`

## Manual cases

| ID | Checks | Steps | Expected result |
|---|---|---|---|
| W01 | Only one goal can be chosen | Patient: Edit profile. Click each weight goal in turn. | Three choices (Lose, Maintain, Gain weight); only one is selected at a time. |
| W02 | The goal is saved | Choose Lose weight, save, refresh, open Edit. | The profile shows Lose weight and the same choice is selected. |
| W03 | Dietitian sees and changes it | Dietitian opens the patient, changes the goal to Gain weight and saves. Patient refreshes. | Both show Gain weight. |

## Not covered

A profile with no goal yet, the older "General health" goal (automated tests only), mobile layout and screen readers.
