# KAN-93 and KAN-102 test results: food preferences and budget screen

- **Tickets:** KAN-93, KAN-102 (screen built by Affan)
- **Date:** 2026-12-31
- **Tester:** Muddassar
- **Commit tested:** `18adae213d639789c6320749c67e67fbdb149912`
- **Source files:** `frontend/src/components/PreferencesForm.vue`, `PreferencesCard.vue`, `FoodListField.vue`, `frontend/src/lib/foodPreferences.js`, `frontend/src/App.vue`
- **Test files:** `frontend/tests/*.test.js`, `docs/sprint2/testing/KAN-93-test-cases.md`
- **Data:** made-up accounts on the local database

## Summary

- Automated frontend tests: 130 run, 130 passed, 0 failed, 0 skipped.
- Manual browser cases: 12 run, 12 passed.

## Manual cases

Run by the tester in the browser. The actual results are the tester's pass report; no screenshots were kept.

| ID | Checks | Expected | Actual | Result |
|---|---|---|---|---|
| F01 | Choices are saved | Vegetarian, Daal, Karela, PKR 900, before and after refresh | As expected (tester report) | Pass |
| F02 | Text not yet added is saved | Liked foods includes Rice | As expected (tester report) | Pass |
| F03 | Repeats are ignored | No second Daal | As expected (tester report) | Pass |
| F04 | One food cannot be in both lists | Refused with a message | As expected (tester report) | Pass |
| F05 | Food can be removed | Rice gone after saving | As expected (tester report) | Pass |
| F06 | Wrong budgets are refused | Each value refused with the range message | As expected (tester report) | Pass |
| F07 | Budget limits are accepted | PKR 200 and PKR 10,000 saved | As expected (tester report) | Pass |
| F08 | Long food names are refused | 51 letters refused with a message | As expected (tester report) | Pass |
| F09 | Every answer is optional | All rows show Not answered | As expected (tester report) | Pass |
| F10 | Cancel does not save | Discard question; card unchanged | As expected (tester report) | Pass |
| F11 | Dietitian sees and edits them | Both accounts see the same values | As expected (tester report) | Pass |
| F12 | An outdated save is refused | Save refused; the newer budget 1200 kept | As expected (tester report) | Pass |

## Automated tests

Run from `frontend`:

```text
node --test tests/*.test.js
```

Full output:

```text
✔ registration "Abcdefg!" (4.0776ms)
✔ registration "LongerPassword!" (0.4401ms)
✔ registration "Abcdef!" (0.2065ms)
✔ registration "abcdefg!" (0.2022ms)
✔ registration "Abcdefgh" (15.8188ms)
✔ registration "Abcdefg " (0.2799ms)
✔ uppercase email registration=true (0.2367ms)
✔ uppercase email registration=false (0.1758ms)
✔ legacy password at sign-in (0.2619ms)
✔ invalid sign-in email (0.447ms)
✔ sign-in 422 regression (0.536ms)
✔ sign-in 401 (0.1729ms)
✔ sign-in uppercase API response (0.1936ms)
✔ new password accepted when it meets the rules and matches (0.6534ms)
✔ new password confirmation mismatch (0.156ms)
✔ new password rejected when weak (0.2022ms)
✔ the diet codes and limits match the API (24.4618ms)
✔ a saved record and an empty record are both read (0.5587ms)
✔ an error or malformed reply is never read as empty preferences (0.412ms)
✔ saving an unchanged form sends the saved record back (0.4857ms)
✔ a save sends the time of the record it was opened from, exactly as the server wrote it (0.2735ms)
✔ an empty form can be saved and still sends every field (0.3947ms)
✔ editing the form does not change the saved record (5.7461ms)
✔ an added food is trimmed, and blank text adds nothing (7.9761ms)
✔ a duplicate is ignored and the first spelling is kept (0.4117ms)
✔ a food in the other list is refused (0.6882ms)
✔ a food can have 50 characters but not 51 (5.6644ms)
✔ a list can have 30 foods but not 31 (0.6229ms)
✔ text that is typed but not added is saved (0.3267ms)
✔ text that is typed but not added is checked (0.3313ms)
✔ the budget is empty or a whole number in range (0.3687ms)
✔ a budget that is not a number is an error, not a cleared budget (0.207ms)
✔ server errors go to their field (0.3486ms)
✔ an unknown server error becomes a general message (0.1647ms)
✔ failed requests get a clear message (0.2962ms)
✔ the card shows labels, and empty answers as not answered (1236.7444ms)
✔ token is read from the hash part of the address (13.1393ms)
✔ missing or empty token gives an empty string (0.421ms)
✔ unknown link is invalid (0.3012ms)
✔ expired link is expired (0.282ms)
✔ used link is used (15.7459ms)
✔ server error is unreachable, not invalid (0.1872ms)
✔ pending, expired and failed get labels; accepted and none do not (0.2016ms)
✔ taken email on resend gives the email message (0.2022ms)
✔ already-accepted resend gives the server message, not the email one (0.3769ms)
✔ bad email on resend asks for lowercase (0.4128ms)
✔ a complete profile is ready, with decimals sent as numbers and no sex guessed (111.7434ms)
✔ each missing field is named and nothing is sent (3.481ms)
✔ unanswered medical conditions are missing, not "none" (0.7553ms)
✔ all missing fields are listed together (0.4829ms)
✔ a recorded condition stops the estimate, even when other fields are missing (0.7776ms)
✔ a complete reply is returned unchanged (0.6876ms)
✔ a reply with a missing or wrong field is refused (0.8362ms)
✔ a 422 names the field and uses the limit from the server (0.6596ms)
✔ a 422 without a known field has a general message (0.5178ms)
✔ other failures have a clear message (0.9379ms)
✔ an unknown activity level is shown as it is (0.4107ms)
✔ shows every value as the server sent it, with units, labelled as an estimate (12791.9878ms)
✔ no share of energy is shown, because the server does not send one (36.098ms)
✔ the Calculator shows the same values (10.2715ms)
✔ no sex is chosen at first, and an answer is required (2.0128ms)
✔ the button is disabled while the estimate is requested (1.4768ms)
✔ a failed request shows its message and can be tried again (1.4062ms)
✔ a loading profile shows a loading message only (0.6788ms)
✔ a profile that failed to load can be tried again (3.4892ms)
✔ a patient without a profile is asked to have one completed (0.9189ms)
✔ missing fields are named, with a way to edit the profile (1.5101ms)
✔ a recorded condition is named and hides any estimate (0.999ms)
✔ a goal to lose or gain weight says the estimate is not adjusted for it (7.4324ms)
✔ the tick boxes match the codes the API accepts (46.9834ms)
✔ ticking and unticking keeps the order of the options (0.3508ms)
✔ changing a tick keeps a code the form does not know (0.1423ms)
✔ "No known" clears both the ticks and the text (0.2085ms)
✔ unticking "No known" leaves the answer empty and unanswered (0.2508ms)
✔ a ticked item with empty text can be saved (0.3811ms)
✔ text alone or "No known" alone can be saved (0.1704ms)
✔ an empty or blank answer cannot be saved (0.3132ms)
✔ "None" typed next to a ticked item cannot be saved (0.2227ms)
✔ a saved profile loads its ticks and text (0.3537ms)
✔ a saved "None" loads as the "No known" box (0.2034ms)
✔ a profile without lists still loads, and typed text is not turned into ticks (0.2915ms)
✔ editing the loaded ticks does not change the saved profile (0.2513ms)
✔ ticks and trimmed text are sent (0.2472ms)
✔ "No known" sends "None" with empty lists, so stored codes are cleared (0.1034ms)
✔ ticked items are shown with their labels, before the other text (0.3865ms)
✔ an unknown code is shown, not hidden (0.1526ms)
✔ "None" shows as none known, and an empty answer or no profile as not answered (0.1516ms)
✔ there are three goal choices: lose, maintain and gain weight (36.2618ms)
✔ the goals match the ones the API accepts (44.2991ms)
✔ every saved goal loads and is sent back unchanged, general_health included (1.5628ms)
✔ changing another field keeps general_health (0.4522ms)
✔ a missing goal stays empty and never gets a default (0.6968ms)
✔ the whole profile is sent in the shape the API expects (0.5445ms)
✔ the profile pages have a label for every goal (0.4383ms)
✔ saving over a profile sends back the time it was last saved (0.5854ms)
✔ a first profile has no saved time, and creating one does not send the field (0.5241ms)
✔ the nutrients, units and limits match the API (3.7847ms)
✔ admins manage, dietitians only view, and everyone else gets neither (0.322ms)
✔ a recipe and a list are read, and an empty list is valid (0.3212ms)
✔ an error or malformed reply is never read as a recipe or an empty list (0.2169ms)
✔ a missing field is malformed, not unknown (0.3506ms)
✔ saving an unchanged recipe sends the same values back (1.1788ms)
✔ editing the form does not change the saved recipe (0.2667ms)
✔ an empty nutrient is null and a typed 0 is 0 (0.3058ms)
✔ nutrients accept their limits and refuse everything else (2.165ms)
✔ servings must be a whole number from 1 to 50 (0.7223ms)
✔ names are required, collapsed, and limited after collapsing (0.679ms)
✔ amounts are above 0, up to 10000, with 2 decimals (0.3381ms)
✔ a recipe has 1 to 50 ingredients (0.7964ms)
✔ a blank ingredient row is an error on that row (0.1677ms)
✔ a new recipe starts with unknown nutrients and unchecked allergens (0.1681ms)
✔ not checked, none found and ticked allergens are sent as three different answers (0.1874ms)
✔ "contains" with nothing ticked is an error, not "none found" (0.1043ms)
✔ one ingredient shows its own allergen answer (0.188ms)
✔ a recipe is complete only when every ingredient was checked (0.3122ms)
✔ an unknown nutrient is shown as not known, and 0 as 0 (964.3437ms)
✔ amounts and statuses are readable (0.8343ms)
✔ a page asks for one extra recipe and never shows it (0.6442ms)
✔ the page range counts from 1 (0.3146ms)
✔ server errors go to their field and ingredient row (0.4861ms)
✔ a duplicate name goes under the name (0.177ms)
✔ an unknown server error becomes a general message (0.3952ms)
✔ failed requests get a clear message (0.5403ms)
✔ shows three radio buttons in one named group (11851.4658ms)
✔ the first radio button has the id that the form focuses (1.0477ms)
✔ nothing is chosen for a new profile (1.3471ms)
✔ only the saved goal is chosen (2.063ms)
✔ a saved general_health is shown in a note and is not swapped for a choice (1.038ms)
✔ an error is linked to the group (1.0505ms)
✔ no calorie advice is shown (2.4626ms)
ℹ tests 130
ℹ suites 0
ℹ pass 130
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 16964.1396
```

## Bugs found

None in these cases.

## Not covered

The limit of 30 foods by hand, screen reader use, mobile layout, other browsers, and checking the stored database rows directly.
