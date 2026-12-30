# KAN-90 test results: conditions and allergies screen

- **Ticket:** KAN-90 (screen built by Affan)
- **Date:** 2026-12-31
- **Tester:** Muddassar
- **Commit tested:** `dcec616b65f742cb08a8b107e0f863cd67bbb52d`
- **Source files:** `frontend/src/components/PatientForm.vue`, `NoneOrTextField.vue`, `MyProfilePage.vue`, `PatientPage.vue`, `PatientsPage.vue`, `frontend/src/lib/patientAnswers.js`, `patientProfile.js`, `patientFormat.js`, `frontend/src/App.vue`
- **Test files:** `frontend/tests/*.test.js`, `docs/sprint2/testing/KAN-90-test-cases.md`
- **Data:** made-up accounts on the local database

## Summary

- Automated frontend tests: 130 run, 130 passed, 0 failed, 0 skipped.
- Manual browser cases: 13 run, 13 passed.

## Manual cases

Run by the tester in Microsoft Edge. Screenshots were shared during testing and are not stored in the repository.

| ID | Checks | Expected | Actual | Result | Evidence |
|---|---|---|---|---|---|
| M01 | Answers are required | Not saved; both fields ask for an answer | As expected | Pass | Screenshot (allergies message); tester report (conditions message) |
| M02 | Ticked allergies are saved | Peanuts, Milk shown before and after refresh | As expected | Pass | Screenshot (saved profile); tester report (after refresh) |
| M03 | Other text is saved with ticks | Peanuts, Milk and Mango shown | As expected | Pass | Tester report |
| M04 | Saved answers fill the form | Same ticks, Other shows Mango | Peanuts and Milk ticked, Other shows Mango | Pass | Screenshot |
| M05 | "No known allergies" clears answers | Cleared, disabled, saved as None known | As expected | Pass | Tester report |
| M06 | Unticking restores nothing | Not saved until answered | As expected | Pass | Tester report |
| M07 | "None" with a ticked item | Not saved, message shown | As expected | Pass | Tester report |
| M08 | "None" typed alone | Saved as None known, box ticked on reopen | As expected | Pass | Tester report |
| M09 | Conditions follow the same rules | Save, refuse None with a tick, clear | As expected | Pass | Tester report |
| M10 | Cancel does not save | Discard question; saved answers unchanged | As expected | Pass | Tester report |
| M11 | Dietitian sees the same answers | Peanuts in list and patient page | As expected | Pass | Screenshot (patient page); tester report (list) |
| M12 | Dietitian's edit reaches patient | Patient sees Peanuts and Eggs | As expected | Pass | Tester report |
| M13 | Outdated save cannot remove an allergy | Save refused; newer Fish kept | As expected | Pass | Tester report |

During M09, a save was refused because the tester had unticked "No known allergies" and left allergies empty. That is the expected behaviour.

## Automated tests

Run from `frontend`:

```text
node --test tests/*.test.js
```

Full output:

```text
✔ registration "Abcdefg!" (6.2211ms)
✔ registration "LongerPassword!" (0.4597ms)
✔ registration "Abcdef!" (0.2305ms)
✔ registration "abcdefg!" (0.1989ms)
✔ registration "Abcdefgh" (2.1417ms)
✔ registration "Abcdefg " (0.3212ms)
✔ uppercase email registration=true (0.2726ms)
✔ uppercase email registration=false (0.2603ms)
✔ legacy password at sign-in (0.3805ms)
✔ invalid sign-in email (0.4492ms)
✔ sign-in 422 regression (0.5102ms)
✔ sign-in 401 (0.1784ms)
✔ sign-in uppercase API response (0.1772ms)
✔ new password accepted when it meets the rules and matches (0.6417ms)
✔ new password confirmation mismatch (0.165ms)
✔ new password rejected when weak (0.216ms)
✔ the diet codes and limits match the API (12.0109ms)
✔ a saved record and an empty record are both read (0.6839ms)
✔ an error or malformed reply is never read as empty preferences (0.6671ms)
✔ saving an unchanged form sends the saved record back (4.0141ms)
✔ a save sends the time of the record it was opened from, exactly as the server wrote it (0.6322ms)
✔ an empty form can be saved and still sends every field (8.9135ms)
✔ editing the form does not change the saved record (2.5634ms)
✔ an added food is trimmed, and blank text adds nothing (0.9187ms)
✔ a duplicate is ignored and the first spelling is kept (0.585ms)
✔ a food in the other list is refused (1.033ms)
✔ a food can have 50 characters but not 51 (0.4561ms)
✔ a list can have 30 foods but not 31 (0.7688ms)
✔ text that is typed but not added is saved (0.3703ms)
✔ text that is typed but not added is checked (0.4153ms)
✔ the budget is empty or a whole number in range (0.5995ms)
✔ a budget that is not a number is an error, not a cleared budget (0.3675ms)
✔ server errors go to their field (0.7874ms)
✔ an unknown server error becomes a general message (2.3929ms)
✔ failed requests get a clear message (0.3209ms)
✔ the card shows labels, and empty answers as not answered (420.3767ms)
✔ token is read from the hash part of the address (3.233ms)
✔ missing or empty token gives an empty string (0.4496ms)
✔ unknown link is invalid (0.3496ms)
✔ expired link is expired (0.2832ms)
✔ used link is used (0.3014ms)
✔ server error is unreachable, not invalid (0.2405ms)
✔ pending, expired and failed get labels; accepted and none do not (0.3117ms)
✔ taken email on resend gives the email message (0.3529ms)
✔ already-accepted resend gives the server message, not the email one (0.7838ms)
✔ bad email on resend asks for lowercase (0.5988ms)
✔ a complete profile is ready, with decimals sent as numbers and no sex guessed (15.7759ms)
✔ each missing field is named and nothing is sent (3.3871ms)
✔ unanswered medical conditions are missing, not "none" (0.622ms)
✔ all missing fields are listed together (0.3969ms)
✔ a recorded condition stops the estimate, even when other fields are missing (0.544ms)
✔ a complete reply is returned unchanged (0.5426ms)
✔ a reply with a missing or wrong field is refused (0.6907ms)
✔ a 422 names the field and uses the limit from the server (0.6807ms)
✔ a 422 without a known field has a general message (0.4887ms)
✔ other failures have a clear message (0.7645ms)
✔ an unknown activity level is shown as it is (0.4046ms)
✔ shows every value as the server sent it, with units, labelled as an estimate (12100.1824ms)
✔ no share of energy is shown, because the server does not send one (31.7691ms)
✔ the Calculator shows the same values (11.9528ms)
✔ no sex is chosen at first, and an answer is required (2.1796ms)
✔ the button is disabled while the estimate is requested (1.6237ms)
✔ a failed request shows its message and can be tried again (1.6415ms)
✔ a loading profile shows a loading message only (0.8701ms)
✔ a profile that failed to load can be tried again (3.6778ms)
✔ a patient without a profile is asked to have one completed (1.1976ms)
✔ missing fields are named, with a way to edit the profile (1.9632ms)
✔ a recorded condition is named and hides any estimate (0.9543ms)
✔ a goal to lose or gain weight says the estimate is not adjusted for it (5.0717ms)
✔ the tick boxes match the codes the API accepts (20.7983ms)
✔ ticking and unticking keeps the order of the options (0.6529ms)
✔ changing a tick keeps a code the form does not know (0.2664ms)
✔ "No known" clears both the ticks and the text (0.3989ms)
✔ unticking "No known" leaves the answer empty and unanswered (0.3285ms)
✔ a ticked item with empty text can be saved (0.569ms)
✔ text alone or "No known" alone can be saved (0.2679ms)
✔ an empty or blank answer cannot be saved (0.5796ms)
✔ "None" typed next to a ticked item cannot be saved (0.5919ms)
✔ a saved profile loads its ticks and text (1.1446ms)
✔ a saved "None" loads as the "No known" box (0.6264ms)
✔ a profile without lists still loads, and typed text is not turned into ticks (5.4398ms)
✔ editing the loaded ticks does not change the saved profile (0.3748ms)
✔ ticks and trimmed text are sent (0.2948ms)
✔ "No known" sends "None" with empty lists, so stored codes are cleared (0.1645ms)
✔ ticked items are shown with their labels, before the other text (0.7089ms)
✔ an unknown code is shown, not hidden (0.2959ms)
✔ "None" shows as none known, and an empty answer or no profile as not answered (0.2423ms)
✔ there are three goal choices: lose, maintain and gain weight (4.3654ms)
✔ the goals match the ones the API accepts (5.4525ms)
✔ every saved goal loads and is sent back unchanged, general_health included (1.6174ms)
✔ changing another field keeps general_health (0.5192ms)
✔ a missing goal stays empty and never gets a default (0.6233ms)
✔ the whole profile is sent in the shape the API expects (0.774ms)
✔ the profile pages have a label for every goal (0.477ms)
✔ saving over a profile sends back the time it was last saved (0.4819ms)
✔ a first profile has no saved time, and creating one does not send the field (0.4762ms)
✔ the nutrients, units and limits match the API (6.1906ms)
✔ admins manage, dietitians only view, and everyone else gets neither (0.6682ms)
✔ a recipe and a list are read, and an empty list is valid (0.7227ms)
✔ an error or malformed reply is never read as a recipe or an empty list (0.4821ms)
✔ a missing field is malformed, not unknown (1.0811ms)
✔ saving an unchanged recipe sends the same values back (2.4762ms)
✔ editing the form does not change the saved recipe (0.5249ms)
✔ an empty nutrient is null and a typed 0 is 0 (0.5699ms)
✔ nutrients accept their limits and refuse everything else (3.7827ms)
✔ servings must be a whole number from 1 to 50 (1.0918ms)
✔ names are required, collapsed, and limited after collapsing (1.0636ms)
✔ amounts are above 0, up to 10000, with 2 decimals (0.544ms)
✔ a recipe has 1 to 50 ingredients (1.3714ms)
✔ a blank ingredient row is an error on that row (0.3164ms)
✔ a new recipe starts with unknown nutrients and unchecked allergens (0.412ms)
✔ not checked, none found and ticked allergens are sent as three different answers (0.4029ms)
✔ "contains" with nothing ticked is an error, not "none found" (0.1902ms)
✔ one ingredient shows its own allergen answer (0.3618ms)
✔ a recipe is complete only when every ingredient was checked (0.7729ms)
✔ an unknown nutrient is shown as not known, and 0 as 0 (128.6608ms)
✔ amounts and statuses are readable (1.8062ms)
✔ a page asks for one extra recipe and never shows it (0.8208ms)
✔ the page range counts from 1 (0.3358ms)
✔ server errors go to their field and ingredient row (0.8044ms)
✔ a duplicate name goes under the name (0.3641ms)
✔ an unknown server error becomes a general message (0.5285ms)
✔ failed requests get a clear message (0.5806ms)
✔ shows three radio buttons in one named group (10583.2041ms)
✔ the first radio button has the id that the form focuses (5.8453ms)
✔ nothing is chosen for a new profile (4.1284ms)
✔ only the saved goal is chosen (6.076ms)
✔ a saved general_health is shown in a note and is not swapped for a choice (2.5237ms)
✔ an error is linked to the group (4.2365ms)
✔ no calorie advice is shown (7.9847ms)
ℹ tests 130
ℹ suites 0
ℹ pass 130
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 13395.2397
```

## Bugs found

None in these cases.

## Not covered

Screen reader use, mobile layout, other browsers, the invite flow, and checking the stored database rows directly. The backend fixes for KAN-108 to KAN-116 were not retested here.
