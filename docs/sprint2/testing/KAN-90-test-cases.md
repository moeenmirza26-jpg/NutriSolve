# KAN-90 test cases: conditions and allergies screen

Tester: Muddassar. Screen built by Affan.

Accounts (made-up, local database): `dietitian@example.com` and `patient@example.com`, assigned to each other.
Use a normal browser window for the patient and an InPrivate window for the dietitian.

Automated tests to run first, from `frontend`: `node --test tests/*.test.js`

## Manual cases

| ID | Checks | Steps | Expected result |
|---|---|---|---|
| M01 | Answers are required | Patient: fill in the profile but leave allergies and conditions empty. Save. | Not saved. Each field shows a message asking to tick, type, or tick "No known ...". |
| M02 | Ticked allergies are saved | Tick Peanuts and Milk, tick "No known medical conditions". Save, then refresh the page and sign in again. | "Peanuts, Milk" is shown, before and after. |
| M03 | Other text is saved with ticks | Edit: keep Peanuts, type `Mango` in Other allergies. Save. | Peanuts, the other ticked items and Mango are all shown. |
| M04 | Saved answers fill the form | Open Edit again. | The same boxes are ticked and Other shows `Mango`. |
| M05 | "No known allergies" clears the answers | Tick "No known allergies". | Ticks and Other text are cleared and disabled. After saving, "None known" is shown. |
| M06 | Unticking "No known" restores nothing | Edit, untick "No known allergies", Save without choosing anything. | Not saved; a message asks for an answer. |
| M07 | "None" with a ticked item | Tick Eggs and type `None` in Other allergies. Save. | Not saved; the message says to remove "None" or untick the items. |
| M08 | "None" typed alone | Untick everything, type `none` in Other. Save, then open Edit. | "None known" is shown, and the "No known allergies" box is ticked. |
| M09 | Medical conditions follow the same rules | Repeat M02, M05 and M07 with medical conditions. | Same behaviour as allergies. |
| M10 | Cancel does not save | Change a tick, press Cancel, choose "Discard changes". | A discard question appears, and the saved answers are unchanged. |
| M11 | Dietitian sees the same answers | Patient saves Peanuts. Dietitian opens the patient list and the patient page. | Peanuts is shown in both places. |
| M12 | Dietitian's edit reaches the patient | Dietitian adds Eggs and saves. Patient refreshes. | The patient sees Peanuts and Eggs. |
| M13 | An outdated save cannot remove an allergy | Patient opens Edit. Dietitian adds Fish and saves. Patient then saves without reloading. | "Your changes were not saved" is shown. Fish is still saved. "Load latest answers" shows it. |

## Not covered

Screen reader use, mobile layout, the invite flow, and checking the stored rows in the database directly.
