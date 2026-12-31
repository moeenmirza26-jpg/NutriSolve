# KAN-97 test results: recipe screens

- **Ticket:** KAN-97 (screen built by Affan)
- **Date:** 2026-12-31
- **Tester:** Muddassar
- **Commit tested:** `daaf0830b7134e9604575b27403ebc1771756e67`
- **Source files:** `frontend/src/components/RecipesPage.vue`, `RecipePage.vue`, `RecipeForm.vue`, `IngredientFields.vue`, `frontend/src/lib/recipes.js`, `frontend/src/App.vue`
- **Test files:** `frontend/tests/*.test.js`, `docs/sprint2/testing/KAN-97-test-cases.md`
- **Data:** made-up accounts on the local database

## Summary

- Automated frontend tests (whole frontend): 130 run, 130 passed, 0 failed, 0 skipped.
- Manual browser cases: 10 run, 10 passed.

## Manual cases

Run by the tester in the browser. The actual results are the tester's pass report; no screenshots were kept.

| ID | Checks | Expected | Actual | Result |
|---|---|---|---|---|
| R01 | Admin can add a recipe | Saved as Draft; Salt shows 0 g, Free sugars shows Not known, allergens show None found. | As expected (tester report) | Pass |
| R02 | Unchecked allergens are flagged | The recipe says it is not fully checked. | As expected (tester report) | Pass |
| R03 | Allergens are shown | Milk is shown for the recipe and no longer "not fully checked". | As expected (tester report) | Pass |
| R04 | "Contains" needs a ticked allergen | Refused: "Tick at least one allergen, or choose another answer." | As expected (tester report) | Pass |
| R05 | Required fields | Errors for recipe name, servings, ingredient name and amount; nothing saved. | As expected (tester report) | Pass |
| R06 | Wrong numbers are refused | Each is refused with a message; nothing saved. | As expected (tester report) | Pass |
| R07 | Duplicate name is refused | "A recipe with that name already exists." | As expected (tester report) | Pass |
| R08 | Cancel does not save | A discard question appears; calories are unchanged. | As expected (tester report) | Pass |
| R09 | Dietitian can only read | The recipe is visible; there is no Add recipe or Edit recipe button. | As expected (tester report) | Pass |
| R10 | Patient has no recipes | No recipe list is available. | As expected (tester report) | Pass |

## Automated tests

Run from `frontend`:

```text
node --test tests/*.test.js
```

Full output:

```text
✔ registration "Abcdefg!" (3.257ms)
✔ registration "LongerPassword!" (0.3709ms)
✔ registration "Abcdef!" (0.1348ms)
✔ registration "abcdefg!" (0.3417ms)
✔ registration "Abcdefgh" (0.3816ms)
✔ registration "Abcdefg " (0.221ms)
✔ uppercase email registration=true (0.1742ms)
✔ uppercase email registration=false (0.0998ms)
✔ legacy password at sign-in (0.1918ms)
✔ invalid sign-in email (0.2537ms)
✔ sign-in 422 regression (0.2867ms)
✔ sign-in 401 (0.1343ms)
✔ sign-in uppercase API response (0.1069ms)
✔ new password accepted when it meets the rules and matches (0.4705ms)
✔ new password confirmation mismatch (0.1289ms)
✔ new password rejected when weak (0.1569ms)
✔ the diet codes and limits match the API (3.949ms)
✔ a saved record and an empty record are both read (0.4537ms)
✔ an error or malformed reply is never read as empty preferences (0.4233ms)
✔ saving an unchanged form sends the saved record back (0.6056ms)
✔ a save sends the time of the record it was opened from, exactly as the server wrote it (0.354ms)
✔ an empty form can be saved and still sends every field (0.4908ms)
✔ editing the form does not change the saved record (0.3879ms)
✔ an added food is trimmed, and blank text adds nothing (0.4835ms)
✔ a duplicate is ignored and the first spelling is kept (0.2812ms)
✔ a food in the other list is refused (0.5917ms)
✔ a food can have 50 characters but not 51 (0.248ms)
✔ a list can have 30 foods but not 31 (0.3797ms)
✔ text that is typed but not added is saved (0.187ms)
✔ text that is typed but not added is checked (0.2408ms)
✔ the budget is empty or a whole number in range (0.3313ms)
✔ a budget that is not a number is an error, not a cleared budget (0.2108ms)
✔ server errors go to their field (0.5092ms)
✔ an unknown server error becomes a general message (1.6127ms)
✔ failed requests get a clear message (0.2476ms)
✔ the card shows labels, and empty answers as not answered (52.9447ms)
✔ token is read from the hash part of the address (2.0892ms)
✔ missing or empty token gives an empty string (0.2905ms)
✔ unknown link is invalid (0.2373ms)
✔ expired link is expired (0.1742ms)
✔ used link is used (0.3634ms)
✔ server error is unreachable, not invalid (0.353ms)
✔ pending, expired and failed get labels; accepted and none do not (0.2435ms)
✔ taken email on resend gives the email message (0.3179ms)
✔ already-accepted resend gives the server message, not the email one (0.3219ms)
✔ bad email on resend asks for lowercase (0.3242ms)
✔ a complete profile is ready, with decimals sent as numbers and no sex guessed (4.9174ms)
✔ each missing field is named and nothing is sent (2.3134ms)
✔ unanswered medical conditions are missing, not "none" (0.6181ms)
✔ all missing fields are listed together (0.3772ms)
✔ a recorded condition stops the estimate, even when other fields are missing (0.4716ms)
✔ a complete reply is returned unchanged (0.4807ms)
✔ a reply with a missing or wrong field is refused (0.6016ms)
✔ a 422 names the field and uses the limit from the server (0.4874ms)
✔ a 422 without a known field has a general message (0.3446ms)
✔ other failures have a clear message (0.7135ms)
✔ an unknown activity level is shown as it is (0.3642ms)
✔ shows every value as the server sent it, with units, labelled as an estimate (3504.8269ms)
✔ no share of energy is shown, because the server does not send one (17.6977ms)
✔ the Calculator shows the same values (4.4382ms)
✔ no sex is chosen at first, and an answer is required (0.8534ms)
✔ the button is disabled while the estimate is requested (0.653ms)
✔ a failed request shows its message and can be tried again (0.6151ms)
✔ a loading profile shows a loading message only (0.3141ms)
✔ a profile that failed to load can be tried again (1.3915ms)
✔ a patient without a profile is asked to have one completed (0.5904ms)
✔ missing fields are named, with a way to edit the profile (0.8353ms)
✔ a recorded condition is named and hides any estimate (0.4696ms)
✔ a goal to lose or gain weight says the estimate is not adjusted for it (2.4748ms)
✔ the tick boxes match the codes the API accepts (8.0608ms)
✔ ticking and unticking keeps the order of the options (0.9407ms)
✔ changing a tick keeps a code the form does not know (0.572ms)
✔ "No known" clears both the ticks and the text (0.5256ms)
✔ unticking "No known" leaves the answer empty and unanswered (0.4168ms)
✔ a ticked item with empty text can be saved (0.7571ms)
✔ text alone or "No known" alone can be saved (0.3316ms)
✔ an empty or blank answer cannot be saved (0.4883ms)
✔ "None" typed next to a ticked item cannot be saved (0.505ms)
✔ a saved profile loads its ticks and text (0.6689ms)
✔ a saved "None" loads as the "No known" box (0.4226ms)
✔ a profile without lists still loads, and typed text is not turned into ticks (0.2987ms)
✔ editing the loaded ticks does not change the saved profile (0.221ms)
✔ ticks and trimmed text are sent (0.3229ms)
✔ "No known" sends "None" with empty lists, so stored codes are cleared (0.19ms)
✔ ticked items are shown with their labels, before the other text (0.6076ms)
✔ an unknown code is shown, not hidden (0.1647ms)
✔ "None" shows as none known, and an empty answer or no profile as not answered (0.1866ms)
✔ there are three goal choices: lose, maintain and gain weight (3.2664ms)
✔ the goals match the ones the API accepts (2.5726ms)
✔ every saved goal loads and is sent back unchanged, general_health included (0.9786ms)
✔ changing another field keeps general_health (0.3109ms)
✔ a missing goal stays empty and never gets a default (0.4111ms)
✔ the whole profile is sent in the shape the API expects (0.3496ms)
✔ the profile pages have a label for every goal (0.2974ms)
✔ saving over a profile sends back the time it was last saved (0.6439ms)
✔ a first profile has no saved time, and creating one does not send the field (0.5219ms)
✔ the nutrients, units and limits match the API (4.7602ms)
✔ admins manage, dietitians only view, and everyone else gets neither (0.4575ms)
✔ a recipe and a list are read, and an empty list is valid (0.5575ms)
✔ an error or malformed reply is never read as a recipe or an empty list (0.2913ms)
✔ a missing field is malformed, not unknown (0.664ms)
✔ saving an unchanged recipe sends the same values back (1.4342ms)
✔ editing the form does not change the saved recipe (0.2898ms)
✔ an empty nutrient is null and a typed 0 is 0 (0.2756ms)
✔ nutrients accept their limits and refuse everything else (2.436ms)
✔ servings must be a whole number from 1 to 50 (0.7643ms)
✔ names are required, collapsed, and limited after collapsing (0.7516ms)
✔ amounts are above 0, up to 10000, with 2 decimals (0.3425ms)
✔ a recipe has 1 to 50 ingredients (0.8629ms)
✔ a blank ingredient row is an error on that row (0.1357ms)
✔ a new recipe starts with unknown nutrients and unchecked allergens (0.1877ms)
✔ not checked, none found and ticked allergens are sent as three different answers (0.1707ms)
✔ "contains" with nothing ticked is an error, not "none found" (0.105ms)
✔ one ingredient shows its own allergen answer (0.2052ms)
✔ a recipe is complete only when every ingredient was checked (0.3439ms)
✔ an unknown nutrient is shown as not known, and 0 as 0 (30.3408ms)
✔ amounts and statuses are readable (0.5642ms)
✔ a page asks for one extra recipe and never shows it (0.2654ms)
✔ the page range counts from 1 (0.1096ms)
✔ server errors go to their field and ingredient row (0.3153ms)
✔ a duplicate name goes under the name (0.1046ms)
✔ an unknown server error becomes a general message (0.2006ms)
✔ failed requests get a clear message (0.2695ms)
✔ shows three radio buttons in one named group (3017.0373ms)
✔ the first radio button has the id that the form focuses (0.9008ms)
✔ nothing is chosen for a new profile (1.3482ms)
✔ only the saved goal is chosen (1.7784ms)
✔ a saved general_health is shown in a note and is not swapped for a choice (0.8974ms)
✔ an error is linked to the group (0.8888ms)
✔ no calorie advice is shown (1.6591ms)
ℹ tests 130
ℹ suites 0
ℹ pass 130
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 4270.4187
```

## Bugs found

None in these cases.

## Not covered

Paging past 20 recipes, the limit of 50 ingredients, approved recipes (the screen has no approve button), removing recipes (no delete button), mobile layout and screen readers.
