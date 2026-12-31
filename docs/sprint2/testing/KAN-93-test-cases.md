# KAN-93 and KAN-102 test cases: food preferences and budget screen

Tester: Muddassar. Screen built by Affan.

Accounts (made-up, local database): `dietitian@example.com` and `patient@example.com`, assigned to each other.
Use a normal browser window for the patient and an InPrivate window for the dietitian.
The card is under **My profile** (patient) and on the patient page (dietitian).

Automated tests to run first, from `frontend`: `node --test tests/*.test.js`

## Manual cases

| ID | Checks | Steps | Expected result |
|---|---|---|---|
| F01 | Choices are saved | Patient: Edit food preferences. Choose Vegetarian, add liked food `Daal` with Add, add disliked food `Karela` with Enter, budget `900`. Save, then refresh. | The card shows Vegetarian, Daal, Karela and PKR 900, before and after. |
| F02 | Text not yet added is saved | Edit, type `Rice` in Liked foods, do not press Add. Save. | Rice is in the liked foods. |
| F03 | Repeats are ignored | Edit, add ` daal ` (small letters, extra spaces) to Liked foods. | No second Daal appears. |
| F04 | One food cannot be in both lists | Edit, add `karela` to Liked foods. | Not added; the message says it is already in the other list. |
| F05 | Food can be removed | Edit, remove Rice with its X button. Save. | Rice is gone from the card. |
| F06 | Wrong budgets are refused | Edit, try `199`, `10001`, `1500.5`, `1,500` and `abc`, pressing Save each time. | Each is refused with "Enter a whole number from 200 to 10000, or leave it empty." |
| F07 | Budget limits are accepted | Save `200`, then save `10000`. | Both save; the card shows PKR 200 and then PKR 10,000. |
| F08 | Long food names are refused | Add a food name of 51 letters. | Not added; the message says to use 50 characters or fewer. |
| F09 | Every answer is optional | Remove all foods, choose "Not answered", clear the budget. Save. | Saved; all four rows show "Not answered". |
| F10 | Cancel does not save | Change the budget, press Cancel, choose "Discard changes". | A discard question appears, and the card is unchanged. |
| F11 | Dietitian sees and edits them | Dietitian opens the patient page, adds disliked food `Okra` and saves. Patient refreshes. | Both see the same preferences, including Okra. |
| F12 | An outdated save is refused | Patient opens Edit. Dietitian changes the budget and saves. Patient then saves without reloading. | "Your changes were not saved" is shown, the dietitian's budget is kept, and "Load latest answers" shows it. |

## Not covered

The limit of 30 foods by hand, screen reader use, mobile layout, and checking the stored rows in the database directly.
