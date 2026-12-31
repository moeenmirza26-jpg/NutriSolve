# KAN-103 test results: nutrition requirements display

- **Ticket:** KAN-103 (screen built by Affan)
- **Date:** 2026-12-31
- **Tester:** Muddassar
- **Commit tested:** `dd96d3f91b523d8b1c07a61f4553d0802bed1661`
- **Source files:** `frontend/src/components/NutritionCard.vue`, `NutritionEstimate.vue`, `CalculatorPage.vue`, `frontend/src/lib/nutrition.js`, `frontend/src/App.vue`
- **Test files:** `frontend/tests/*.test.js`, `docs/sprint2/testing/KAN-103-test-cases.md`
- **Data:** made-up accounts on the local database

## Summary

- Automated frontend tests (whole frontend): 130 run, 130 passed, 0 failed, 0 skipped.
- Manual browser cases: 7 run, 7 passed.

## Manual cases

Run by the tester in the browser. The actual results are the tester's pass report; no screenshots were kept.

| ID | Checks | Expected | Actual | Result |
|---|---|---|---|---|
| N01 | An estimate is shown | Energy and nutrient figures appear, with a "Based on" line matching the saved age, height, weight and activity. | As expected (tester report) | Pass |
| N02 | Changing sex clears the old figures | The old figures disappear at once; the new ones are different. | As expected (tester report) | Pass |
| N03 | The goal is noted | A note says the estimate is not adjusted for that goal. | As expected (tester report) | Pass |
| N04 | No estimate with a medical condition | With the condition, no estimate is offered and the reason is shown. | As expected (tester report) | Pass |
| N05 | Calculator agrees with the patient page | The figures are the same as on the patient page. | As expected (tester report) | Pass |
| N06 | Calculator refuses a child's age | No result; a message asks for 19 or more. | As expected (tester report) | Pass |
| N07 | Patients do not get the estimate | There is no Calculator and no Nutrition requirements card. | As expected (tester report) | Pass |

## Automated tests

Run from `frontend`:

```text
node --test tests/*.test.js
```

Full output:

```text
✔ registration "Abcdefg!" (4.9273ms)
✔ registration "LongerPassword!" (0.3675ms)
✔ registration "Abcdef!" (0.2117ms)
✔ registration "abcdefg!" (0.2059ms)
✔ registration "Abcdefgh" (0.2547ms)
✔ registration "Abcdefg " (0.2212ms)
✔ uppercase email registration=true (0.229ms)
✔ uppercase email registration=false (0.2121ms)
✔ legacy password at sign-in (0.3249ms)
✔ invalid sign-in email (0.4771ms)
✔ sign-in 422 regression (0.4589ms)
✔ sign-in 401 (0.1809ms)
✔ sign-in uppercase API response (0.1358ms)
✔ new password accepted when it meets the rules and matches (0.5376ms)
✔ new password confirmation mismatch (0.1245ms)
✔ new password rejected when weak (0.171ms)
✔ the diet codes and limits match the API (4.6032ms)
✔ a saved record and an empty record are both read (3.4803ms)
✔ an error or malformed reply is never read as empty preferences (0.4503ms)
✔ saving an unchanged form sends the saved record back (0.7717ms)
✔ a save sends the time of the record it was opened from, exactly as the server wrote it (0.4069ms)
✔ an empty form can be saved and still sends every field (0.5881ms)
✔ editing the form does not change the saved record (0.4767ms)
✔ an added food is trimmed, and blank text adds nothing (0.6828ms)
✔ a duplicate is ignored and the first spelling is kept (0.4425ms)
✔ a food in the other list is refused (0.713ms)
✔ a food can have 50 characters but not 51 (0.4023ms)
✔ a list can have 30 foods but not 31 (0.5319ms)
✔ text that is typed but not added is saved (0.2853ms)
✔ text that is typed but not added is checked (0.3392ms)
✔ the budget is empty or a whole number in range (0.4808ms)
✔ a budget that is not a number is an error, not a cleared budget (0.2954ms)
✔ server errors go to their field (0.6296ms)
✔ an unknown server error becomes a general message (0.3088ms)
✔ failed requests get a clear message (0.2114ms)
✔ the card shows labels, and empty answers as not answered (61.2144ms)
✔ token is read from the hash part of the address (3.3225ms)
✔ missing or empty token gives an empty string (0.3219ms)
✔ unknown link is invalid (0.2285ms)
✔ expired link is expired (0.2148ms)
✔ used link is used (0.2489ms)
✔ server error is unreachable, not invalid (0.1725ms)
✔ pending, expired and failed get labels; accepted and none do not (0.2227ms)
✔ taken email on resend gives the email message (0.2657ms)
✔ already-accepted resend gives the server message, not the email one (0.3828ms)
✔ bad email on resend asks for lowercase (0.3726ms)
✔ a complete profile is ready, with decimals sent as numbers and no sex guessed (5.9072ms)
✔ each missing field is named and nothing is sent (2.1123ms)
✔ unanswered medical conditions are missing, not "none" (0.3871ms)
✔ all missing fields are listed together (0.3459ms)
✔ a recorded condition stops the estimate, even when other fields are missing (0.4072ms)
✔ a complete reply is returned unchanged (0.3572ms)
✔ a reply with a missing or wrong field is refused (0.5437ms)
✔ a 422 names the field and uses the limit from the server (0.5384ms)
✔ a 422 without a known field has a general message (0.3933ms)
✔ other failures have a clear message (0.7632ms)
✔ an unknown activity level is shown as it is (0.3443ms)
✔ shows every value as the server sent it, with units, labelled as an estimate (5216.2401ms)
✔ no share of energy is shown, because the server does not send one (21.112ms)
✔ the Calculator shows the same values (5.7865ms)
✔ no sex is chosen at first, and an answer is required (1.2528ms)
✔ the button is disabled while the estimate is requested (1.2033ms)
✔ a failed request shows its message and can be tried again (0.9131ms)
✔ a loading profile shows a loading message only (0.4544ms)
✔ a profile that failed to load can be tried again (1.6593ms)
✔ a patient without a profile is asked to have one completed (0.4063ms)
✔ missing fields are named, with a way to edit the profile (0.8392ms)
✔ a recorded condition is named and hides any estimate (0.4679ms)
✔ a goal to lose or gain weight says the estimate is not adjusted for it (2.6033ms)
✔ the tick boxes match the codes the API accepts (13.067ms)
✔ ticking and unticking keeps the order of the options (0.5619ms)
✔ changing a tick keeps a code the form does not know (0.2648ms)
✔ "No known" clears both the ticks and the text (0.6666ms)
✔ unticking "No known" leaves the answer empty and unanswered (0.417ms)
✔ a ticked item with empty text can be saved (0.6292ms)
✔ text alone or "No known" alone can be saved (0.3834ms)
✔ an empty or blank answer cannot be saved (0.7629ms)
✔ "None" typed next to a ticked item cannot be saved (0.8147ms)
✔ a saved profile loads its ticks and text (1.2705ms)
✔ a saved "None" loads as the "No known" box (0.5065ms)
✔ a profile without lists still loads, and typed text is not turned into ticks (0.3228ms)
✔ editing the loaded ticks does not change the saved profile (0.1757ms)
✔ ticks and trimmed text are sent (0.2074ms)
✔ "No known" sends "None" with empty lists, so stored codes are cleared (0.1312ms)
✔ ticked items are shown with their labels, before the other text (0.4873ms)
✔ an unknown code is shown, not hidden (0.1478ms)
✔ "None" shows as none known, and an empty answer or no profile as not answered (1.6757ms)
✔ there are three goal choices: lose, maintain and gain weight (3.7217ms)
✔ the goals match the ones the API accepts (4.2869ms)
✔ every saved goal loads and is sent back unchanged, general_health included (2.528ms)
✔ changing another field keeps general_health (0.3877ms)
✔ a missing goal stays empty and never gets a default (0.4173ms)
✔ the whole profile is sent in the shape the API expects (3.2983ms)
✔ the profile pages have a label for every goal (3.1529ms)
✔ saving over a profile sends back the time it was last saved (0.8829ms)
✔ a first profile has no saved time, and creating one does not send the field (0.4401ms)
✔ the nutrients, units and limits match the API (4.9939ms)
✔ admins manage, dietitians only view, and everyone else gets neither (0.3801ms)
✔ a recipe and a list are read, and an empty list is valid (0.3598ms)
✔ an error or malformed reply is never read as a recipe or an empty list (0.2433ms)
✔ a missing field is malformed, not unknown (0.4331ms)
✔ saving an unchanged recipe sends the same values back (1.5945ms)
✔ editing the form does not change the saved recipe (0.4484ms)
✔ an empty nutrient is null and a typed 0 is 0 (0.4971ms)
✔ nutrients accept their limits and refuse everything else (3.0197ms)
✔ servings must be a whole number from 1 to 50 (0.8275ms)
✔ names are required, collapsed, and limited after collapsing (0.7952ms)
✔ amounts are above 0, up to 10000, with 2 decimals (0.4303ms)
✔ a recipe has 1 to 50 ingredients (0.9238ms)
✔ a blank ingredient row is an error on that row (0.1981ms)
✔ a new recipe starts with unknown nutrients and unchecked allergens (0.1875ms)
✔ not checked, none found and ticked allergens are sent as three different answers (0.2011ms)
✔ "contains" with nothing ticked is an error, not "none found" (0.1325ms)
✔ one ingredient shows its own allergen answer (0.3109ms)
✔ a recipe is complete only when every ingredient was checked (0.5159ms)
✔ an unknown nutrient is shown as not known, and 0 as 0 (37.4578ms)
✔ amounts and statuses are readable (0.5571ms)
✔ a page asks for one extra recipe and never shows it (0.2412ms)
✔ the page range counts from 1 (0.08ms)
✔ server errors go to their field and ingredient row (0.2426ms)
✔ a duplicate name goes under the name (0.0769ms)
✔ an unknown server error becomes a general message (0.1869ms)
✔ failed requests get a clear message (0.2389ms)
✔ shows three radio buttons in one named group (4365.1935ms)
✔ the first radio button has the id that the form focuses (0.88ms)
✔ nothing is chosen for a new profile (1.4592ms)
✔ only the saved goal is chosen (2.0345ms)
✔ a saved general_health is shown in a note and is not swapped for a choice (1.1724ms)
✔ an error is linked to the group (0.999ms)
✔ no calorie advice is shown (2.2856ms)
ℹ tests 130
ℹ suites 0
ℹ pass 130
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 6062.0531
```

## Bugs found

None in these cases.

## Not covered

Checking the figures against the published equations, mobile layout, screen readers and other browsers.
