# KAN-107 test results: patient email invites

| | |
|---|---|
| Ticket | KAN-107 |
| Date | 2026-12-29 |
| Tester | Muddassar (tests written and run with Claude Code) |
| Commit tested | `f8114ba9cc6c1291503a97498750a82641a49afc` (`development/muddassar`, clean and matching `origin` before the run) |
| Environment | Windows 11, Python 3.13.5, FastAPI 0.165.1, Pydantic 2.14.4, Starlette 1.11.0, psycopg 3.3.9, PyJWT 2.15.1, PostgreSQL 19.0 (temporary cluster) |

## Summary

**Not passed.** The normal invite flow worked on a real database: create, check, accept, sign in, one-time use, expiry and resend. Two kinds of bug were found (KAN-107-1 and KAN-107-2), and one new test has a mistake of its own (ISSUE-3).

| Run | Tests | Passed | Failed | Skipped |
|---|---|---|---|---|
| `backend/tests` (all files) | 261 | 235 | 16 (49 failure reports, because of subtests) | 10 |
| of which `test_invite_acceptance.py` (I01 to I13) | 24 | 19 | 5 (6 reports) | 0 |
| of which `test_invite_database.py` (D01 to D10) | 12 | 10 | 2 (D06, D10) | 0 |
| `backend/test_main.py` | 3 | 3 | 0 | 0 |

The 10 skipped tests are the KAN-98 database tests (`test_recipe_database.py`). They need their own database name and were not run here.

The other 9 failed tests come from earlier work: KAN-99 A14 (2), KAN-91 V11 (2) and ISSUE-2 (1), KAN-94 P03 (1) and P09 (1), KAN-98 R04 (1) and R05 (1). The existing invite tests (`test_patient_invites.py`, `test_mailer.py`) all passed.

Frontend: **Not tested** (not complete).

No real email was sent. KAN-107 was not found in Jira from the accounts checked, so expected results come from `backend/README.md` and the code docstrings, not from acceptance criteria.

## Source and test files

Source tested: `backend/invites.py`, `backend/mailer.py`, `backend/auth.py` (invite routes), `backend/patients.py` (account, resend and roster routes), and the schema files `auth_schema.sql`, `patient_accounts_schema.sql`, `patient_schema.sql`, `patient_conditions_schema.sql`, `patient_invites_schema.sql`.

Test files added: `backend/tests/test_invite_acceptance.py`, `backend/tests/test_invite_database.py`.

Existing test files run with them: all other files in `backend/tests`, and `backend/test_main.py`.

## Commands run

In Git Bash. `$S` is the session scratchpad folder.

```bash
# Temporary cluster, in its own new folder
B="/c/Program Files/PostgreSQL/19/bin"
"$B/initdb.exe" -D "$S/kan107_cluster" -U kan107 --auth=trust -E UTF8 --locale=C
"$B/pg_ctl.exe" -D "$S/kan107_cluster" -o "-p 55437 -c listen_addresses=127.0.0.1" -l "$S/kan107_postgres.log" -w start
"$B/createdb.exe" -h 127.0.0.1 -p 55437 -U kan107 nutrisolve_kan107_test

# Tests, from backend
export PYTHONDONTWRITEBYTECODE=1
export DATABASE_URL='postgresql://blocked:blocked@127.0.0.1:1/blocked'
export SMTP_HOST=127.0.0.1 SMTP_PORT=1 SMTP_USERNAME=blocked@example.test SMTP_PASSWORD=blocked
export NUTRISOLVE_TEST_DATABASE_URL='postgresql://kan107@127.0.0.1:55437/nutrisolve_kan107_test'
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe -m unittest test_main -v

# Cleanup
"$B/pg_ctl.exe" -D "$S/kan107_cluster" -m fast -w stop
rm -rf -- "$S/kan107_cluster"
```

Safety:

- The installed PostgreSQL programs were used to make a separate cluster. The installed server's data was not connected to or changed. The temporary cluster was deleted after the run.
- `DATABASE_URL` pointed at an unreachable address, so only the database tests could reach a database, and only the temporary one.
- The mail server was mocked in the invite tests, and the SMTP settings pointed at a dead local address for everything else.
- `backend/.env` was not changed. Some existing tests read it, as the application does.

## Test cases

### Mocked database and mail server

| ID | What it checks | Expected | Actual | Result |
|---|---|---|---|---|
| I01 | Account creation through to the mocked SMTP server; base URL with a trailing slash | One email with the right To, From, Subject and link; no health data | As expected | Pass |
| I02 | The emailed token used on check and accept | 200 and 204; its hash is the stored hash | As expected | Pass |
| I03 | Refused connection, timeout, STARTTLS error, rejected login or recipient | 201 with `failed`; no login or send after a STARTTLS error | As expected | Pass |
| I04 | Each required setting missing; port that is not a number | `failed`, setting named, no connection | As expected | Pass |
| I05 | Environment and `.env` precedence | Environment wins, `.env` is the fallback | As expected | Pass |
| I06 | Logs when the send works and when it fails | No token, hash, link, password or address | As expected | Pass |
| I07 | Marking the invite as sent fails after the email went out | Create 201, resend 200 | 500 on both | **Fail** |
| I08 | 48 hour lifetime, exact expiry moment, unique tokens | As documented | As expected | Pass |
| I09 | Resend of an expired or failed invite | New token and new 48 hour expiry | As expected | Pass |
| I10 | Resend with a corrected email and a failed send | New email kept, `failed` | As expected | Pass |
| I11 | Resend with an invalid email or unknown field | 422, no database call | As expected | Pass |
| I12 | Lone surrogate in the token, password or patient name; NUL in the token | 4xx | Lone surrogate: 500 in all three. NUL token: 4xx | **Fail** |
| I13 | Line breaks in the patient name | No extra email header or recipient | As expected | Pass |

### Real temporary database, mocked mail server

| ID | What it checks | Expected | Actual | Result |
|---|---|---|---|---|
| D01 | Schema scripts run again | No data lost | As expected | Pass |
| D02 | Create, check, accept, sign in | 201, 200, 204, 200; invite sent and accepted; token not stored | As expected | Pass |
| D03 | Second use of a link; resend after acceptance | 410, password unchanged; resend 409 | As expected | Pass |
| D04 | Two accepts at the same time | One 204 and one 410 | As expected | Pass |
| D05 | Resend | Old link 404, new link 204 | As expected | Pass |
| D06 | Duplicate email on create and on resend | 409, nothing half saved | Create: 409, nothing saved. Resend step: 422 because of the test's own address (ISSUE-3) | **Fail** (test error) |
| D07 | Unassigned dietitian; deactivated patient; deactivated dietitian | 404; 404; 401 | As expected | Pass |
| D08 | Expired link | 410, password unchanged | As expected | Pass |
| D09 | Failed send | Account kept, `sent` false, roster `failed` | As expected | Pass |
| D10 | NUL in the patient name | 4xx, nothing saved | Nothing saved, but 500 | **Fail** |
| F01 | Frontend invite screens | - | - | **Not tested** |

## Bugs found

### KAN-107-1: the request fails after the invite email has been sent (I07)

- **Where:** `deliver_invite` in `backend/invites.py`. The `UPDATE patient_invites SET sent = TRUE` is outside the `try`.
- **When:** the database fails at that step, after the account is committed and the email is sent.
- **Expected:** the account is reported as created (201), or the resend as done (200).
- **Actual:** 500. Reproduced on the temporary database for account creation, with the failure simulated: the account, profile, assignment and invite were saved, one email was handed to the mocked server, the emailed link worked, but the roster showed `failed` and creating the account again gave 409.
- **Effect:** the dietitian sees an error for an account that exists, and a status saying the email failed when it was sent. From reading the code, Resend would recover; this was not run.

### KAN-107-2: characters that cannot be stored give a server error (I12, D10)

| Input | Route | Result | Raised |
|---|---|---|---|
| Lone surrogate in `token` | `POST /auth/invite/check` and `/accept` (no sign-in needed) | 500 | `UnicodeEncodeError` |
| Lone surrogate in `new_password` | `POST /auth/invite/accept` | 500 | `UnicodeEncodeError` |
| Lone surrogate in `full_name` | `POST /patients/accounts` | 500 | `UnicodeEncodeError` |
| NUL in `full_name` | `POST /patients/accounts` | 500, nothing saved | `DataError` |

- **Expected:** 422 (or 404 for a token).
- **Related:** the same kind of problem as KAN-94-2 and KAN-98-2.

### ISSUE-3: D06 uses an address the app rejects (test problem, not KAN-107)

- The "email already taken" step of `test_d06_duplicate_email_keeps_nothing_half_saved` uses `dietitian@example.test`. The email validator refuses `.test` addresses, so the request returned 422 before reaching the database.
- The recorded result stays **Fail**. A separate diagnostic on the same commit, using an `example.com` address, gave 409, left the email unchanged and kept the first link working (see the end of this file).
- **Fix:** change the address in the test, then commit and run again.

ISSUE-2 (from KAN-91) is still present. The same test passed when `APP_BASE_URL` was set to a synthetic address.

No application code was changed.

## Observations (from reading the code, not pass/fail)

- The invite and resend routes have no rate limit.

## Not covered

- Real email delivery, spam filtering and the real SMTP provider's certificate.
- The deployed environment and a real database outage. The I07 failure was simulated.
- D04 ran once; it does not prove the row lock under heavy load.
- The KAN-98 database tests (skipped).
- The frontend, including `frontend/tests/invite.test.js`, which was not run.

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
test_i01_account_creation_sends_one_correct_email (test_invite_acceptance.EndToEndMailTests.test_i01_account_creation_sends_one_correct_email) ... ok
test_i01_trailing_slash_in_the_base_url_gives_no_double_slash (test_invite_acceptance.EndToEndMailTests.test_i01_trailing_slash_in_the_base_url_gives_no_double_slash) ... ok
test_i02_the_emailed_token_works_on_check_and_accept (test_invite_acceptance.EndToEndMailTests.test_i02_the_emailed_token_works_on_check_and_accept) ... ok
test_i08_invite_is_expired_at_the_exact_expiry_moment (test_invite_acceptance.LifetimeAndTokenTests.test_i08_invite_is_expired_at_the_exact_expiry_moment) ... ok
test_i08_invite_lasts_48_hours (test_invite_acceptance.LifetimeAndTokenTests.test_i08_invite_lasts_48_hours) ... ok
test_i08_tokens_are_unique_and_long (test_invite_acceptance.LifetimeAndTokenTests.test_i08_tokens_are_unique_and_long) ... ok
test_i06_nothing_secret_is_logged_when_the_send_fails (test_invite_acceptance.LogSafetyTests.test_i06_nothing_secret_is_logged_when_the_send_fails) ... ok
test_i06_nothing_secret_is_logged_when_the_send_works (test_invite_acceptance.LogSafetyTests.test_i06_nothing_secret_is_logged_when_the_send_works) ... ok
test_i07_account_is_reported_when_marking_as_sent_fails (test_invite_acceptance.LogSafetyTests.test_i07_account_is_reported_when_marking_as_sent_fails) ... FAIL
test_i07_resend_is_reported_when_marking_as_sent_fails (test_invite_acceptance.LogSafetyTests.test_i07_resend_is_reported_when_marking_as_sent_fails) ... FAIL
test_i09_expired_or_failed_invite_is_renewed (test_invite_acceptance.ResendTests.test_i09_expired_or_failed_invite_is_renewed) ... ok
test_i10_corrected_email_is_kept_when_the_send_fails (test_invite_acceptance.ResendTests.test_i10_corrected_email_is_kept_when_the_send_fails) ... ok
test_i11_invalid_email_or_unknown_field_is_422 (test_invite_acceptance.ResendTests.test_i11_invalid_email_or_unknown_field_is_422) ... ok
test_i03_connection_failures_report_failed_and_keep_the_account (test_invite_acceptance.SendFailureTests.test_i03_connection_failures_report_failed_and_keep_the_account) ... ok
test_i03_rejected_login_or_recipient_reports_failed (test_invite_acceptance.SendFailureTests.test_i03_rejected_login_or_recipient_reports_failed) ... ok
test_i03_starttls_failure_stops_before_login_and_send (test_invite_acceptance.SendFailureTests.test_i03_starttls_failure_stops_before_login_and_send) ... ok
test_i04_a_port_that_is_not_a_number_reports_failed (test_invite_acceptance.SendFailureTests.test_i04_a_port_that_is_not_a_number_reports_failed) ... ok
test_i04_each_missing_setting_reports_failed_without_connecting (test_invite_acceptance.SendFailureTests.test_i04_each_missing_setting_reports_failed_without_connecting) ... ok
test_i05_env_file_is_used_when_the_environment_is_empty (test_invite_acceptance.SendFailureTests.test_i05_env_file_is_used_when_the_environment_is_empty) ... ok
test_i05_environment_wins_over_the_env_file (test_invite_acceptance.SendFailureTests.test_i05_environment_wins_over_the_env_file) ... ok
test_i12_lone_surrogate_in_the_new_password_is_a_client_error (test_invite_acceptance.UnusualCharacterTests.test_i12_lone_surrogate_in_the_new_password_is_a_client_error) ... FAIL
test_i12_lone_surrogate_in_the_patient_name_is_refused_before_the_database (test_invite_acceptance.UnusualCharacterTests.test_i12_lone_surrogate_in_the_patient_name_is_refused_before_the_database) ... FAIL
test_i12_unusual_token_on_check_and_accept_is_a_client_error (test_invite_acceptance.UnusualCharacterTests.test_i12_unusual_token_on_check_and_accept_is_a_client_error) ... 
  test_i12_unusual_token_on_check_and_accept_is_a_client_error (test_invite_acceptance.UnusualCharacterTests.test_i12_unusual_token_on_check_and_accept_is_a_client_error) (route='check', token='lone surrogate') ... FAIL
  test_i12_unusual_token_on_check_and_accept_is_a_client_error (test_invite_acceptance.UnusualCharacterTests.test_i12_unusual_token_on_check_and_accept_is_a_client_error) (route='accept', token='lone surrogate') ... FAIL
test_i13_line_breaks_in_the_name_add_no_header_or_recipient (test_invite_acceptance.UnusualCharacterTests.test_i13_line_breaks_in_the_name_add_no_header_or_recipient) ... ok
test_d01_schemas_apply_again_without_losing_data (test_invite_database.InviteDatabaseTests.test_d01_schemas_apply_again_without_losing_data) ... ok
test_d02_create_check_accept_and_sign_in (test_invite_database.InviteDatabaseTests.test_d02_create_check_accept_and_sign_in) ... ok
test_d03_a_link_works_only_once (test_invite_database.InviteDatabaseTests.test_d03_a_link_works_only_once) ... ok
test_d04_two_accepts_at_the_same_time_give_one_success (test_invite_database.InviteDatabaseTests.test_d04_two_accepts_at_the_same_time_give_one_success) ... ok
test_d05_resend_replaces_the_old_link (test_invite_database.InviteDatabaseTests.test_d05_resend_replaces_the_old_link) ... ok
test_d06_duplicate_email_keeps_nothing_half_saved (test_invite_database.InviteDatabaseTests.test_d06_duplicate_email_keeps_nothing_half_saved) ... FAIL
test_d07_deactivated_dietitian_cannot_send_invites (test_invite_database.InviteDatabaseTests.test_d07_deactivated_dietitian_cannot_send_invites) ... ok
test_d07_deactivated_patient_cannot_be_invited_or_use_a_link (test_invite_database.InviteDatabaseTests.test_d07_deactivated_patient_cannot_be_invited_or_use_a_link) ... ok
test_d07_unassigned_dietitian_gets_404 (test_invite_database.InviteDatabaseTests.test_d07_unassigned_dietitian_gets_404) ... ok
test_d08_expired_link_changes_nothing (test_invite_database.InviteDatabaseTests.test_d08_expired_link_changes_nothing) ... ok
test_d09_failed_send_keeps_the_account_with_sent_false (test_invite_database.InviteDatabaseTests.test_d09_failed_send_keeps_the_account_with_sent_false) ... Email send failed (ConnectionRefusedError)
Invite email failed (MailError)
ok
test_d10_nul_in_the_patient_name_is_a_client_error (test_invite_database.InviteDatabaseTests.test_d10_nul_in_the_patient_name_is_a_client_error) ... FAIL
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
FAIL: test_i07_account_is_reported_when_marking_as_sent_fails (test_invite_acceptance.LogSafetyTests.test_i07_account_is_reported_when_marking_as_sent_fails)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 262, in test_i07_account_is_reported_when_marking_as_sent_fails
    self.assertEqual(response.status_code, 201,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
                     "the account exists and the email was sent, but the request failed")
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 201 : the account exists and the email was sent, but the request failed

======================================================================
FAIL: test_i07_resend_is_reported_when_marking_as_sent_fails (test_invite_acceptance.LogSafetyTests.test_i07_resend_is_reported_when_marking_as_sent_fails)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 271, in test_i07_resend_is_reported_when_marking_as_sent_fails
    self.assertEqual(response.status_code, 200,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^
                     "the email was sent, but the request failed")
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 500 != 200 : the email was sent, but the request failed

======================================================================
FAIL: test_i12_lone_surrogate_in_the_new_password_is_a_client_error (test_invite_acceptance.UnusualCharacterTests.test_i12_lone_surrogate_in_the_new_password_is_a_client_error)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 358, in test_i12_lone_surrogate_in_the_new_password_is_a_client_error
    self.assert_client_error(self.post_raw(
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^
        "/auth/invite/accept", r'{"token":"abc","new_password":"NewSecret!9\ud800"}'))
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 345, in assert_client_error
    self.assertTrue(400 <= response.status_code < 500, f"got {response.status_code}")
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true : got 500

======================================================================
FAIL: test_i12_lone_surrogate_in_the_patient_name_is_refused_before_the_database (test_invite_acceptance.UnusualCharacterTests.test_i12_lone_surrogate_in_the_patient_name_is_refused_before_the_database)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 368, in test_i12_lone_surrogate_in_the_patient_name_is_refused_before_the_database
    self.assert_client_error(response)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 345, in assert_client_error
    self.assertTrue(400 <= response.status_code < 500, f"got {response.status_code}")
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true : got 500

======================================================================
FAIL: test_i12_unusual_token_on_check_and_accept_is_a_client_error (test_invite_acceptance.UnusualCharacterTests.test_i12_unusual_token_on_check_and_accept_is_a_client_error) (route='check', token='lone surrogate')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 351, in test_i12_unusual_token_on_check_and_accept_is_a_client_error
    self.assert_client_error(self.post_raw("/auth/invite/check", f'{{"token":"{token}"}}'))
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 345, in assert_client_error
    self.assertTrue(400 <= response.status_code < 500, f"got {response.status_code}")
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true : got 500

======================================================================
FAIL: test_i12_unusual_token_on_check_and_accept_is_a_client_error (test_invite_acceptance.UnusualCharacterTests.test_i12_unusual_token_on_check_and_accept_is_a_client_error) (route='accept', token='lone surrogate')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 353, in test_i12_unusual_token_on_check_and_accept_is_a_client_error
    self.assert_client_error(self.post_raw(
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^
        "/auth/invite/accept", f'{{"token":"{token}","new_password":"NewSecret!9"}}'))
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_acceptance.py", line 345, in assert_client_error
    self.assertTrue(400 <= response.status_code < 500, f"got {response.status_code}")
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true : got 500

======================================================================
FAIL: test_d06_duplicate_email_keeps_nothing_half_saved (test_invite_database.InviteDatabaseTests.test_d06_duplicate_email_keeps_nothing_half_saved)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_database.py", line 218, in test_d06_duplicate_email_keeps_nothing_half_saved
    self.assertEqual(taken.status_code, 409, taken.text)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 422 != 409 : {"detail":[{"type":"value_error","loc":["body","email"],"msg":"value is not a valid email address: The part after the @-sign is a special-use or reserved name that cannot be used with email.","input":"dietitian@example.test","ctx":{"reason":"The part after the @-sign is a special-use or reserved name that cannot be used with email."}}]}

======================================================================
FAIL: test_d10_nul_in_the_patient_name_is_a_client_error (test_invite_database.InviteDatabaseTests.test_d10_nul_in_the_patient_name_is_a_client_error)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Muddassar\Documents\NutriSolve\backend\tests\test_invite_database.py", line 272, in test_d10_nul_in_the_patient_name_is_a_client_error
    self.assertTrue(400 <= response.status_code < 500, f"got {response.status_code}")
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true : got 500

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
AssertionError: 201 != 422 : {"id":"ef952630-bac6-48e1-8229-6986ed3c583f","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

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
AssertionError: 200 != 422 : {"id":"ef952630-bac6-48e1-8229-6986ed3c583f","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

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
AssertionError: 201 != 422 : {"id":"ef952630-bac6-48e1-8229-6986ed3c583f","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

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
AssertionError: 200 != 422 : {"id":"ef952630-bac6-48e1-8229-6986ed3c583f","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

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
AssertionError: 201 != 422 : {"id":"ef952630-bac6-48e1-8229-6986ed3c583f","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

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
AssertionError: 200 != 422 : {"id":"ef952630-bac6-48e1-8229-6986ed3c583f","name":"Chana Chaat","servings":2,"status":"draft","calories_kcal":null,"protein_g":null,"carbs_g":null,"fat_g":null,"salt_g":null,"free_sugars_g":null,"saturated_fat_g":null,"created_at":"2026-12-29T00:00:00Z","updated_at":"2026-12-29T00:00:00Z","ingredi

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
Ran 261 tests in 38.707s

FAILED (failures=49, skipped=10)
```

### `backend/test_main.py`

```text
test_database_health_returns_503_when_not_configured (test_main.HealthTests.test_database_health_returns_503_when_not_configured) ... ok
test_database_health_returns_ok (test_main.HealthTests.test_database_health_returns_ok) ... ok
test_health_returns_ok (test_main.HealthTests.test_health_returns_ok) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.120s

OK
```

### Diagnostic for D06, I07, I12 and D10

Run on the same commit with a throwaway script on the temporary database. It does not change the results above.

```text
taken email on resend: 409 'An account with that email already exists'
email unchanged: True; first link: 200
.mark-as-sent fails: create status 500, emails sent 1
rows (users, profiles, assignments, invites): (2, 1, 1, 1)
sent column: [(False,)]
roster status: ['failed']
emailed link check: 200
creating again: 409
.surrogate token: UnicodeEncodeError
surrogate password: UnicodeEncodeError
surrogate name: UnicodeEncodeError
NUL name: DataError
.
----------------------------------------------------------------------
Ran 3 tests in 3.725s

OK
```

### Diagnostic for ISSUE-2: the same test with a synthetic `APP_BASE_URL`

```text
.
----------------------------------------------------------------------
Ran 1 test in 0.196s

OK
```
