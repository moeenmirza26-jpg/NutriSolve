# KAN-99 test results: authentication and role-based access

| | |
|---|---|
| Ticket | KAN-99 |
| Date | 2026-12-29 |
| Tester | Muddassar (tests written and run with Claude Code) |
| Commit tested | `e467611fbf7127307527d614d99ece668fb6aa5b` (`development/muddassar`, clean and matching `origin` before the run) |
| Environment | Windows 11, Python 3.13.5, FastAPI 0.165.1, Pydantic 2.14.4, Starlette 1.11.0, psycopg 3.3.9, PyJWT 2.15.1 |

## Summary

**Not passed.** Sign-in, token and role checks behaved as expected. One access problem was found for deactivated patients (BUG-2).

| Run | Tests | Passed | Failed |
|---|---|---|---|
| `backend/tests` (includes the KAN-99 file) | 191 | 186 | 5 (7 failure reports, because the two V11 tests have subtests) |
| of which `test_auth_access.py` (KAN-99) | 19 | 17 | 2 (A14) |
| `backend/test_main.py` | 3 | 3 | 0 |

The other 3 failing tests were already recorded in `KAN-91-results.md`: V11 (BUG-1) and ISSUE-2.

Frontend: **Not tested** (not complete).

## Source and test files

Source tested: `backend/auth.py`, `backend/patients.py`, `backend/recipes.py`, `backend/nutrition.py`, `backend/main.py`. `backend/invites.py` is covered by the existing invite tests.

Test file added: `backend/tests/test_auth_access.py`.

Existing test files run with it: all other files in `backend/tests`, and `backend/test_main.py`.

## Commands run

In Git Bash, from `backend`:

```bash
export DATABASE_URL='postgresql://blocked:blocked@127.0.0.1:1/blocked'
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe -m unittest test_main -v
```

`DATABASE_URL` was pointed at an unreachable address so that no test could write to a real database. The KAN-99 tests also mock every database connection.

## Test cases

| ID | What it checks | Expected | Actual | Result |
|---|---|---|---|---|
| A01 | No header, `Basic` scheme, empty or garbage bearer, token without scheme | 401 with `WWW-Authenticate: Bearer` | As expected | Pass |
| A02 | Expired, wrong key, wrong issuer, wrong audience, unsigned, `sub` not a UUID, each missing claim | 401 | As expected | Pass |
| A02 control | A correct token built the same way | 200 | 200 | Pass |
| A03 | Valid token of a deactivated or deleted user | 401 | As expected | Pass |
| A04 | Patient's token that claims `role: admin` | 403 on recipe routes | As expected | Pass |
| A05 | Login with unknown email, wrong password, deactivated account | 401, identical body | As expected | Pass |
| A06 | Successful login | 30 minute token, expected claims only, no password data | As expected | Pass |
| A07 | Register with an existing email | 409 | 409 (database error simulated) | Pass |
| A07 | Register with a blank name, or with `id`, `is_active` or `role` | 422, no database call | As expected | Pass |
| A08 | `/auth/me` response fields | No `password_hash` or `is_active` | As expected | Pass |
| A09 | All 21 protected routes, signed out | 401 | 401 on all | Pass |
| A10 | All 21 protected routes as patient, dietitian, admin and an unknown role | 403 unless the role is allowed | As expected | Pass |
| A11 | User who must change password, on 19 protected routes (patient, dietitian, admin) | 403 | As expected | Pass |
| A12 | Route list of the app | Only the 21 protected and 6 public routes | As expected | Pass |
| A12 | The 6 public routes without a token | Not 401 or 403 | As expected | Pass |
| A13 | Patient sends another patient's ID in a body or query | Body: 422. Query: ignored, own ID used | As expected | Pass |
| A14 control | Roster and assigned preferences queries check the patient is active | Check present | Present | Pass |
| A14 | `GET /patients/assigned` excludes deactivated patients | Check present in the query | No check | **Fail** |
| A14 | `GET /patients/assigned/{patient_id}` excludes deactivated patients | Check present in the query | No check | **Fail** |
| - | Frontend sign-in and role screens | - | - | **Not tested** |

Roles allowed in A10:

| Routes | Allowed |
|---|---|
| `/auth/me`, `/auth/change-password` | every signed-in user |
| `/auth/dietitian-check`, `GET /recipes`, `GET /recipes/{id}` | dietitian, admin |
| `/patients/me`, `/patients/me/preferences` | patient |
| `/patients/assigned...`, `/patients/roster`, `/patients/accounts`, `/nutrition/estimate` | dietitian |
| `POST /recipes`, `PUT /recipes/{id}` | admin |

The expected result for A14 is the tester's choice and is still to be confirmed with the team. KAN-99 was not found in Jira from the accounts checked, so no case was checked against its acceptance criteria.

## Bugs found

### BUG-2: an assigned dietitian's profile reads do not exclude deactivated patients (A14)

- **Where:** `GET /patients/assigned` and `GET /patients/assigned/{patient_id}` in `backend/patients.py`.
- **Expected:** a deactivated patient's profile is not returned, as with the roster, preferences, profile writes and invite resend.
- **Actual:** neither query checks `is_active` for the patient. From reading the code, a deactivated patient's profile (including allergies and medical conditions) would still be returned to their assigned dietitian. This was not reproduced on a real database.
- **Who can see it:** only a dietitian already assigned to that patient. Other roles and unassigned dietitians are refused.
- **Reach:** no API route or script in `backend` sets `is_active` to false, so today this needs a direct database change.

No application code was changed.

## Observations (from reading the code, not pass/fail)

- No login rate limit.
- A password change does not revoke existing tokens; they work until they expire (up to 30 minutes).
- Login skips password verification for an unknown email, so response time may reveal which emails exist. Timing was not measured.
- Register returns 409 for an existing email, which also reveals it.

## Not covered

- Anything that needs a real database: the assignment and active-user SQL, the unique email index, the role constraint, the invite row lock.
- A10 allowed roles: the test shows the request passed authentication and the role check, not that the route then worked.
- A12 reads the API schema, so a route hidden with `include_in_schema=False` would not be seen. The FastAPI docs pages were not checked.
- The frontend, email delivery and the deployed environment.

## Test output

### `backend/tests`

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
test_blank_allergies_and_conditions_are_rejected (test_profile_required_fields.RequiredProfileFieldTests.test_blank_allergies_and_conditions_are_rejected) ... ok
test_complete_payload_is_accepted (test_profile_required_fields.RequiredProfileFieldTests.test_complete_payload_is_accepted) ... ok
test_dietitian_create_rejects_missing_required_field (test_profile_required_fields.RequiredProfileFieldTests.test_dietitian_create_rejects_missing_required_field) ... ok
test_dietitian_edit_rejects_blank_medical_conditions (test_profile_required_fields.RequiredProfileFieldTests.test_dietitian_edit_rejects_blank_medical_conditions) ... ok
test_each_required_field_must_be_present (test_profile_required_fields.RequiredProfileFieldTests.test_each_required_field_must_be_present) ... ok
test_none_answer_is_accepted_and_trimmed (test_profile_required_fields.RequiredProfileFieldTests.test_none_answer_is_accepted_and_trimmed) ... ok
test_patient_profile_save_rejects_blank_allergies (test_profile_required_fields.RequiredProfileFieldTests.test_patient_profile_save_rejects_blank_allergies) ... ok
test_patient_profile_save_rejects_missing_required_field (test_profile_required_fields.RequiredProfileFieldTests.test_patient_profile_save_rejects_missing_required_field) ... ok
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


----------------------------------------------------------------------
Ran 191 tests in 13.814s

FAILED (failures=7)
```

### `backend/test_main.py`

```text
test_database_health_returns_503_when_not_configured (test_main.HealthTests.test_database_health_returns_503_when_not_configured) ... ok
test_database_health_returns_ok (test_main.HealthTests.test_database_health_returns_ok) ... ok
test_health_returns_ok (test_main.HealthTests.test_health_returns_ok) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.117s

OK
```

### Diagnostic for ISSUE-2: the same test with a synthetic `APP_BASE_URL`

Run on the same commit. It does not change the result above.

```text
.
----------------------------------------------------------------------
Ran 1 test in 0.191s

OK
```
