# KAN-103 test cases: nutrition requirements display

Tester: Muddassar. Screen built by Affan.

Accounts (made-up, local database): `dietitian@example.com` and `patient@example.com`, assigned to each other.
The test patient is an adult with no medical conditions.

Automated tests to run first, from `frontend`: `node --test tests/*.test.js`

## Manual cases

| ID | Checks | Steps | Expected result |
|---|---|---|---|
| N01 | An estimate is shown | Dietitian: open the patient, choose Male under Nutrition requirements, click Get estimate. | Energy and nutrient figures appear, with a "Based on" line matching the saved age, height, weight and activity. |
| N02 | Changing sex clears the old figures | Choose Female. Then click Get estimate. | The old figures disappear at once; the new ones are different. |
| N03 | The goal is noted | With the saved goal Gain weight, get an estimate. | A note says the estimate is not adjusted for that goal. |
| N04 | No estimate with a medical condition | Edit the patient, tick Type 2 diabetes, save. Then remove it again. | With the condition, no estimate is offered and the reason is shown. |
| N05 | Calculator agrees with the patient page | Open the Calculator and enter the same age, sex, height, weight and activity. | The figures are the same as on the patient page. |
| N06 | Calculator refuses a child's age | Enter age 18 and calculate. | No result; a message asks for 19 or more. |
| N07 | Patients do not get the estimate | Sign in as the patient and look at the menu and My profile. | There is no Calculator and no Nutrition requirements card. |

## Not covered

Checking the figures against the published equations, mobile layout and screen readers.
