# KAN-98 test results: recipe nutrients and retrieval

| | |
|---|---|
| Ticket | KAN-98 |
| Date | 2026-12-29 |
| Tester | Muddassar (tests written and run with Claude Code) |
| Commit tested | `9d2be4919bda75607b3d824c4ac1268a25f46bff` (`development/muddassar`, clean and matching `origin` before the run) |
| Environment | Windows 11, Python 3.13.5, FastAPI 0.165.1, Pydantic 2.14.4, Starlette 1.11.0, psycopg 3.3.9, PostgreSQL 19.0 (temporary local cluster, UTF8, no locale) |

## Summary

**Not passed.** R04, R05, D09 and D10 failed. Where the README states no rule (R05, D09, D10), the expected result is the tester's choice and is **to be confirmed with the team**.

| Run | Tests | Passed | Failed | Skipped |
|---|---|---|---|---|
| `backend/tests` with a mocked database (includes both KAN-98 files) | 225 | 206 | 9 (41 failure reports, because of subtests) | 10 (D01 to D10) |
| of which `test_recipe_acceptance.py` | 11 | 9 | 2 (R04 and R05, 27 failure reports) | 0 |
| of which `test_recipes.py` (KAN-96) | 27 | 27 | 0 | 0 |
| `test_recipe_database.py` on the temporary database | 10 | 8 | 2 (D09 and D10, 3 failure reports) | 0 |
| `backend/test_main.py` | 3 | 3 | 0 | 0 |

D01 to D10 are skipped in the full run and were run separately on the temporary database. The other 7 failed tests in the full run come from earlier work: KAN-99 A14 (2), KAN-91 V11 (2) and ISSUE-2 (1), KAN-94 P03 (1) and P09 (1).

## Source and test files

Source tested: `backend/recipes.py` and `backend/recipes_schema.sql`. The Recipes section of `backend/README.md` was read as text (R10).

Test files added: `backend/tests/test_recipe_acceptance.py` and `backend/tests/test_recipe_database.py`.

Existing test files run with them: every other file in `backend/tests`, and `backend/test_main.py`.

## Commands run

In Git Bash, from `backend`. Mocked runs:

```bash
export DATABASE_URL='postgresql://blocked:blocked@127.0.0.1:1/blocked' PYTHONDONTWRITEBYTECODE=1
unset NUTRISOLVE_TEST_DATABASE_URL
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe -m unittest test_main -v
.venv/Scripts/python.exe -m unittest discover -s tests -p test_recipe_acceptance.py -v
```

The third command repeats the mocked KAN-98 file on its own, and its counts match the full run.

Database run. `$D` is a new folder in the session's temporary folder, and `$B` is `C:\Program Files\PostgreSQL\19\bin`:

```bash
"$B/initdb" -D "$D" -U kan98 -A trust -E UTF8 --no-locale
"$B/pg_ctl" -D "$D" -o "-p 55498 -c listen_addresses=127.0.0.1" -l "$D.server.log" -w start
"$B/createdb" -h 127.0.0.1 -p 55498 -U kan98 nutrisolve_kan98_test
export NUTRISOLVE_TEST_DATABASE_URL='postgresql://kan98@127.0.0.1:55498/nutrisolve_kan98_test'
.venv/Scripts/python.exe -m unittest discover -s tests -p test_recipe_database.py -v
"$B/pg_ctl" -D "$D" -w stop
rm -rf -- "$D"
```

`DATABASE_URL` stayed pointed at the unreachable address. The cluster was stopped and deleted after the run. `backend/.env` and the installed PostgreSQL data were not changed. Only synthetic data was used.

## Test cases

| ID | What it checks | Expected | Actual | Result |
|---|---|---|---|---|
| R01 | Each of the 7 nutrients at 0 and at its maximum | Accepted | As expected | Pass |
| R02 | Each nutrient below 0, above maximum, 3 decimals | 422, no database call | As expected | Pass |
| R03 | NaN and Infinity in each nutrient and in amount | 422, no database call | As expected | Pass |
| R04 | NaN and Infinity in other fields, and a NaN nutrient with servings missing | 422 | 500 in all 19 cases | **Fail** |
| R05 | NUL or lone surrogate in recipe and ingredient names, create and replace | 422, no database call | 200 or 201 in 6 cases, 500 in 2 | **Fail** |
| R06 | Ingredient name blank, 80 and 81 characters, spaces collapsed | As documented | As expected | Pass |
| R07 | Get one and list with `Decimal` values, zero and null | JSON numbers; 0 stays 0, null stays null | As expected | Pass |
| R08 | List with several recipes | Each recipe has only its own ingredients | As expected | Pass |
| R09 | Bad ID; signed out on get one and replace | 422; 401 | As expected | Pass |
| R10 | Nutrient limits and units in Python, SQL and README | Identical | Identical | Pass |
| D01 | Create, then get one and list | Same nutrients, amounts, allergens | As expected | Pass |
| D02 | Several ingredients | Returned in the order sent | As expected | Pass |
| D03 | Replace | Old ingredients gone, status draft, `updated_at` moves | As expected | Pass |
| D04 | Same name in other capitals, create and replace | 409 | As expected | Pass |
| D05 | Replace that fails partway (simulated) | Old recipe and ingredients unchanged | As expected | Pass |
| D06 | List order and paging | By name, no repeats or gaps | As expected | Pass |
| D07 | Bad values written with direct SQL | Refused by the database | As expected | Pass |
| D08 | Schema script run again | No error, data kept | As expected | Pass |
| D09 | `offset=99999999999999999999` | 422 or empty list | 500 | **Fail** |
| D10 | NUL in a recipe or ingredient name | 422, nothing saved | 500 for both. Whether anything was saved was not checked, because the test stops at the status | **Fail** |
| - | Frontend recipe screens | - | - | **Not tested** (frontend not complete) |

## Bugs found

### KAN-98-1: `NaN` or `Infinity` gives a server error (R04)

- **Where:** `POST /recipes`, in `servings`, recipe name, ingredient name, `unit`, `allergens`, an unknown field, or a nutrient when `servings` is missing. `PUT` uses the same model but was not run with these values.
- **Steps:** send an otherwise valid recipe with `"servings": NaN`.
- **Expected:** 422. The README says NaN and Infinity are rejected for every number.
- **Actual:** 500. The diagnostic shows `ValueError: Out of range float values are not JSON compliant: nan`.
- **Cause (inferred):** validation rejects the value, then building the 422 reply fails because the reply repeats the bad input. Only nutrient and amount values are replaced first (`_finite_or_marker`).
- **Reach:** `NaN` and `Infinity` are not standard JSON, so this needs a client that sends them anyway.
- **Related:** KAN-94-1, the same kind of failure on food preferences.

### KAN-98-2: names with a NUL character or a lone surrogate pass validation (R05, D10)

- **Where:** recipe and ingredient names, create and replace.
- **Steps:** send a name containing `\u0000` or `\ud800`.
- **Expected:** 422.
- **Actual:** a NUL gives 500 on a real database (D10, create). A lone surrogate passes validation; with a mocked database an ingredient name gives 500, and a recipe name reaches the database write.
- **Cause (from reading the code):** `_collapse_name` checks only for blank names and length.
- **Not verified:** what a real database does with a lone surrogate.
- **Related:** KAN-94-2.

### KAN-98-3: a very large `offset` gives a server error (D09)

- **Where:** `GET /recipes`.
- **Steps:** request `/recipes?offset=99999999999999999999`.
- **Expected:** 422 or an empty list.
- **Actual:** 500. The database log shows `ERROR: bigint out of range`.
- **Cause (from reading the code):** `offset` has a lower limit of 0 and no upper limit.

No application code was changed.

## Observations (not pass/fail)

The README says `servings` is a whole number and gives no rule about JSON types. With a mocked database, both of these returned 201:

- `true` as `amount`, `servings` and `fat_g`.
- Text numbers, `"2"` for `servings` and `"3.5"` for `fat_g`.

## Not covered

- KAN-98 was not found on the two Jira sites tried, so the cases were not checked against its acceptance criteria. They come from the code and `backend/README.md`.
- The frontend.
- The project's hosted database and its PostgreSQL version. Sorting of mixed capitals or non-English names depends on the database locale and was not tested.
- Real sign-in against the database. The database tests override it.
- Reads or writes that happen at the same time, and performance.
- Recipe approval, which is not in this release.

## Test output

### `backend/tests` (mocked)

```text
test_a05_failed_logins_look_the_same (test_auth_access.LoginAndRegisterTests.test_a05_failed_logins_look_the_same) ... ok
test_a06_login_returns_a_30_minute_token_and_no_password_data (test_auth_access.LoginAndRegisterTests.test_a06_login_returns_a_30_minute_token_and_no_password_data) ... ok
test_a07_blank_name_and_client_chosen_fields_are_422 (test_auth_access.LoginAndRegisterTests.test_a07_blank_name_and_client_chosen_fields_are_422) ... ok
test_a07_duplicate_email_is_409 (test_auth_access.LoginAndRegisterTests.test_a07_duplicate_email_is_409) ... ok
test_a08_own_account_shows_no_password_hash_or_active_flag (test_auth_access.LoginAndRegisterTests.test_a08_own_account_shows_no_password_hash_or_active_flag) ... ok
test_a13_patient_cannot_name_another_patient (test_auth_access.OwnershipTests.test_a13_patient_cannot_name_another_patient) ... ok
test_a14_assigned_list_filters_deactivated_patients (test_auth_access.OwnershipTests.test_a14_assigned_list_filters_deactivated_patients) ... FAIL
test_a14_assigned_profile_filters_deactivated_patients (test_auth_access.OwnershipTests.test_a14_assigned_profile_filters_deactivated_patients) ... FAIL
test_a14_control_roster_and_preferences_filter_deactivated_patients (test_auth_access.OwnershipTests.test_a14_control_roster_and_preferences_filter_deactivated_patients) ... ok
test_a09_every_protected_route_is_401_when_signed_out (test_auth_access.RouteAccessTests.test_a09_every_protected_route_is_401_when_signed_out) ... ok
test_a10_each_role_reaches_only_its_own_routes (test_auth_access.RouteAccessTests.test_a10_each_role_reaches_only_its_own_routes) ... ok
test_a11_password_change_blocks_every_other_protected_route (test_auth_access.RouteAccessTests.test_a11_password_change_blocks_every_other_protected_route) ... ok
test_a12_no_unlisted_route_exists (test_auth_access.RouteAccessTests.test_a12_no_unlisted_route_exists) ... ok
test_a12_public_routes_need_no_token (test_auth_access.RouteAccessTests.test_a12_public_routes_need_no_token) ... ok
test_a01_missing_or_malformed_header_is_401 (test_auth_access.TokenTests.test_a01_missing_or_malformed_header_is_401) ... ok
test_a02_control_a_token_with_these_claims_is_accepted (test_auth_access.TokenTests.test_a02_control_a_token_with_these_claims_is_accepted) ... ok
test_a02_invalid_token_is_401 (test_auth_access.TokenTests.test_a02_invalid_token_is_401) ... ok
test_a03_valid_token_of_deactivated_or_deleted_user_is_401 (test_auth_access.TokenTests.test_a03_valid_token_of_deactivated_or_deleted_user_is_401) ... ok
test_a04_role_comes_from_the_database_not_the_token (test_auth_access.TokenTests.test_a04_role_comes_from_the_database_not_the_token) ... ok
test_expired_token_is_rejected (test_auth_core.AuthenticationCoreTests.test_expired_token_is_rejected) ... ok
test_password_hashes_are_not_plaintext (test_auth_core.AuthenticationCoreTests.test_password_hashes_are_not_plaintext) ... ok
test_registration_has_no_user_selected_role (test_auth_core.AuthenticationCoreTests.test_registration_has_no_user_selected_role) ... ok
test_tampered_token_is_rejected (test_auth_core.AuthenticationCoreTests.test_tampered_token_is_rejected) ... ok
test_token_round_trip (test_auth_core.AuthenticationCoreTests.test_token_round_trip) ... ok
test_invalid_signin_email (test_auth_validation.AuthValidationTests.test_invalid_signin_email) ... ok
test_legacy_hash_and_wrong_credentials (test_auth_validation.AuthValidationTests.test_legacy_hash_and_wrong_credentials) ... ok
test_registration_passwords (test_auth_validation.AuthValidationTests.test_registration_passwords) ... ok
test_uppercase_email (test_auth_validation.AuthValidationTests.test_uppercase_email) ... ok
test_v01_every_documented_code_is_accepted (test_condition_allergy_validation.CodeValidationTests.test_v01_every_documented_code_is_accepted) ... ok
test_v02_wrong_spelling_or_wrong_list_is_rejected (test_condition_allergy_validation.CodeValidationTests.test_v02_wrong_spelling_or_wrong_list_is_rejected) ... ok
test_v03_wrong_types_are_rejected (test_condition_allergy_validation.CodeValidationTests.test_v03_wrong_types_are_rejected) ... ok
test_v04_null_list_is_treated_as_omitted (test_condition_allergy_validation.CodeValidationTests.test_v04_null_list_is_treated_as_omitted) ... ok
test_v05_free_text_length_limit (test_condition_allergy_validation.FreeTextValidationTests.test_v05_free_text_length_limit) ... ok
test_v06_null_number_or_whitespace_only_text_is_rejected (test_condition_allergy_validation.FreeTextValidationTests.test_v06_null_number_or_whitespace_only_text_is_rejected) ... ok
test_v11_control_none_is_accepted_when_stored_lists_are_empty (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_control_none_is_accepted_when_stored_lists_are_empty) ... ok
test_v11_dietitian_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_dietitian_update_is_rejected) ... 
  test_v11_dietitian_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_dietitian_update_is_rejected) (field='allergies') ... FAIL
  test_v11_dietitian_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_dietitian_update_is_rejected) (field='medical_conditions') ... FAIL
test_v11_patient_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_patient_update_is_rejected) ... 
  test_v11_patient_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_patient_update_is_rejected) (field='allergies') ... FAIL
  test_v11_patient_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_patient_update_is_rejected) (field='medical_conditions') ... FAIL
test_v09_assigned_list_returns_the_lists (test_condition_allergy_validation.ReadRouteTests.test_v09_assigned_list_returns_the_lists) ... ok
test_v09_own_profile_returns_the_lists (test_condition_allergy_validation.ReadRouteTests.test_v09_own_profile_returns_the_lists) ... ok
test_v10_python_codes_match_the_documented_codes (test_condition_allergy_validation.SchemaConsistencyTests.test_v10_python_codes_match_the_documented_codes) ... ok
test_v10_python_codes_match_the_sql_constraints (test_condition_allergy_validation.SchemaConsistencyTests.test_v10_python_codes_match_the_sql_constraints) ... ok
test_v07_invalid_code_is_rejected_on_every_write_route (test_condition_allergy_validation.WriteRouteTests.test_v07_invalid_code_is_rejected_on_every_write_route) ... ok
test_v08_account_creation_stores_the_lists (test_condition_allergy_validation.WriteRouteTests.test_v08_account_creation_stores_the_lists) ... Invite email failed (MailError)
ok
test_v08_account_creation_without_lists_stores_empty_lists (test_condition_allergy_validation.WriteRouteTests.test_v08_account_creation_without_lists_stores_empty_lists) ... Invite email failed (MailError)
ok
test_invite_email_has_link_and_expiry_and_no_health_information (test_mailer.MailerTests.test_invite_email_has_link_and_expiry_and_no_health_information) ... ok
test_missing_setting_is_named_and_its_value_is_not_shown (test_mailer.MailerTests.test_missing_setting_is_named_and_its_value_is_not_shown) ... ok
test_smtp_error_becomes_mail_error_without_the_password (test_mailer.MailerTests.test_smtp_error_becomes_mail_error_without_the_password) ... ok
test_starttls_happens_before_login (test_mailer.MailerTests.test_starttls_happens_before_login) ... ok
test_age_group (test_nutrition.NutritionTests.test_age_group) ... ok
test_female_reference (test_nutrition.NutritionTests.test_female_reference) ... ok
test_invalid_activity (test_nutrition.NutritionTests.test_invalid_activity) ... ok
test_male_reference (test_nutrition.NutritionTests.test_male_reference) ... ok
test_reject_minor_and_non_finite (test_nutrition.NutritionTests.test_reject_minor_and_non_finite) ... ok
test_dietitian_creates_account_profile_and_self_assignment (test_patient_accounts.CreatePatientAccountTests.test_dietitian_creates_account_profile_and_self_assignment) ... Invite email failed (MailError)
FAIL
test_duplicate_email_returns_409_and_nothing_is_kept (test_patient_accounts.CreatePatientAccountTests.test_duplicate_email_returns_409_and_nothing_is_kept) ... ok
test_invalid_profile_is_rejected_before_any_database_access (test_patient_accounts.CreatePatientAccountTests.test_invalid_profile_is_rejected_before_any_database_access) ... ok
test_name_of_only_spaces_is_rejected_before_any_database_access (test_patient_accounts.CreatePatientAccountTests.test_name_of_only_spaces_is_rejected_before_any_database_access) ... ok
test_patient_cannot_create_accounts (test_patient_accounts.CreatePatientAccountTests.test_patient_cannot_create_accounts) ... ok
test_uppercase_email_is_rejected (test_patient_accounts.CreatePatientAccountTests.test_uppercase_email_is_rejected) ... ok
test_change_password_clears_the_flag (test_patient_accounts.FirstLoginPasswordChangeTests.test_change_password_clears_the_flag) ... ok
test_change_password_with_wrong_current_password_is_refused (test_patient_accounts.FirstLoginPasswordChangeTests.test_change_password_with_wrong_current_password_is_refused) ... ok
test_flagged_patient_can_read_own_account_and_see_the_flag (test_patient_accounts.FirstLoginPasswordChangeTests.test_flagged_patient_can_read_own_account_and_see_the_flag) ... ok
test_flagged_patient_is_blocked_from_normal_endpoints (test_patient_accounts.FirstLoginPasswordChangeTests.test_flagged_patient_is_blocked_from_normal_endpoints) ... ok
test_login_tells_the_client_a_change_is_required (test_patient_accounts.FirstLoginPasswordChangeTests.test_login_tells_the_client_a_change_is_required) ... ok
test_new_password_must_meet_rules_and_differ (test_patient_accounts.FirstLoginPasswordChangeTests.test_new_password_must_meet_rules_and_differ) ... ok
test_unflagged_patient_is_not_blocked (test_patient_accounts.FirstLoginPasswordChangeTests.test_unflagged_patient_is_not_blocked) ... ok
test_public_registration_assigns_the_next_patient_number (test_patient_accounts.RegistrationNumberingTests.test_public_registration_assigns_the_next_patient_number) ... ok
test_create_for_unassigned_patient_returns_404 (test_patient_assigned_write.AssignedPatientWriteTests.test_create_for_unassigned_patient_returns_404) ... ok
test_create_when_profile_already_exists_returns_409 (test_patient_assigned_write.AssignedPatientWriteTests.test_create_when_profile_already_exists_returns_409) ... ok
test_dietitian_creates_profile_for_assigned_patient (test_patient_assigned_write.AssignedPatientWriteTests.test_dietitian_creates_profile_for_assigned_patient) ... ok
test_dietitian_edits_assigned_patient_profile (test_patient_assigned_write.AssignedPatientWriteTests.test_dietitian_edits_assigned_patient_profile) ... ok
test_edit_for_unassigned_patient_returns_404 (test_patient_assigned_write.AssignedPatientWriteTests.test_edit_for_unassigned_patient_returns_404) ... ok
test_edit_when_no_profile_exists_returns_404 (test_patient_assigned_write.AssignedPatientWriteTests.test_edit_when_no_profile_exists_returns_404) ... ok
test_invalid_payload_is_rejected_before_database_access (test_patient_assigned_write.AssignedPatientWriteTests.test_invalid_payload_is_rejected_before_database_access) ... ok
test_patient_cannot_create_or_edit_assigned_profile (test_patient_assigned_write.AssignedPatientWriteTests.test_patient_cannot_create_or_edit_assigned_profile) ... ok
test_unauthenticated_write_is_rejected (test_patient_assigned_write.AssignedPatientWriteTests.test_unauthenticated_write_is_rejected) ... ok
test_unknown_fields_are_rejected (test_patient_assigned_write.AssignedPatientWriteTests.test_unknown_fields_are_rejected) ... ok
test_account_is_created_with_pending_invite_and_email_sent_after_commit (test_patient_invites.CreateAccountInviteTests.test_account_is_created_with_pending_invite_and_email_sent_after_commit) ... ok
test_account_is_created_with_unknown_password_and_no_forced_change (test_patient_invites.CreateAccountInviteTests.test_account_is_created_with_unknown_password_and_no_forced_change) ... ok
test_duplicate_email_returns_409_and_no_invite_is_kept (test_patient_invites.CreateAccountInviteTests.test_duplicate_email_returns_409_and_no_invite_is_kept) ... ok
test_failed_email_keeps_the_account_and_reports_failed (test_patient_invites.CreateAccountInviteTests.test_failed_email_keeps_the_account_and_reports_failed) ... Invite email failed (MailError)
ok
test_missing_setting_is_reported_as_failed_not_an_error (test_patient_invites.CreateAccountInviteTests.test_missing_setting_is_reported_as_failed_not_an_error) ... Invite email failed (MailError)
ok
test_no_password_or_token_or_link_is_returned (test_patient_invites.CreateAccountInviteTests.test_no_password_or_token_or_link_is_returned) ... ok
test_patient_and_admin_cannot_create_accounts (test_patient_invites.CreateAccountInviteTests.test_patient_and_admin_cannot_create_accounts) ... ok
test_stored_hash_matches_the_token_in_the_link (test_patient_invites.CreateAccountInviteTests.test_stored_hash_matches_the_token_in_the_link) ... ok
test_accept_sets_the_password_and_marks_the_invite_used (test_patient_invites.InviteLinkTests.test_accept_sets_the_password_and_marks_the_invite_used) ... ok
test_expired_link_gives_410_and_changes_nothing (test_patient_invites.InviteLinkTests.test_expired_link_gives_410_and_changes_nothing) ... ok
test_inactive_account_gives_404 (test_patient_invites.InviteLinkTests.test_inactive_account_gives_404) ... ok
test_password_shorter_than_eight_characters_is_refused (test_patient_invites.InviteLinkTests.test_password_shorter_than_eight_characters_is_refused) ... ok
test_second_use_of_the_same_link_is_refused (test_patient_invites.InviteLinkTests.test_second_use_of_the_same_link_is_refused) ... ok
test_token_longer_than_200_characters_is_refused (test_patient_invites.InviteLinkTests.test_token_longer_than_200_characters_is_refused) ... ok
test_unknown_or_replaced_link_gives_404_for_check_and_accept (test_patient_invites.InviteLinkTests.test_unknown_or_replaced_link_gives_404_for_check_and_accept) ... ok
test_used_link_gives_410_for_check_and_accept (test_patient_invites.InviteLinkTests.test_used_link_gives_410_for_check_and_accept) ... ok
test_valid_link_is_checked_and_nothing_is_changed (test_patient_invites.InviteLinkTests.test_valid_link_is_checked_and_nothing_is_changed) ... ok
test_weak_password_is_refused_and_the_invite_stays_unused (test_patient_invites.InviteLinkTests.test_weak_password_is_refused_and_the_invite_stays_unused) ... ok
test_no_invite_gives_none (test_patient_invites.InviteStatusTests.test_no_invite_gives_none) ... ok
test_order_is_accepted_then_failed_then_expired_then_pending (test_patient_invites.InviteStatusTests.test_order_is_accepted_then_failed_then_expired_then_pending) ... ok
test_corrected_email_is_saved_and_used_for_the_send (test_patient_invites.ResendInviteTests.test_corrected_email_is_saved_and_used_for_the_send) ... ok
test_failed_email_keeps_the_account_and_reports_failed (test_patient_invites.ResendInviteTests.test_failed_email_keeps_the_account_and_reports_failed) ... Invite email failed (MailError)
ok
test_no_invite_gives_409 (test_patient_invites.ResendInviteTests.test_no_invite_gives_409) ... ok
test_patient_and_admin_are_refused (test_patient_invites.ResendInviteTests.test_patient_and_admin_are_refused) ... ok
test_resend_after_acceptance_is_refused_and_password_is_untouched (test_patient_invites.ResendInviteTests.test_resend_after_acceptance_is_refused_and_password_is_untouched) ... ok
test_resend_replaces_the_token_and_sends_again (test_patient_invites.ResendInviteTests.test_resend_replaces_the_token_and_sends_again) ... ok
test_taken_email_gives_409_and_the_invite_is_not_replaced (test_patient_invites.ResendInviteTests.test_taken_email_gives_409_and_the_invite_is_not_replaced) ... ok
test_unassigned_dietitian_gets_404_and_nothing_changes (test_patient_invites.ResendInviteTests.test_unassigned_dietitian_gets_404_and_nothing_changes) ... ok
test_uppercase_email_is_rejected_before_any_database_access (test_patient_invites.ResendInviteTests.test_uppercase_email_is_rejected_before_any_database_access) ... ok
test_roster_returns_email_and_invite_status_for_each_patient (test_patient_invites.RosterInviteStatusTests.test_roster_returns_email_and_invite_status_for_each_patient) ... ok
test_admin_is_refused_patient_and_dietitian_routes (test_patient_lists.ListEndpointTests.test_admin_is_refused_patient_and_dietitian_routes) ... ok
test_assigned_dietitian_edits_lists (test_patient_lists.ListEndpointTests.test_assigned_dietitian_edits_lists) ... ok
test_assigned_dietitian_reads_lists (test_patient_lists.ListEndpointTests.test_assigned_dietitian_reads_lists) ... ok
test_dietitian_cannot_use_patient_own_profile_route (test_patient_lists.ListEndpointTests.test_dietitian_cannot_use_patient_own_profile_route) ... ok
test_dietitian_create_without_lists_stores_empty_lists (test_patient_lists.ListEndpointTests.test_dietitian_create_without_lists_stores_empty_lists) ... ok
test_empty_list_is_sent_as_empty_and_clears (test_patient_lists.ListEndpointTests.test_empty_list_is_sent_as_empty_and_clears) ... ok
test_none_with_items_over_http_is_422 (test_patient_lists.ListEndpointTests.test_none_with_items_over_http_is_422) ... ok
test_patient_saves_own_profile_with_lists (test_patient_lists.ListEndpointTests.test_patient_saves_own_profile_with_lists) ... ok
test_patient_update_without_lists_keeps_stored_lists (test_patient_lists.ListEndpointTests.test_patient_update_without_lists_keeps_stored_lists) ... ok
test_unassigned_dietitian_gets_404_for_read_write_and_create (test_patient_lists.ListEndpointTests.test_unassigned_dietitian_gets_404_for_read_write_and_create) ... ok
test_unknown_code_over_http_is_422 (test_patient_lists.ListEndpointTests.test_unknown_code_over_http_is_422) ... ok
test_codes_are_accepted_and_duplicates_removed_in_order (test_patient_lists.ListRuleTests.test_codes_are_accepted_and_duplicates_removed_in_order) ... ok
test_empty_text_is_allowed_when_the_list_has_items (test_patient_lists.ListRuleTests.test_empty_text_is_allowed_when_the_list_has_items) ... ok
test_empty_text_without_items_is_rejected (test_patient_lists.ListRuleTests.test_empty_text_without_items_is_rejected) ... ok
test_lists_may_be_omitted_and_are_then_none (test_patient_lists.ListRuleTests.test_lists_may_be_omitted_and_are_then_none) ... ok
test_none_text_without_lists_is_still_allowed (test_patient_lists.ListRuleTests.test_none_text_without_lists_is_still_allowed) ... ok
test_none_with_a_non_empty_list_is_rejected_in_any_case (test_patient_lists.ListRuleTests.test_none_with_a_non_empty_list_is_rejected_in_any_case) ... ok
test_none_with_an_empty_list_is_allowed (test_patient_lists.ListRuleTests.test_none_with_an_empty_list_is_allowed) ... ok
test_other_text_with_items_is_allowed (test_patient_lists.ListRuleTests.test_other_text_with_items_is_allowed) ... ok
test_unknown_codes_are_rejected (test_patient_lists.ListRuleTests.test_unknown_codes_are_rejected) ... ok
test_dietitian_can_access_assigned_patient (test_patient_permissions.PatientPermissionTests.test_dietitian_can_access_assigned_patient) ... ok
test_dietitian_cannot_access_unassigned_patient (test_patient_permissions.PatientPermissionTests.test_dietitian_cannot_access_unassigned_patient) ... ok
test_patient_cannot_access_dietitian_records (test_patient_permissions.PatientPermissionTests.test_patient_cannot_access_dietitian_records) ... ok
test_admin_is_refused (test_patient_preferences.PreferenceTests.test_admin_is_refused) ... ok
test_assigned_dietitian_reads_and_edits (test_patient_preferences.PreferenceTests.test_assigned_dietitian_reads_and_edits) ... ok
test_at_most_30_items_per_list (test_patient_preferences.PreferenceTests.test_at_most_30_items_per_list) ... ok
test_blank_items_are_422 (test_patient_preferences.PreferenceTests.test_blank_items_are_422) ... ok
test_budget_range_is_200_to_10000 (test_patient_preferences.PreferenceTests.test_budget_range_is_200_to_10000) ... ok
test_diet_codes_accepted_and_others_rejected (test_patient_preferences.PreferenceTests.test_diet_codes_accepted_and_others_rejected) ... ok
test_duplicates_are_removed_ignoring_capitals_and_spaces (test_patient_preferences.PreferenceTests.test_duplicates_are_removed_ignoring_capitals_and_spaces) ... ok
test_every_update_sets_updated_at_and_updated_by (test_patient_preferences.PreferenceTests.test_every_update_sets_updated_at_and_updated_by) ... ok
test_item_length_limit_is_50 (test_patient_preferences.PreferenceTests.test_item_length_limit_is_50) ... ok
test_patient_cannot_use_dietitian_routes_and_dietitian_cannot_use_patient_routes (test_patient_preferences.PreferenceTests.test_patient_cannot_use_dietitian_routes_and_dietitian_cannot_use_patient_routes) ... ok
test_patient_gets_empty_values_when_nothing_saved (test_patient_preferences.PreferenceTests.test_patient_gets_empty_values_when_nothing_saved) ... ok
test_patient_saves_and_reads_own_preferences (test_patient_preferences.PreferenceTests.test_patient_saves_and_reads_own_preferences) ... ok
test_put_accepts_null_and_empty_values (test_patient_preferences.PreferenceTests.test_put_accepts_null_and_empty_values) ... ok
test_put_with_a_missing_field_is_422 (test_patient_preferences.PreferenceTests.test_put_with_a_missing_field_is_422) ... ok
test_same_food_in_both_lists_is_422_ignoring_case_and_spaces (test_patient_preferences.PreferenceTests.test_same_food_in_both_lists_is_422_ignoring_case_and_spaces) ... ok
test_signed_out_is_refused (test_patient_preferences.PreferenceTests.test_signed_out_is_refused) ... ok
test_unassigned_dietitian_gets_404_for_read_and_write (test_patient_preferences.PreferenceTests.test_unassigned_dietitian_gets_404_for_read_and_write) ... ok
test_unknown_field_is_422 (test_patient_preferences.PreferenceTests.test_unknown_field_is_422) ... ok
test_patient_cannot_read_roster (test_patient_roster.PatientRosterTests.test_patient_cannot_read_roster) ... ok
test_roster_is_empty_when_no_assignments (test_patient_roster.PatientRosterTests.test_roster_is_empty_when_no_assignments) ... ok
test_roster_lists_patients_with_and_without_profiles (test_patient_roster.PatientRosterTests.test_roster_lists_patients_with_and_without_profiles) ... ok
test_p10_both_write_routes_store_the_same_cleaned_values (test_preference_budget_validation.BothWriteRouteTests.test_p10_both_write_routes_store_the_same_cleaned_values) ... ok
test_p10_dietitian_route_rejects_the_same_input (test_preference_budget_validation.BothWriteRouteTests.test_p10_dietitian_route_rejects_the_same_input) ... ok
test_p01_values_that_are_not_a_whole_number_in_range_are_rejected (test_preference_budget_validation.BudgetTests.test_p01_values_that_are_not_a_whole_number_in_range_are_rejected) ... ok
test_p02_numeric_text_and_whole_float_are_stored_as_an_integer (test_preference_budget_validation.BudgetTests.test_p02_numeric_text_and_whole_float_are_stored_as_an_integer) ... ok
test_p03_nan_and_infinity_are_rejected (test_preference_budget_validation.BudgetTests.test_p03_nan_and_infinity_are_rejected) ... 
  test_p03_nan_and_infinity_are_rejected (test_preference_budget_validation.BudgetTests.test_p03_nan_and_infinity_are_rejected) (value=nan) ... FAIL
  test_p03_nan_and_infinity_are_rejected (test_preference_budget_validation.BudgetTests.test_p03_nan_and_infinity_are_rejected) (value=inf) ... FAIL
  test_p03_nan_and_infinity_are_rejected (test_preference_budget_validation.BudgetTests.test_p03_nan_and_infinity_are_rejected) (value=-inf) ... FAIL
test_p11_budget_range_matches_python_sql_and_readme (test_preference_budget_validation.ConsistencyTests.test_p11_budget_range_matches_python_sql_and_readme) ... ok
test_p11_diet_codes_match_python_sql_and_readme (test_preference_budget_validation.ConsistencyTests.test_p11_diet_codes_match_python_sql_and_readme) ... ok
test_p06_disliked_foods_has_the_same_limits_as_liked_foods (test_preference_budget_validation.FoodListTests.test_p06_disliked_foods_has_the_same_limits_as_liked_foods) ... ok
test_p07_limits_apply_after_cleaning (test_preference_budget_validation.FoodListTests.test_p07_limits_apply_after_cleaning) ... ok
test_p08_cleaned_values_are_sent_to_the_database (test_preference_budget_validation.FoodListTests.test_p08_cleaned_values_are_sent_to_the_database) ... ok
test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) ... 
  test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) (character='NUL', field='liked_foods') ... FAIL
  test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) (character='NUL', field='disliked_foods') ... FAIL
  test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='liked_foods') ... FAIL
  test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='disliked_foods') ... FAIL
test_p04_diet_type_must_match_a_code_exactly (test_preference_budget_validation.TypeTests.test_p04_diet_type_must_match_a_code_exactly) ... ok
test_p05_wrong_types_and_bodies_are_rejected (test_preference_budget_validation.TypeTests.test_p05_wrong_types_and_bodies_are_rejected) ... ok
test_blank_allergies_and_conditions_are_rejected (test_profile_required_fields.RequiredProfileFieldTests.test_blank_allergies_and_conditions_are_rejected) ... ok
test_complete_payload_is_accepted (test_profile_required_fields.RequiredProfileFieldTests.test_complete_payload_is_accepted) ... ok
test_dietitian_create_rejects_missing_required_field (test_profile_required_fields.RequiredProfileFieldTests.test_dietitian_create_rejects_missing_required_field) ... ok
test_dietitian_edit_rejects_blank_medical_conditions (test_profile_required_fields.RequiredProfileFieldTests.test_dietitian_edit_rejects_blank_medical_conditions) ... ok
test_each_required_field_must_be_present (test_profile_required_fields.RequiredProfileFieldTests.test_each_required_field_must_be_present) ... ok
test_none_answer_is_accepted_and_trimmed (test_profile_required_fields.RequiredProfileFieldTests.test_none_answer_is_accepted_and_trimmed) ... ok
test_patient_profile_save_rejects_blank_allergies (test_profile_required_fields.RequiredProfileFieldTests.test_patient_profile_save_rejects_blank_allergies) ... ok
test_patient_profile_save_rejects_missing_required_field (test_profile_required_fields.RequiredProfileFieldTests.test_patient_profile_save_rejects_missing_required_field) ... ok
test_r10_nutrient_limits_match (test_recipe_acceptance.ConsistencyTests.test_r10_nutrient_limits_match) ... ok
test_r10_units_match (test_recipe_acceptance.ConsistencyTests.test_r10_units_match) ... ok
test_r01_zero_and_maximum_are_accepted_for_every_nutrient (test_recipe_acceptance.NutrientRuleTests.test_r01_zero_and_maximum_are_accepted_for_every_nutrient) ... ok
test_r02_out_of_range_and_three_decimals_are_rejected_for_every_nutrient (test_recipe_acceptance.NutrientRuleTests.test_r02_out_of_range_and_three_decimals_are_rejected_for_every_nutrient) ... ok
test_r03_nan_and_infinity_are_rejected_in_every_nutrient_and_in_amount (test_recipe_acceptance.NutrientRuleTests.test_r03_nan_and_infinity_are_rejected_in_every_nutrient_and_in_amount) ... ok
test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) ... 
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='calories_kcal NaN with servings missing') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='servings nan') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='recipe name nan') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='ingredient name nan') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unit nan') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='allergen nan') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unknown field nan') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='servings inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='recipe name inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='ingredient name inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unit inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='allergen inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unknown field inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='servings -inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='recipe name -inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='ingredient name -inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unit -inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='allergen -inf') ... FAIL
  test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unknown field -inf') ... FAIL
test_r07_stored_decimals_zero_and_null_are_returned_correctly (test_recipe_acceptance.RetrievalTests.test_r07_stored_decimals_zero_and_null_are_returned_correctly) ... ok
test_r08_list_gives_each_recipe_only_its_own_ingredients (test_recipe_acceptance.RetrievalTests.test_r08_list_gives_each_recipe_only_its_own_ingredients) ... ok
test_r09_bad_id_is_422_and_signed_out_is_401 (test_recipe_acceptance.RetrievalTests.test_r09_bad_id_is_422_and_signed_out_is_401) ... ok
test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) ... 
  test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='NUL', field='recipe name', method='POST') ... FAIL
  test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='NUL', field='recipe name', method='PUT') ... FAIL
  test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='NUL', field='ingredient name', method='POST') ... FAIL
  test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='NUL', field='ingredient name', method='PUT') ... FAIL
  test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='recipe name', method='POST') ... FAIL
  test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='recipe name', method='PUT') ... FAIL
  test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='ingredient name', method='POST') ... FAIL
  test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='ingredient name', method='PUT') ... FAIL
test_r06_ingredient_name_is_trimmed_collapsed_and_1_to_80_characters (test_recipe_acceptance.TextRuleTests.test_r06_ingredient_name_is_trimmed_collapsed_and_1_to_80_characters) ... ok
test_d01_saved_nutrients_amounts_and_allergens_are_read_back (test_recipe_database.RecipeDatabaseTests.test_d01_saved_nutrients_amounts_and_allergens_are_read_back) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d02_ingredients_come_back_in_the_order_sent (test_recipe_database.RecipeDatabaseTests.test_d02_ingredients_come_back_in_the_order_sent) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d03_replace_removes_old_ingredients_and_returns_to_draft (test_recipe_database.RecipeDatabaseTests.test_d03_replace_removes_old_ingredients_and_returns_to_draft) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d04_same_name_in_other_capitals_is_409 (test_recipe_database.RecipeDatabaseTests.test_d04_same_name_in_other_capitals_is_409) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d05_replace_that_fails_partway_changes_nothing (test_recipe_database.RecipeDatabaseTests.test_d05_replace_that_fails_partway_changes_nothing) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d06_list_is_sorted_by_name_and_pages_do_not_repeat_or_skip (test_recipe_database.RecipeDatabaseTests.test_d06_list_is_sorted_by_name_and_pages_do_not_repeat_or_skip) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d07_constraints_refuse_bad_values_written_directly (test_recipe_database.RecipeDatabaseTests.test_d07_constraints_refuse_bad_values_written_directly) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d08_schema_script_can_run_again_without_losing_data (test_recipe_database.RecipeDatabaseTests.test_d08_schema_script_can_run_again_without_losing_data) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d09_very_large_offset_does_not_give_a_server_error (test_recipe_database.RecipeDatabaseTests.test_d09_very_large_offset_does_not_give_a_server_error) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved (test_recipe_database.RecipeDatabaseTests.test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved) ... skipped 'NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database'
test_admin_creates_a_draft_with_positions_from_list_order (test_recipes.RecipeEndpointTests.test_admin_creates_a_draft_with_positions_from_list_order) ... ok
test_dietitian_can_read_but_not_write (test_recipes.RecipeEndpointTests.test_dietitian_can_read_but_not_write) ... ok
test_duplicate_name_is_409 (test_recipes.RecipeEndpointTests.test_duplicate_name_is_409) ... ok
test_get_one_missing_is_404 (test_recipes.RecipeEndpointTests.test_get_one_missing_is_404) ... ok
test_get_one_returns_ingredients_in_position_order (test_recipes.RecipeEndpointTests.test_get_one_returns_ingredients_in_position_order) ... ok
test_invalid_body_is_422_before_any_database_call (test_recipes.RecipeEndpointTests.test_invalid_body_is_422_before_any_database_call) ... ok
test_list_is_ordered_by_name_then_id_with_limit_and_offset (test_recipes.RecipeEndpointTests.test_list_is_ordered_by_name_then_id_with_limit_and_offset) ... ok
test_list_limit_and_offset_bounds (test_recipes.RecipeEndpointTests.test_list_limit_and_offset_bounds) ... ok
test_nan_and_infinity_are_rejected_in_the_api (test_recipes.RecipeEndpointTests.test_nan_and_infinity_are_rejected_in_the_api) ... ok
test_patient_is_refused_everywhere (test_recipes.RecipeEndpointTests.test_patient_is_refused_everywhere) ... ok
test_recipe_routes_are_in_the_real_app (test_recipes.RecipeEndpointTests.test_recipe_routes_are_in_the_real_app) ... ok
test_replace_duplicate_name_is_409 (test_recipes.RecipeEndpointTests.test_replace_duplicate_name_is_409) ... ok
test_replace_missing_recipe_is_404 (test_recipes.RecipeEndpointTests.test_replace_missing_recipe_is_404) ... ok
test_replace_sets_status_back_to_draft_and_rewrites_ingredients (test_recipes.RecipeEndpointTests.test_replace_sets_status_back_to_draft_and_rewrites_ingredients) ... ok
test_signed_out_is_refused (test_recipes.RecipeEndpointTests.test_signed_out_is_refused) ... ok
test_unknown_nutrients_and_unchecked_allergens_come_back_null (test_recipes.RecipeEndpointTests.test_unknown_nutrients_and_unchecked_allergens_come_back_null) ... ok
test_allergen_codes_are_checked_and_duplicates_removed (test_recipes.RecipeRuleTests.test_allergen_codes_are_checked_and_duplicates_removed) ... ok
test_amount_must_be_above_zero_and_at_most_10000 (test_recipes.RecipeRuleTests.test_amount_must_be_above_zero_and_at_most_10000) ... ok
test_ingredient_count_is_1_to_50 (test_recipes.RecipeRuleTests.test_ingredient_count_is_1_to_50) ... ok
test_more_than_two_decimals_rejected (test_recipes.RecipeRuleTests.test_more_than_two_decimals_rejected) ... ok
test_name_spaces_are_collapsed_and_blank_names_rejected (test_recipes.RecipeRuleTests.test_name_spaces_are_collapsed_and_blank_names_rejected) ... ok
test_negative_nutrient_rejected_and_missing_is_none_not_zero (test_recipes.RecipeRuleTests.test_negative_nutrient_rejected_and_missing_is_none_not_zero) ... ok
test_null_allergens_stay_unchecked_and_empty_list_stays_checked (test_recipes.RecipeRuleTests.test_null_allergens_stay_unchecked_and_empty_list_stays_checked) ... ok
test_nutrient_upper_limits (test_recipes.RecipeRuleTests.test_nutrient_upper_limits) ... ok
test_servings_range (test_recipes.RecipeRuleTests.test_servings_range) ... ok
test_status_cannot_be_set_and_unknown_fields_are_rejected (test_recipes.RecipeRuleTests.test_status_cannot_be_set_and_unknown_fields_are_rejected) ... ok
test_units_are_g_ml_and_piece_only (test_recipes.RecipeRuleTests.test_units_are_g_ml_and_piece_only) ... ok
test_admin_can_access_protected_endpoint (test_role_permissions.RolePermissionTests.test_admin_can_access_protected_endpoint) ... ok
test_dietitian_can_access_protected_endpoint (test_role_permissions.RolePermissionTests.test_dietitian_can_access_protected_endpoint) ... ok
test_invalid_token_is_rejected (test_role_permissions.RolePermissionTests.test_invalid_token_is_rejected) ... ok
test_missing_token_is_rejected (test_role_permissions.RolePermissionTests.test_missing_token_is_rejected) ... ok
test_patient_cannot_access_dietitian_endpoint (test_role_permissions.RolePermissionTests.test_patient_cannot_access_dietitian_endpoint) ... ok

======================================================================
FAIL: test_a14_assigned_list_filters_deactivated_patients (test_auth_access.OwnershipTests.test_a14_assigned_list_filters_deactivated_patients)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_auth_access.py", line 354, in test_a14_assigned_list_filters_deactivated_patients
    self.assert_filters_out_deactivated_patients("/patients/assigned")
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_auth_access.py", line 345, in assert_filters_out_deactivated_patients
    self.assertTrue(re.search(r"\b[up]\.is_active\b", statements),
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                    f"GET {path} does not check that the patient is active")
                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: None is not true : GET /patients/assigned does not check that the patient is active

======================================================================
FAIL: test_a14_assigned_profile_filters_deactivated_patients (test_auth_access.OwnershipTests.test_a14_assigned_profile_filters_deactivated_patients)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_auth_access.py", line 357, in test_a14_assigned_profile_filters_deactivated_patients
    self.assert_filters_out_deactivated_patients("/patients/assigned/{patient_id}")
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_auth_access.py", line 345, in assert_filters_out_deactivated_patients
    self.assertTrue(re.search(r"\b[up]\.is_active\b", statements),
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                    f"GET {path} does not check that the patient is active")
                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: None is not true : GET /patients/assigned/{patient_id} does not check that the patient is active

======================================================================
FAIL: test_v11_dietitian_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_dietitian_update_is_rejected) (field='allergies')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_condition_allergy_validation.py", line 242, in check_rejected
    self.assertEqual(response.status_code, 422,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
                     f'"None" was accepted for {field} while the stored list has items')
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 200 != 422 : "None" was accepted for allergies while the stored list has items

======================================================================
FAIL: test_v11_dietitian_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_dietitian_update_is_rejected) (field='medical_conditions')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_condition_allergy_validation.py", line 242, in check_rejected
    self.assertEqual(response.status_code, 422,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
                     f'"None" was accepted for {field} while the stored list has items')
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 200 != 422 : "None" was accepted for medical_conditions while the stored list has items

======================================================================
FAIL: test_v11_patient_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_patient_update_is_rejected) (field='allergies')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_condition_allergy_validation.py", line 242, in check_rejected
    self.assertEqual(response.status_code, 422,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
                     f'"None" was accepted for {field} while the stored list has items')
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 200 != 422 : "None" was accepted for allergies while the stored list has items

======================================================================
FAIL: test_v11_patient_update_is_rejected (test_condition_allergy_validation.NoneAgainstStoredListTests.test_v11_patient_update_is_rejected) (field='medical_conditions')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_condition_allergy_validation.py", line 242, in check_rejected
    self.assertEqual(response.status_code, 422,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
                     f'"None" was accepted for {field} while the stored list has items')
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 200 != 422 : "None" was accepted for medical_conditions while the stored list has items

======================================================================
FAIL: test_dietitian_creates_account_profile_and_self_assignment (test_patient_accounts.CreatePatientAccountTests.test_dietitian_creates_account_profile_and_self_assignment)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_patient_accounts.py", line 108, in test_dietitian_creates_account_profile_and_self_assignment
    self.assertEqual(body["invite_status"], "pending")
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 'failed' != 'pending'
- failed
+ pending


======================================================================
FAIL: test_p03_nan_and_infinity_are_rejected (test_preference_budget_validation.BudgetTests.test_p03_nan_and_infinity_are_rejected) (value=nan)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 97, in test_p03_nan_and_infinity_are_rejected
    self.assert_rejected(self.body(daily_budget_pkr=value))
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 64, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_p03_nan_and_infinity_are_rejected (test_preference_budget_validation.BudgetTests.test_p03_nan_and_infinity_are_rejected) (value=inf)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 97, in test_p03_nan_and_infinity_are_rejected
    self.assert_rejected(self.body(daily_budget_pkr=value))
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 64, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_p03_nan_and_infinity_are_rejected (test_preference_budget_validation.BudgetTests.test_p03_nan_and_infinity_are_rejected) (value=-inf)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 97, in test_p03_nan_and_infinity_are_rejected
    self.assert_rejected(self.body(daily_budget_pkr=value))
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 64, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) (character='NUL', field='liked_foods')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 151, in test_p09_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(self.body(**{field: [food]}))
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 64, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) (character='NUL', field='disliked_foods')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 151, in test_p09_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(self.body(**{field: [food]}))
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 64, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='liked_foods')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 151, in test_p09_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(self.body(**{field: [food]}))
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 64, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_p09_characters_the_database_cannot_store_are_rejected (test_preference_budget_validation.FoodListTests.test_p09_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='disliked_foods')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 151, in test_p09_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(self.body(**{field: [food]}))
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_preference_budget_validation.py", line 64, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='calories_kcal NaN with servings missing')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='servings nan')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='recipe name nan')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='ingredient name nan')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unit nan')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='allergen nan')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unknown field nan')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='servings inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='recipe name inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='ingredient name inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unit inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='allergen inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unknown field inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='servings -inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='recipe name -inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='ingredient name -inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unit -inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='allergen -inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r04_nan_and_infinity_are_rejected_in_other_fields (test_recipe_acceptance.NutrientRuleTests.test_r04_nan_and_infinity_are_rejected_in_other_fields) (case='unknown field -inf')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 126, in test_r04_nan_and_infinity_are_rejected_in_other_fields
    self.assert_rejected(body)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='NUL', field='recipe name', method='POST')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 139, in test_r05_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(body, method, url)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 201 != 422 : {"id":"23856325-f5cb-49b4-bc6d-c52dc6933f4c","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

======================================================================
FAIL: test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='NUL', field='recipe name', method='PUT')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 139, in test_r05_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(body, method, url)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 200 != 422 : {"id":"23856325-f5cb-49b4-bc6d-c52dc6933f4c","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

======================================================================
FAIL: test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='NUL', field='ingredient name', method='POST')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 139, in test_r05_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(body, method, url)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 201 != 422 : {"id":"23856325-f5cb-49b4-bc6d-c52dc6933f4c","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

======================================================================
FAIL: test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='NUL', field='ingredient name', method='PUT')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 139, in test_r05_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(body, method, url)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 200 != 422 : {"id":"23856325-f5cb-49b4-bc6d-c52dc6933f4c","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

======================================================================
FAIL: test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='recipe name', method='POST')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 139, in test_r05_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(body, method, url)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 201 != 422 : {"id":"23856325-f5cb-49b4-bc6d-c52dc6933f4c","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

======================================================================
FAIL: test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='recipe name', method='PUT')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 139, in test_r05_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(body, method, url)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 200 != 422 : {"id":"23856325-f5cb-49b4-bc6d-c52dc6933f4c","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

======================================================================
FAIL: test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='ingredient name', method='POST')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 139, in test_r05_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(body, method, url)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_r05_characters_the_database_cannot_store_are_rejected (test_recipe_acceptance.TextRuleTests.test_r05_characters_the_database_cannot_store_are_rejected) (character='lone surrogate', field='ingredient name', method='PUT')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 139, in test_r05_characters_the_database_cannot_store_are_rejected
    self.assert_rejected(body, method, url)
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_acceptance.py", line 79, in assert_rejected
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

----------------------------------------------------------------------
Ran 225 tests in 16.287s

FAILED (failures=41, skipped=10)
```

### `test_recipe_database.py` (temporary database)

```text
test_d01_saved_nutrients_amounts_and_allergens_are_read_back (test_recipe_database.RecipeDatabaseTests.test_d01_saved_nutrients_amounts_and_allergens_are_read_back) ... ok
test_d02_ingredients_come_back_in_the_order_sent (test_recipe_database.RecipeDatabaseTests.test_d02_ingredients_come_back_in_the_order_sent) ... ok
test_d03_replace_removes_old_ingredients_and_returns_to_draft (test_recipe_database.RecipeDatabaseTests.test_d03_replace_removes_old_ingredients_and_returns_to_draft) ... ok
test_d04_same_name_in_other_capitals_is_409 (test_recipe_database.RecipeDatabaseTests.test_d04_same_name_in_other_capitals_is_409) ... ok
test_d05_replace_that_fails_partway_changes_nothing (test_recipe_database.RecipeDatabaseTests.test_d05_replace_that_fails_partway_changes_nothing) ... ok
test_d06_list_is_sorted_by_name_and_pages_do_not_repeat_or_skip (test_recipe_database.RecipeDatabaseTests.test_d06_list_is_sorted_by_name_and_pages_do_not_repeat_or_skip) ... ok
test_d07_constraints_refuse_bad_values_written_directly (test_recipe_database.RecipeDatabaseTests.test_d07_constraints_refuse_bad_values_written_directly) ... ok
test_d08_schema_script_can_run_again_without_losing_data (test_recipe_database.RecipeDatabaseTests.test_d08_schema_script_can_run_again_without_losing_data) ... ok
test_d09_very_large_offset_does_not_give_a_server_error (test_recipe_database.RecipeDatabaseTests.test_d09_very_large_offset_does_not_give_a_server_error) ... FAIL
test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved (test_recipe_database.RecipeDatabaseTests.test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved) ... 
  test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved (test_recipe_database.RecipeDatabaseTests.test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved) (field='recipe name') ... FAIL
  test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved (test_recipe_database.RecipeDatabaseTests.test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved) (field='ingredient name') ... FAIL

======================================================================
FAIL: test_d09_very_large_offset_does_not_give_a_server_error (test_recipe_database.RecipeDatabaseTests.test_d09_very_large_offset_does_not_give_a_server_error)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_database.py", line 198, in test_d09_very_large_offset_does_not_give_a_server_error
    self.assertIn(response.status_code, (200, 422), response.text[:300])
    ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 not found in (200, 422) : Internal Server Error

======================================================================
FAIL: test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved (test_recipe_database.RecipeDatabaseTests.test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved) (field='recipe name')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_database.py", line 208, in test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

======================================================================
FAIL: test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved (test_recipe_database.RecipeDatabaseTests.test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved) (field='ingredient name')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_recipe_database.py", line 208, in test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved
    self.assertEqual(response.status_code, 422, response.text[:300])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 422 : Internal Server Error

----------------------------------------------------------------------
Ran 10 tests in 8.952s

FAILED (failures=3)
```

### `backend/test_main.py`

```text
test_database_health_returns_503_when_not_configured (test_main.HealthTests.test_database_health_returns_503_when_not_configured) ... ok
test_database_health_returns_ok (test_main.HealthTests.test_database_health_returns_ok) ... ok
test_health_returns_ok (test_main.HealthTests.test_health_returns_ok) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.115s

OK
```

### Diagnostic for R04 and the observations

Run on the same commit, from `backend`, with a mocked database. It is not part of the test suite.

```python
import json, sys
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4
sys.path.insert(0, ".")
from fastapi import FastAPI
from fastapi.testclient import TestClient
import recipes
from auth import current_user

app = FastAPI(); app.include_router(recipes.router)
app.dependency_overrides[current_user] = lambda: {"id": uuid4(), "role": "admin"}
now = datetime.now(timezone.utc)
row = {"id": uuid4(), "name": "X", "servings": 1, "status": "draft", "created_at": now, "updated_at": now}
base = {"name": "X", "servings": 1, "ingredients": [{"name": "Rice", "amount": 1, "unit": "g"}]}

def send(body, raise_errors=False):
    conn, cur = MagicMock(), MagicMock()
    conn.__enter__.return_value = conn
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchone.return_value = row
    with patch("recipes.connect", return_value=conn):
        r = TestClient(app, raise_server_exceptions=raise_errors).post(
            "/recipes", content=json.dumps(body), headers={"content-type": "application/json"})
    return r.status_code, cur.execute.called

print("== R04 server exception (servings NaN)")
try:
    send({**base, "servings": float("nan")}, raise_errors=True)
except Exception as error:
    print(f"{type(error).__name__}: {error}")
print("== Observations: (status, write attempted)")
print("true for amount, servings and fat_g:", send({**base, "servings": True, "fat_g": True,
      "ingredients": [{"name": "Rice", "amount": True, "unit": "g"}]}))
print("text numbers for servings and fat_g:", send({**base, "servings": "2", "fat_g": "3.5"}))
```

```text
== R04 server exception (servings NaN)
ValueError: Out of range float values are not JSON compliant: nan
== Observations: (status, write attempted)
true for amount, servings and fat_g: (201, True)
text numbers for servings and fat_g: (201, True)
```
