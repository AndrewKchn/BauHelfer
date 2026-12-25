# Security

What BauHelfer protects, how, where in the code, and which tests check it. Written for
reviewers and anyone reading the code. Updated whenever a ticket touches security or personal
data.

Most protections come from Django itself. Our part is to switch them on, not to replace them
with our own code, and to keep tests that fail if someone breaks them.

## Reporting a vulnerability

Please **do not open a public issue**. Use **"Report a vulnerability"** on the repository's
[Security tab](https://github.com/AndrewKchn/BauHelfer/security). Only the maintainer sees the
report. This is a student project without a bug bounty; reports are answered as soon as
possible, and the fix is published before the details.

## Personal data we store

In [accounts/models.py](../apps/accounts/models.py) and [jobs/models.py](../apps/jobs/models.py):

- **Account:** email, password (as a hash), name, phone (optional), role, preferred language,
  and when a worker confirmed being allowed to work in Germany (`work_permit_confirmed_at`;
  empty = not confirmed, #13). Whether the user wants notification emails
  (`email_notifications`, #27), when the address was confirmed (`email_verified_at`; empty =
  no email goes there, #27, #81) and when the last confirmation link went out
  (`verification_sent_at`, #81). A block by a moderator (#45): when (`blocked_at`), the reason
  the user reads (`blocked_reason`, from a fixed list) and a note only moderators see
  (`blocked_note`).
- **Worker profile (#11):** team size, skills, spoken languages, legal status. No district or
  address: no feature needs it.
- **Employer profile (#12):** company name (optional), trades. No address, VAT or registration
  number.
- **Job (#15):** the job's address — for a private employer this is their home address. It is
  stored as entered; only the job's own employer sees it (#19), everyone else the location (a
  Munich district or a town around Munich, #41). No coordinates: the map point is the centre of
  the location, never the address.
- **Job photos (#64):** pictures the employer uploads, without EXIF (no GPS, no camera data),
  under random file names.
- **Application (#22):** the job, the worker, a free-text message (≤ 500 characters; it may
  hold a phone number or a name), how many workers were offered and accepted, the status.
  Deleted with the job or the account (`CASCADE`); it is in the data export (#44).
- **Chat messages (#35):** the application, the sender, the text (≤ 1000 characters, stored in
  plain text; it may hold a phone number or a name), its language, when it was sent and when
  the other person read it (`read_at`). Kept as long as the application, deleted with it, its
  job or either account (`CASCADE`). Not in the Django admin (`docs/specs/chat.md` D10); they
  are in the data export (#44).
- **Reviews (#38):** the application, the author, 1–5 stars and optional tags from a fixed
  positive list, when it was written. No free text, so a review cannot hold personal data
  (`docs/specs/reviews.md` D2). Deleted with the application or either account (`CASCADE`).
  A review a moderator hid keeps its row with `removed_at` (#45).
- **Appeals (#45):** the user, the removed job (or none for a block), the user's text
  (≤ 2000 characters; it may hold personal data), when it was sent, the moderator's decision,
  answer and name. Deleted with the account (`CASCADE`).
- **Translations (#31–#36):** the cache keeps the SHA-256 of a job description, application
  message or chat message, not the text, but the translation itself can hold the same names
  and phone numbers. Deleted with its job, application or chat message, see
  [Translation](#translation-3136).
- **Language cookie (#29):** `django_language`, only the chosen language code (`ru`), set only
  when someone presses a language in the switcher; Django's default lifetime (until the browser
  is closed). Strictly necessary for a function the user asked for, so no consent is needed.

The phone is checked for a callable format: `+` and a country code or `0` and a German area
code, 10–15 digits (`validate_phone` in [accounts/validators.py](../apps/accounts/validators.py),
used on `User.phone`, so the profile forms and the admin both check it; tests in
[test_phone.py](../tests/unit/accounts/test_phone.py) and
[test_phone_views.py](../tests/integration/accounts/test_phone_views.py), incl.
`test_admin_rejects_a_wrong_phone`). It is a data-quality check, not a security one.

Everything is stored in the EU, see [Hosting](#hosting-and-secrets). Emails go out through
Brevo (France, EU), which receives each recipient's address and name, the job type and the
date, see [Email](#email-and-address-confirmation-27-81). Job descriptions, application
messages and chat messages are sent to Anthropic in the US for translation, see
[Translation](#translation-3136).

## Accounts (#9)

| Protection | How | Code | Tests |
|---|---|---|---|
| Passwords are never stored in plain text | Django saves a salted PBKDF2 hash (1,000,000 rounds) | [accounts/forms.py](../apps/accounts/forms.py) `SignupForm` (Django's `UserCreationForm`) | `test_valid_signup_creates_user_with_hashed_password` in [test_forms.py](../tests/unit/accounts/test_forms.py), `test_production_hashes_passwords_with_pbkdf2` in [tests/unit/project/test_deploy.py](../tests/unit/project/test_deploy.py) |
| No weak passwords | Django's four password validators: not like the email, at least 8 characters, not a common password, not only digits | `AUTH_PASSWORD_VALIDATORS` in [config/settings/base.py](../config/settings/base.py) | `test_signup_with_weak_password_is_rejected` in [test_forms.py](../tests/unit/accounts/test_forms.py) |
| Forms cannot be sent from another site (CSRF) | Every form has a secret `{% csrf_token %}`; without it the answer is 403 | `CsrfViewMiddleware` in [base.py](../config/settings/base.py) | `test_register_needs_the_csrf_token_from_the_page` in [test_views.py](../tests/integration/accounts/test_views.py) |
| Another site cannot log people out | Logout works only by POST (a form), not by a link or an image. The header's "Log out" is a POST form with `{% csrf_token %}` | Django's `LogoutView` in [accounts/urls.py](../apps/accounts/urls.py); menu in [templates/base.html](../templates/base.html) | `test_logout_by_link_is_not_allowed` in [test_views.py](../tests/integration/accounts/test_views.py), `test_menu_logout_button_is_inside_the_post_form` in [test_onboarding_views.py](../tests/integration/accounts/test_onboarding_views.py) |
| Login does not tell who is registered | The same "Wrong email or password." for an unknown email and for a wrong password | `LoginForm` in [accounts/forms.py](../apps/accounts/forms.py) | `test_login_with_unknown_email_shows_the_same_error_as_a_wrong_password` in [test_views.py](../tests/integration/accounts/test_views.py) |
| Password reset does not tell who is registered | The same "Check your email" page for any address; an email goes only to real accounts with a confirmed address (#27) | Django's `PasswordResetView` with `ConfirmedPasswordResetForm` in [accounts/forms.py](../apps/accounts/forms.py) | `test_password_reset_for_unknown_email_looks_the_same_but_sends_nothing` in [test_views.py](../tests/integration/accounts/test_views.py), `test_password_reset_goes_only_to_a_confirmed_address` in [test_email_verified.py](../tests/unit/accounts/test_email_verified.py), `test_reset_page_looks_the_same_whether_an_email_was_sent` in [test_email_verified_views.py](../tests/integration/accounts/test_email_verified_views.py) |
| A reset link works only once | The link's token depends on the current password hash, so it dies when the password changes. It also expires after 3 days (Django's default) | Django's `PasswordResetConfirmView` in [accounts/urls.py](../apps/accounts/urls.py) | `test_password_reset_link_works_only_once` in [test_views.py](../tests/integration/accounts/test_views.py) |
| A session id known before login is useless (session fixation) | Django's `login()` gives the user a new session id | `RegisterView` in [accounts/views.py](../apps/accounts/views.py), Django's `LoginView` | `test_login_gives_a_new_session_id` in [test_views.py](../tests/integration/accounts/test_views.py) |
| Login never sends the user to another site (open redirect) | `?next=` is followed only for addresses on our own site. Since #20 an employer lands on "My jobs" by default; only the default page changed, `?next=` is still checked by Django | Django's `LoginView`; `LoginView.get_default_redirect_url` in [accounts/views.py](../apps/accounts/views.py) | `test_login_ignores_a_next_link_to_another_site`, `test_login_goes_back_to_the_page_that_asked_for_it` in [test_views.py](../tests/integration/accounts/test_views.py); `test_next_address_wins_for_an_employer` in [test_login_redirect_views.py](../tests/integration/accounts/test_login_redirect_views.py) |
| Only staff can open the admin | Django admin checks `is_staff` | [accounts/admin.py](../apps/accounts/admin.py) | `test_non_staff_user_cannot_open_admin` in [test_admin.py](../tests/integration/accounts/test_admin.py) |

## Roles and profiles (#10–#13)

| Protection | How | Code | Tests |
|---|---|---|---|
| A user without a role can only choose one | `OnboardingMiddleware` sends a logged-in user without a role to the role choice from every page (deny by default; allowed: role choice, logout, `/admin/`; staff skipped) | [accounts/middleware.py](../apps/accounts/middleware.py) | `test_user_without_role_is_sent_back_to_the_role_choice` in [test_onboarding_views.py](../tests/integration/accounts/test_onboarding_views.py), [test_onboarding.py](../tests/unit/accounts/test_onboarding.py) |
| The role is chosen once | `RoleSelectView` redirects users who already have a role, so a second POST cannot change it; `RoleForm` accepts only `role` (fields like `is_staff` are ignored) and only `employer` / `worker` | `RoleSelectView` in [accounts/views.py](../apps/accounts/views.py), `RoleForm` in [accounts/forms.py](../apps/accounts/forms.py) | `test_role_cannot_be_changed_by_posting_the_form_again` in [test_onboarding_views.py](../tests/integration/accounts/test_onboarding_views.py) |
| Profile pages only for their role | Login, else 403: workers cannot open employer pages and the other way round; staff without a role get 403 | `RoleRequiredMixin` in [accounts/views.py](../apps/accounts/views.py) | `test_employer_gets_403`, `test_admin_without_role_gets_403`, `test_guest_must_log_in` in [test_worker_profile_views.py](../tests/integration/accounts/test_worker_profile_views.py); `test_worker_gets_403` in [test_employer_profile_views.py](../tests/integration/accounts/test_employer_profile_views.py) |
| Users edit only their own profile | No id in the URL, the form has no `user` field, the view sets `profile.user = request.user`; user and profile are saved in one `transaction.atomic()`. One profile per user (database constraint) | `ProfileEditView` in [accounts/views.py](../apps/accounts/views.py) | `test_worker_cannot_save_a_profile_for_someone_else`, `test_employer_cannot_create_a_worker_profile` in [test_worker_profile_views.py](../tests/integration/accounts/test_worker_profile_views.py); `test_employer_cannot_save_a_profile_for_someone_else`, `test_worker_cannot_create_an_employer_profile` in [test_employer_profile_views.py](../tests/integration/accounts/test_employer_profile_views.py); `test_user_cannot_have_two_profiles` in [test_worker_profile.py](../tests/unit/accounts/test_worker_profile.py), [test_employer_profile.py](../tests/unit/accounts/test_employer_profile.py) |
| Role and profile forms cannot be sent from another site | `{% csrf_token %}` in every form | [templates/accounts/](../templates/accounts/) | `test_role_choice_needs_the_csrf_token_from_the_page` in [test_onboarding_views.py](../tests/integration/accounts/test_onboarding_views.py); `test_profile_form_needs_the_csrf_token_from_the_page` in both profile view test files |
| Profile cards show no contacts | The cards the other side sees (#19, #23) have no phone or email; contacts only after acceptance (#25) | [_worker_profile_card.html](../templates/accounts/_worker_profile_card.html), [_employer_profile_card.html](../templates/accounts/_employer_profile_card.html) | `test_profile_card_has_no_contact_details` in both profile view test files; end to end in a real browser: `test_worker_applies_and_the_employer_accepts_on_two_phones` in [tests/e2e/test_application_flows.py](../tests/e2e/test_application_flows.py) (#28) |
| Invalid team sizes never reach the database | 1–10 in the form and as a `CheckConstraint` in the database | `WorkerProfile` in [accounts/models.py](../apps/accounts/models.py) | `test_database_rejects_team_size_outside_1_to_10` in [test_worker_profile.py](../tests/unit/accounts/test_worker_profile.py) |
| Only workers confirm the work permit, and the date is private | The required checkbox is only in the worker form (`WorkerUserForm`); employers are never asked. The date is shown only on the worker's own page; the card says only "Allowed to work in Germany (confirmed by the worker)" / "Work permit not confirmed" (#39). An admin can clear it. A data migration kept existing confirmations | `work_permit_confirmed_at`, `can_apply()` in [accounts/models.py](../apps/accounts/models.py), `WorkerUserForm` in [accounts/forms.py](../apps/accounts/forms.py), [0004_work_permit_confirmed_at.py](../apps/accounts/migrations/0004_work_permit_confirmed_at.py) | `test_form_without_the_box_is_invalid`, `test_can_apply`, `test_migration_keeps_existing_confirmations` in [test_work_permit.py](../tests/unit/accounts/test_work_permit.py); `test_profile_is_not_saved_without_the_box`, `test_employer_form_has_no_work_permit_box`, `test_profile_card_shows_confirmation_without_date`, `test_admin_shows_and_clears_the_confirmation` in [test_work_permit_views.py](../tests/integration/accounts/test_work_permit_views.py) |

## Jobs (#15–#19)

| Protection | How | Code | Tests |
|---|---|---|---|
| Only employers post, edit and cancel jobs | Guests go to login, workers get 403; posting needs a company profile first | `EmployerRequiredMixin` (on `RoleRequiredMixin` from #12) in [jobs/views.py](../apps/jobs/views.py) | `test_guest_is_sent_to_login`, `test_worker_gets_403` in [test_views.py](../tests/integration/jobs/test_views.py) |
| An employer changes only their own open jobs, and learns nothing about others | Edit looks the job up only in `request.user.jobs.open()`, cancel in the open and filled jobs (#37): another employer's job or a job in another status gives **404, not 403**, so the answer does not reveal that it exists. One query for GET and POST | `OwnOpenJobMixin.get_queryset` in [jobs/views.py](../apps/jobs/views.py) | `test_other_employer_gets_404`, `test_job_that_is_not_open_gives_404` in [test_views.py](../tests/integration/jobs/test_views.py) |
| A job that is over cannot be changed (#37) | Edit, cancel and the photo pages of a job whose day is over give 404; before #37 only the links were hidden | `OwnOpenJobMixin.get_object`, `JobPhotoDeleteView.get_object` in [jobs/views.py](../apps/jobs/views.py) | `test_edit_of_a_job_that_is_over_gives_404`, `test_cancel_of_a_job_that_is_over_gives_404`, `test_photos_of_a_job_that_is_over_cannot_change` in [test_job_done_views.py](../tests/integration/jobs/test_job_done_views.py) |
| Workers hear when they lose their place (#37) | A filled job can be cancelled; every accepted worker gets an email, and so does a worker whose acceptance is cancelled. A failed email still cancels | `Job.cancel` in [jobs/models.py](../apps/jobs/models.py), `notify_cancelled` in [jobs/notifications.py](../apps/jobs/notifications.py) | `test_cancelling_a_job_emails_each_accepted_worker`, `test_cancelling_one_worker_emails_that_worker`, `test_failed_email_still_cancels` in [test_job_cancel_filled_views.py](../tests/integration/jobs/test_job_cancel_filled_views.py) |
| Owner and status cannot be posted | The form has no `employer` or `status` field: the view sets `employer = request.user`, the model sets `status = open`; extra POST fields are ignored | `JobForm` in [jobs/forms.py](../apps/jobs/forms.py), [jobs/views.py](../apps/jobs/views.py) | `test_posted_fields_for_owner_and_status_are_ignored` in [test_views.py](../tests/integration/jobs/test_views.py), `test_form_fields` in [test_forms.py](../tests/unit/jobs/test_forms.py) |
| Cancelling only on purpose | POST only; the GET page only asks. The row stays with `status = cancelled` | `JobCancelView` in [jobs/views.py](../apps/jobs/views.py) | `test_cancel_page_asks_first`, `test_owner_cancels_a_job` in [test_views.py](../tests/integration/jobs/test_views.py) |
| Job forms cannot be sent from another site | `{% csrf_token %}` in all three forms. The test client skips the CSRF check by default, so one test sends a POST without the token and one checks that each page puts it in its form | [templates/jobs/](../templates/jobs/) | `test_job_forms_need_the_csrf_token`, `test_job_form_pages_carry_the_csrf_token` in [test_views.py](../tests/integration/jobs/test_views.py) |
| No job below the minimum wage (MiLoG) | The rate is checked against the minimum wage of the job's **date** (13.90 € in 2026, 14.60 € from 2027); the model validator keeps the lowest rate | `MINIMUM_WAGES` in [base.py](../config/settings/base.py), `minimum_wage_on` in [jobs/models.py](../apps/jobs/models.py), `JobForm.clean` in [jobs/forms.py](../apps/jobs/forms.py) | [test_minimum_wage.py](../tests/unit/jobs/test_minimum_wage.py); `test_rate_one_cent_below_minimum_wage_of_the_date_is_rejected`, `test_same_rate_is_accepted_before_the_rise` in [test_forms.py](../tests/unit/jobs/test_forms.py) |
| Invalid jobs never reach the database | `hours` and `workers_needed` stay 1–10 as `CheckConstraint`s; the employer field offers only users with the employer role; deleting an employer deletes their jobs | `Job` in [jobs/models.py](../apps/jobs/models.py) | `test_out_of_range_is_rejected_by_database`, `test_only_employers_can_be_chosen_as_employer`, `test_deleting_employer_deletes_their_jobs` in [test_models.py](../tests/unit/jobs/test_models.py) |
| The public job list shows no personal data | Guests see the list too. A card shows job type, rate, location, date, time and workers — **never the address, the description or the employer**. Only open jobs that have not started | [_job_card.html](../templates/jobs/_job_card.html), `JobListView` in [jobs/views.py](../apps/jobs/views.py), `upcoming()` in [jobs/models.py](../apps/jobs/models.py) | `test_card_shows_what_a_worker_needs_and_no_address`, `test_home_page_hides_jobs_that_are_not_open` in [test_job_list_views.py](../tests/integration/jobs/test_job_list_views.py) |
| Filter values cannot do harm | A GET form (changes nothing, so no CSRF token needed). Every value is checked against the fixed lists; one that is not listed (`?place=moon`) is ignored without an error. Values go only into the ORM | `JobFilterForm` in [jobs/forms.py](../apps/jobs/forms.py) | `test_a_value_that_is_not_listed_is_ignored_without_an_error`, `test_filter_form_is_a_get_form_with_a_show_button` in [test_job_list_views.py](../tests/integration/jobs/test_job_list_views.py); `test_a_value_that_is_not_listed_makes_only_that_field_invalid` in [test_job_filter.py](../tests/unit/jobs/test_job_filter.py) |
| The exact address only for the owner and an accepted worker | The public job page shows everyone else the location and "The exact address is shown after the employer accepts you." The view decides (`show_address`), not the template: the owner, and since #25 an accepted worker (see [Applications and contacts](#applications-and-contacts-2026)). The employer card has no phone or email | `JobDetailView.get_context_data` in [jobs/views.py](../apps/jobs/views.py), [job_detail.html](../templates/jobs/job_detail.html) | `test_owner_sees_the_address`, `test_others_do_not_see_the_address`, `test_page_has_no_contact_details_of_the_employer` in [test_job_detail_views.py](../tests/integration/jobs/test_job_detail_views.py); end to end: `test_worker_applies_and_the_employer_accepts_on_two_phones` in [tests/e2e/test_application_flows.py](../tests/e2e/test_application_flows.py) (#28) |
| "My jobs" shows the address and the applications only to their employer (#20) | The page lists only `request.user.jobs` and counts only their applications; the job list and the job page keep hiding the address | `MyJobsView.get_queryset` in [jobs/views.py](../apps/jobs/views.py) | `test_my_jobs_lists_only_own_jobs` in [test_views.py](../tests/integration/jobs/test_views.py); `test_each_job_counts_only_its_own_applications`, `test_card_shows_the_address_and_the_district` in [test_my_jobs_views.py](../tests/integration/jobs/test_my_jobs_views.py) |

## Job photos (#64)

| Protection | How | Code | Tests |
|---|---|---|---|
| No location or camera data in photos | EXIF (incl. GPS) is removed from every photo and thumbnail before storing; photos on their side are turned upright first | `prepare_photo`, `make_thumbnail` in [jobs/photos.py](../apps/jobs/photos.py) | `test_exif_is_removed`, `test_photo_on_its_side_is_turned_upright` in [test_photos.py](../tests/unit/jobs/test_photos.py), `test_thumbnail_has_no_exif` in [test_thumbnails.py](../tests/unit/jobs/test_thumbnails.py) |
| Only real pictures, no "decompression bombs" | The format is read from the content (JPEG / PNG / WebP only), max 5 MB checked before opening, Pillow's pixel limit; every photo is re-encoded, so no byte of the upload is stored as it came | [jobs/photos.py](../apps/jobs/photos.py) | `test_text_file_named_jpg_is_refused`, `test_file_over_5_mb_is_refused`, `test_picture_over_pixel_limit_is_refused`, `test_cut_off_file_is_refused` in [test_photos.py](../tests/unit/jobs/test_photos.py) |
| File names tell nothing | Random names: an original name can hold a person's name | `job_photo_path` in [jobs/models.py](../apps/jobs/models.py) | `test_stored_name_is_random` in [test_job_photo_model.py](../tests/unit/jobs/test_job_photo_model.py) |
| Files go with their row | A `post_delete` signal deletes both files after the commit, also when a job or an account is deleted | [jobs/models.py](../apps/jobs/models.py) | `test_deleting_job_deletes_files`, `test_deleting_employer_deletes_files`, `test_file_stays_until_commit` in [test_job_photo_model.py](../tests/unit/jobs/test_job_photo_model.py), `test_deleting_a_photo_deletes_both_files` in [test_thumbnails.py](../tests/unit/jobs/test_thumbnails.py) |
| Only the owner of an open job adds or deletes photos | Others get 404, guests go to login, workers get 403; POST only, CSRF checked. The limit of 5 also holds for a hand-made admin POST (`validate_max`) | [jobs/views.py](../apps/jobs/views.py), [jobs/admin.py](../apps/jobs/admin.py) | `test_other_employer_gets_404`, `test_cancelled_job_gets_404`, `test_guest_is_sent_to_login`, `test_worker_gets_403`, `test_get_is_not_allowed`, `test_photo_forms_need_the_csrf_token` in [test_job_photo_views.py](../tests/integration/jobs/test_job_photo_views.py); `test_admin_refuses_a_sixth_photo` in [test_job_photo_admin.py](../tests/integration/jobs/test_job_photo_admin.py) |

## Applications and contacts (#20–#26)

| Protection | How | Code | Tests |
|---|---|---|---|
| Only a worker who may apply, once per job, to a job that takes applications | Guests go to login, employers get 403. The worker needs a profile and the work-permit confirmation (`User.can_apply()`); the job must be open and not started (`Job.accepts_applications`); one application per job (a check in the view + `UniqueConstraint`). The view checks it all again on POST, not only by hiding the form | `JobApplyView` (`WorkerRequiredMixin`) in [jobs/views.py](../apps/jobs/views.py), `Application` in [jobs/models.py](../apps/jobs/models.py) | `test_worker_who_cannot_apply_is_refused`, `test_job_that_takes_no_applications_refuses_the_post`, `test_second_application_to_the_same_job_is_refused` in [test_application_views.py](../tests/integration/jobs/test_application_views.py); `test_database_refuses_a_second_application_to_the_same_job`, `test_database_refuses_a_message_over_500_characters` in [test_application.py](../tests/unit/jobs/test_application.py) |
| The applications to a job only for its employer (#23) | The job page shows the list instead of the employer card to the job's own employer only. A worker who applied sees only their own application, never the other applicants; guests and other employers see the employer card | `JobDetailView.get_context_data` in [jobs/views.py](../apps/jobs/views.py) | `test_worker_who_applied_does_not_see_the_other_applicants`, `test_other_employer_does_not_see_the_list`, `test_guest_sees_the_employer_card_and_no_list`, `test_page_shows_no_contact_details` in [test_applications_list_views.py](../tests/integration/jobs/test_applications_list_views.py) |
| A worker's page only for an employer the worker applied to (#23) | `/accounts/workers/<pk>/` is found only among the workers who applied to one of the employer's jobs (any job status); everyone else gets 404, workers 403, guests go to login. No phone or email on it | `WorkerDetailView.get_queryset` in [accounts/views.py](../apps/accounts/views.py) | `test_employer_the_worker_applied_to_sees_the_profile`, `test_other_employer_gets_404`, `test_worker_gets_403_also_for_their_own_page`, `test_worker_page_shows_no_contact_details` in [test_worker_detail_views.py](../tests/integration/accounts/test_worker_detail_views.py) |
| Only the job's own employer accepts, rejects or cancels a worker (#24) | Everyone else gets 404, workers 403, guests go to login; POST only, CSRF checked. The job row is locked (`select_for_update`), so two taps cannot accept more workers than needed | `OwnApplicationMixin` in [jobs/views.py](../apps/jobs/views.py), `Application._lock` in [jobs/models.py](../apps/jobs/models.py) | `test_other_employer_gets_404`, `test_worker_gets_403`, `test_get_is_not_allowed` in [test_accept_reject_views.py](../tests/integration/jobs/test_accept_reject_views.py) and [test_cancel_views.py](../tests/integration/jobs/test_cancel_views.py); `test_accept_locks_the_job_row` in [test_accept_reject.py](../tests/unit/jobs/test_accept_reject.py) |
| Only the worker withdraws their own application (#26) | Employers get 403, another worker's application 404, GET 405; the job row is locked as for accepting | `ApplicationWithdrawView` in [jobs/views.py](../apps/jobs/views.py), `Application.withdraw` in [jobs/models.py](../apps/jobs/models.py) | `test_other_workers_application_gets_404`, `test_employer_gets_403`, `test_get_is_not_allowed` in [test_withdraw_views.py](../tests/integration/jobs/test_withdraw_views.py); `test_withdraw_reads_the_state_again_and_locks_the_job` in [test_withdraw.py](../tests/unit/jobs/test_withdraw.py) |
| Contacts only after acceptance, and only until the job is over (#25, #26) | The job's exact address and each side's phone (if given) are shown only for an accepted application, until the day the job ends is over (Munich time). One rule, `Application.shows_contacts`, for the job page and "My applications". The email is never shown. Cancelling a job cancels its accepted applications, so their contacts disappear | `Application.shows_contacts`, `Job.cancel` in [jobs/models.py](../apps/jobs/models.py); [_my_application_card.html](../templates/jobs/_my_application_card.html) | [test_contacts.py](../tests/unit/jobs/test_contacts.py), [test_contacts_views.py](../tests/integration/jobs/test_contacts_views.py); `test_accepted_card_shows_the_contact`, `test_no_contact_without_shows_contacts` in [test_my_applications_views.py](../tests/integration/jobs/test_my_applications_views.py); end to end: `test_worker_applies_and_the_employer_accepts_on_two_phones` in [tests/e2e/test_application_flows.py](../tests/e2e/test_application_flows.py) (#28) |

## Chat (#35, #36)

One chat per accepted application, `/chat/<application id>/`. Spec: `docs/specs/chat.md`.

| Protection | How | Code | Tests |
|---|---|---|---|
| Only the two people of the application read or write | The application is looked up with both its worker and its job's employer in the query: anyone else gets 404, the same as for an id that does not exist; guests go to login. The polling request is checked the same way | `ChatView.get_application` in [chat/views.py](../apps/chat/views.py) | `test_stranger_gets_404`, `test_guest_is_sent_to_login` in [tests/integration/chat/test_views.py](../tests/integration/chat/test_views.py); `test_stranger_asking_gets_404` in [test_polling_views.py](../tests/integration/chat/test_polling_views.py) |
| Writing only while the contacts are shown | The same rule as the contacts (`Application.shows_contacts`, #25); afterwards the chat is read-only and a POST gets 404 (D1) | `Application.chat_writable` in [jobs/models.py](../apps/jobs/models.py), [chat/views.py](../apps/chat/views.py) | `test_chat_is_writable_only_while_the_contacts_are_shown` in [tests/unit/chat/test_models.py](../tests/unit/chat/test_models.py); `test_closed_chat_takes_no_message` in [test_views.py](../tests/integration/chat/test_views.py) |
| Nobody writes in someone else's name | The sender is always the logged-in user, never a form field | `ChatView.post` in [chat/views.py](../apps/chat/views.py) | `test_participant_sends_a_message` in [test_views.py](../tests/integration/chat/test_views.py) |
| A message cannot inject HTML and has a size limit | The template escapes the text; at most 1000 characters in the form and in the database (D5) | `Message` in [chat/models.py](../apps/chat/models.py), [templates/chat/](../templates/chat/) | `test_message_text_is_escaped`, `test_message_longer_than_1000_characters_is_refused` in [test_views.py](../tests/integration/chat/test_views.py); `test_text_longer_than_1000_characters_is_refused_by_the_database` in [test_models.py](../tests/unit/chat/test_models.py) |
| The unread count shows only one's own chats | A context processor counts the unread messages of the user's own chats, one query per page; guests get none and no query (`chat.md` R22, D18) | `unread_messages` in [chat/context_processors.py](../apps/chat/context_processors.py), `unread_count` in [chat/models.py](../apps/chat/models.py) | `test_unread_count_counts_the_other_side_in_all_chats`, `test_unread_count_is_one_query` in [test_unread.py](../tests/unit/chat/test_unread.py); `test_guest_page_does_not_count` in [test_unread_views.py](../tests/integration/chat/test_unread_views.py) |

Chat messages are translated by the Claude API like the other texts, see
[Translation](#translation-3136).

## Done, reviews and ratings (#37–#39)

Specs: `docs/specs/job-done.md`, `reviews.md`, `ratings.md`.

| Protection | How | Code | Tests |
|---|---|---|---|
| Only the two sides of real work review, once each | Only the worker and the employer of an accepted application of a done job, within 14 days of "done"; everyone else gets 404 on the review page, guests go to login | `Application.can_review` in [jobs/models.py](../apps/jobs/models.py), `ReviewCreateView` in [reviews/views.py](../apps/reviews/views.py) | `test_stranger_gets_404`, `test_job_that_is_not_done_gets_404`, `test_second_review_gets_404` in [tests/integration/reviews/test_views.py](../tests/integration/reviews/test_views.py); [test_models.py](../tests/unit/reviews/test_models.py) |
| One review per side, also with two tabs | A database constraint (`review_one_per_side`); a second tab that posts at the same time gets 404, not a 500 | `Review` in [reviews/models.py](../apps/reviews/models.py), `ReviewCreateView` | `test_review_saved_by_another_tab_meanwhile_gives_404` in [test_views.py](../tests/integration/reviews/test_views.py) |
| No revenge ratings | A review stays hidden until the other side rates too, or until the 14 days are over. The average, the count, the tags and the list count only visible reviews, so a hidden one never shows as a change in the average | `Review.is_visible`, `ReviewQuerySet.visible` in [reviews/models.py](../apps/reviews/models.py) | `test_review_is_hidden_until_the_other_side_rates` in [test_models.py](../tests/unit/reviews/test_models.py); `test_hidden_review_is_not_in_the_rating`, `test_visible_opens_a_one_sided_review_at_the_deadline` in [test_ratings.py](../tests/unit/reviews/test_ratings.py); `test_hidden_review_is_not_listed` in [test_review_list_views.py](../tests/integration/reviews/test_review_list_views.py) |
| Reviews hold no personal data | No free text: stars and fixed positive tags only, so no name, phone or accusation, and no moderation or AI translation needed (`reviews.md` D2) | `Review`, `WorkerTag`, `EmployerTag` in [reviews/models.py](../apps/reviews/models.py) | `test_tag_lists`, `test_tags_are_optional` in [test_models.py](../tests/unit/reviews/test_models.py) (the model has no text field to test) |
| The employer's public page does not tell where a worker worked (#39) | `/accounts/employers/<id>/` is open to everyone, like the job page: the card (no phone or email), the rating, the tag summary, the latest 5 reviews. A worker's review is signed "Worker" or "Crew of N", never by name. An id that is not an employer with a profile gives 404 | `EmployerDetailView` in [accounts/views.py](../apps/accounts/views.py), `Review.author_label` in [reviews/models.py](../apps/reviews/models.py) | `test_page_has_no_contact_details`, `test_page_of_someone_else_is_404` in [test_employer_detail_views.py](../tests/integration/accounts/test_employer_detail_views.py); `test_crews_review_is_signed_crew_of_n` in [test_review_list.py](../tests/unit/reviews/test_review_list.py) |
| The work permit is not shown as checked (#39) | The worker card says "Allowed to work in Germany (confirmed by the worker)": the site checks no document (`ratings.md` D12) | [_worker_profile_card.html](../templates/accounts/_worker_profile_card.html) | `test_profile_card_shows_confirmation_without_date` in [test_work_permit_views.py](../tests/integration/accounts/test_work_permit_views.py) |

## Email and address confirmation (#27, #81)

| Protection | How | Code | Tests |
|---|---|---|---|
| Email only to a confirmed address | No email at all goes to an address whose owner has not confirmed it (`email_verified_at` empty): a typo or someone else's address gets nothing | `send` in [jobs/notifications.py](../apps/jobs/notifications.py), `ConfirmedPasswordResetForm` in [accounts/forms.py](../apps/accounts/forms.py) | `test_no_email_to_an_unconfirmed_employer`, `test_no_email_to_an_unconfirmed_worker` in [test_notifications.py](../tests/unit/jobs/test_notifications.py); `test_password_reset_goes_only_to_a_confirmed_address` in [test_email_verified.py](../tests/unit/accounts/test_email_verified.py) |
| No contacts in emails | No phone, address or application message in any email; the person opens the site to see them | [jobs/notifications.py](../apps/jobs/notifications.py), [templates/emails/](../templates/emails/) | `test_decision_emails_hold_no_contact_data`, `test_new_application_email_holds_no_contact_data` in [test_notifications.py](../tests/unit/jobs/test_notifications.py) |
| The emails of #37 and #38 hold no contacts either | "Cancelled" (#37): the job type, date and start time. "Rate the employer" (#38): the employer's name, the job type, the date, the review deadline and the link to the review page. Only to confirmed addresses with emails on, in the reader's language. No test checks "no contact data" for these two; the tests check the expected parts of the text | `notify_cancelled`, `notify_review_request` in [jobs/notifications.py](../apps/jobs/notifications.py), [templates/emails/](../templates/emails/) | `test_cancelled_job_email`, `test_no_cancelled_email_when_the_worker_turned_them_off` in [test_job_cancel_filled.py](../tests/unit/jobs/test_job_cancel_filled.py); `test_email_links_to_the_review_page`, `test_worker_who_turned_them_off_gets_no_email` in [test_review_email_views.py](../tests/integration/reviews/test_review_email_views.py) |
| A failed email breaks nothing and leaks nothing | The error is logged with ids and the exception class only, never the provider's error text (it can hold the address) | `send` in [jobs/notifications.py](../apps/jobs/notifications.py) | `test_failed_email_is_logged_and_not_raised` in [test_notifications.py](../tests/unit/jobs/test_notifications.py) |
| A new account works only after its owner confirms the address (#81) | The account is inactive until the owner opens the emailed link and presses "Confirm email". The token is Django's reset token with its own salt and `email_verified_at` in the hash: nothing stored, works once, expires after 3 days (`PASSWORD_RESET_TIMEOUT`), and a password reset link does not confirm an address | `EmailVerificationTokenGenerator` in [accounts/tokens.py](../apps/accounts/tokens.py), `VerifyEmailView` in [accounts/views.py](../apps/accounts/views.py) | `test_token_works_only_until_the_address_is_confirmed`, `test_token_expires_after_the_password_reset_timeout`, `test_password_reset_token_is_not_a_confirmation_token` in [test_email_verification.py](../tests/unit/accounts/test_email_verification.py); `test_link_works_only_once` in [test_email_verification_views.py](../tests/integration/accounts/test_email_verification_views.py) |
| Mail scanners cannot use up the link | Opening the link changes nothing; only the POST of the button confirms | `VerifyEmailView` in [accounts/views.py](../apps/accounts/views.py) | `test_opening_the_link_only_shows_a_button` in [test_email_verification_views.py](../tests/integration/accounts/test_email_verification_views.py) |
| Login and the resend page do not tell who is registered | The hint "Please confirm your email first" needs the right password; an account an admin turned off keeps the usual error. The resend page answers the same for every address and sends at most one link per account every 10 minutes | `LoginForm.get_invalid_login_error` in [accounts/forms.py](../apps/accounts/forms.py), `User.can_get_verification_email` in [accounts/models.py](../apps/accounts/models.py), `ResendVerificationView` in [accounts/views.py](../apps/accounts/views.py) | `test_unconfirmed_account_with_a_wrong_password_gets_the_usual_error`, `test_blocked_account_with_a_confirmed_address_gets_the_usual_error`, `test_new_link_at_most_every_10_minutes` in [test_email_verification.py](../tests/unit/accounts/test_email_verification.py); `test_resend_answers_the_same_and_sends_nothing` in [test_email_verification_views.py](../tests/integration/accounts/test_email_verification_views.py) |
| Only superusers switch the confirmation off | The demo switch "Email verification required" (`SiteSettings`) is visible and changeable only by superusers, whatever permissions a staff user has | `SiteSettingsAdmin` in [accounts/admin.py](../apps/accounts/admin.py) | `test_staff_without_superuser_cannot_see_or_change_the_switch` in [test_site_settings_views.py](../tests/integration/accounts/test_site_settings_views.py) |

## Logs (#124, #137)

Everything goes to stdout, which Render shows in its Logs tab (`LOGGING` in
[config/settings/base.py](../config/settings/base.py), one handler on the root logger).

| Protection | How | Code | Tests |
|---|---|---|---|
| Our events carry ids only | Registration, failed login (also on `/admin/`, through the `user_login_failed` signal), job created / cancelled / done (#37), application created, accepted, rejected, cancelled, withdrawn, review published (#38), emails sent or failed: `user_id=…`, `job_id=…`, `application_id=…`. The email typed at a failed login is never logged (`unknown account`), nor an application's message. Chat messages are not logged at all. The lines "Job done" and "Review published" have no test of their own | `log_failed_login` in [accounts/signals.py](../apps/accounts/signals.py), [accounts/views.py](../apps/accounts/views.py), [jobs/views.py](../apps/jobs/views.py) | `test_unknown_email_is_logged_without_the_email`, `test_failed_admin_login_is_logged_too` in [tests/integration/accounts/test_logging.py](../tests/integration/accounts/test_logging.py); `test_applying_is_logged_with_ids_and_without_the_message` in [tests/integration/jobs/test_logging.py](../tests/integration/jobs/test_logging.py); `test_accepting_and_filling_are_logged_with_ids_only` in [test_accept_reject_views.py](../tests/integration/jobs/test_accept_reject_views.py) |
| Server errors reach the logs | Django prints a 500 with its traceback only with DEBUG on; our `LOGGING` sends it to stdout with DEBUG off too, once | `LOGGING` in [base.py](../config/settings/base.py) | `test_server_error_is_printed_to_stdout_with_debug_off`, `test_server_error_is_printed_once_with_debug_on`, `test_local_settings_do_not_change_the_production_levels` in [tests/unit/project/test_logging.py](../tests/unit/project/test_logging.py) |
| Request lines without personal data | gunicorn's access log is off (its default line starts with the visitor's IP). Our own line: method, path without the query string, status and time — no IP, no User-Agent, no Referer. The password reset link is logged as its URL pattern `/accounts/reset/<uidb64>/<token>/`, also when another middleware answers first. Render's health check and static files are not logged | `GUNICORN_CMD_ARGS` in [render.yaml](../render.yaml), `RequestLogMiddleware` in [config/middleware.py](../config/middleware.py) (production only); `docs/specs/request-logging.md` | `test_render_starts_gunicorn_without_an_access_log` in [tests/unit/project/test_request_logging_setup.py](../tests/unit/project/test_request_logging_setup.py); `test_password_reset_link_is_logged_without_uid_and_token`, `test_reset_link_is_hidden_when_a_middleware_answers_first`, `test_user_agent_and_referer_are_not_logged`, `test_query_string_is_not_logged`, `test_render_health_check_is_not_logged` in [tests/integration/project/test_request_logging.py](../tests/integration/project/test_request_logging.py) |

## Language (#29)

| Protection | How | Code | Tests |
|---|---|---|---|
| The switcher changes only the language | POST only with the CSRF token; Django's `set_language` refuses a `next` on another site (no open redirect), and an unknown language code changes nothing. Since the switcher is a form on every page, guests now get the `csrftoken` cookie on every page | `LanguageView` in [accounts/views.py](../apps/accounts/views.py); `docs/specs/i18n.md` D8 | `test_next_to_another_site_goes_home`, `test_switching_needs_a_post`, `test_unknown_language_changes_nothing` in [test_language_views.py](../tests/integration/accounts/test_language_views.py) |
| A logged-in user's language is in the profile, not only in the cookie | `preferred_language` can now be changed on the site (before only in the admin); signup stores the language in use; the profile wins over the cookie, so site and emails speak the same language on every device | `UserLanguageMiddleware` in [accounts/middleware.py](../apps/accounts/middleware.py); `docs/specs/i18n.md` D1, D3 | `test_logged_in_switch_is_saved_in_the_profile`, `test_profile_language_wins_over_the_cookie` in [test_language_views.py](../tests/integration/accounts/test_language_views.py); `test_middleware_switches_to_the_profile_language` in [test_language.py](../tests/unit/accounts/test_language.py) |

## Translation (#31–#36)

Job descriptions (#32), application messages (#33) and chat messages (#36) are translated by
the Claude API (Anthropic). Specs: `docs/specs/ai-translation.md`, `job-translation.md`,
`application-translation.md`, `chat-translation.md`.

| Protection | How | Code | Tests |
|---|---|---|---|
| Only the text leaves, to one processor | Anthropic gets the text and nothing else: no email, name or id. When it leaves: a job description when it is saved (its language is detected, D11 of job-translation.md) and when a reader in another language opens the job; an application message when it is sent (detected and translated into the employer's language at once); a chat message when it is sent, twice: language detection and the translation into the other person's language (#36). Anthropic does not train on API data — a contract term, Commercial Terms section B "Customer Content" (<https://www.anthropic.com/legal/commercial-terms>), and the Privacy Center (<https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training>; the exceptions are feedback buttons and an opt-in, which we do not use); deleted within 30 days (up to 2 years if flagged for a policy violation). Both checked on 2026-11-10 | [translations/backends/claude.py](../apps/translations/backends/claude.py), `JobApplyView` in [jobs/views.py](../apps/jobs/views.py), `ChatView.post` in [chat/views.py](../apps/chat/views.py) | `test_users_text_is_data_inside_text_tags` in [test_claude_backend.py](../tests/unit/translations/test_claude_backend.py) |
| The cache keeps no source text | A row is the SHA-256 of the source + language → translation | `Translation` in [translations/models.py](../apps/translations/models.py) | `test_row_stores_the_hash_not_the_source_text` in [test_services.py](../tests/integration/translations/test_services.py) |
| Translations do not outlive their text | Deleting a job, an application, a chat message or the account (`CASCADE`) deletes the cached translations of its text; editing a description deletes those of the old text. Application and chat messages are never edited | `forget` in [translations/services.py](../apps/translations/services.py); `forget_description`, `forget_message` in [jobs/models.py](../apps/jobs/models.py); `forget_text` in [chat/models.py](../apps/chat/models.py); `JobEditView` in [jobs/views.py](../apps/jobs/views.py) | `test_deleting_a_job_forgets_its_translations`, `test_deleting_the_employer_forgets_the_translations` in [test_descriptions.py](../tests/unit/jobs/test_descriptions.py); `test_new_description_forgets_the_old_translations` in [test_job_translation_views.py](../tests/integration/jobs/test_job_translation_views.py); `test_deleting_forgets_the_translations_of_the_message` in [test_application_translation.py](../tests/unit/jobs/test_application_translation.py) and in [test_chat_translation.py](../tests/unit/chat/test_chat_translation.py) |
| Logs never hold the text | The log line of a call, a failure or a skip has the language, a 12-character hash prefix, the token counts or the error class | [translations/services.py](../apps/translations/services.py), [translations/backends/claude.py](../apps/translations/backends/claude.py) | `test_each_call_is_logged_without_the_text` in [test_claude_backend.py](../tests/unit/translations/test_claude_backend.py) and [test_claude_detect.py](../tests/unit/translations/test_claude_detect.py); `test_failure_is_logged_without_the_text` in [test_errors_and_limits.py](../tests/integration/translations/test_errors_and_limits.py) |
| A prompt injection changes only the author's own translation | The text goes inside `<text>` tags and the prompt says it is data (ai-translation.md D9) | [translations/backends/claude.py](../apps/translations/backends/claude.py) | `test_users_text_is_data_inside_text_tags` in [test_claude_backend.py](../tests/unit/translations/test_claude_backend.py) |
| A failing API never breaks a page | Network, timeout, 429, 529, a bad key or no credit: the reader gets the original with "Translation is not available right now", and nothing is cached (ai-translation.md D15) | `translate` in [translations/services.py](../apps/translations/services.py) | `test_failed_translation_gives_the_original`, `test_failed_translation_is_not_cached` in [test_errors_and_limits.py](../tests/integration/translations/test_errors_and_limits.py) |
| The cost is capped | Texts over 1000 characters are not sent (job descriptions are limited to 1000 in the form); at most 300 new translations in 24 hours for the whole site, shared by descriptions, applications and chat messages (#36); client timeout 10 s, 1 retry, `max_tokens` 1500. Outside the code: a $3/month spend limit in the Anthropic Console, auto-reload off | [translations/services.py](../apps/translations/services.py), [translations/backends/claude.py](../apps/translations/backends/claude.py) | `test_text_of_1001_characters_is_not_sent`, `test_new_text_is_not_sent_after_300_today`, `test_limits_are_1000_characters_and_300_a_day` in [test_errors_and_limits.py](../tests/integration/translations/test_errors_and_limits.py); `test_description_of_1001_characters_is_refused` in [test_description_length.py](../tests/unit/jobs/test_description_length.py) |
| The key only on Render | `ANTHROPIC_API_KEY` lives only in Render's environment (`sync: false`); production does not start without it; locally and in tests the fake translator is used, so no text leaves the computer | [production.py](../config/settings/production.py), [render.yaml](../render.yaml) | `test_production_does_not_start_without_the_key`, `test_render_asks_for_the_key`, `test_local_settings_use_the_fake_translator` in [tests/unit/project/test_translation_production.py](../tests/unit/project/test_translation_production.py) |

## Job places and the map (#41, #42)

| Protection | How | Code | Tests |
|---|---|---|---|
| No address leaves the site | There is no geocoding service. A job's map point is the centre of its district or town, one of 69 fixed points, never its address, so the map cannot show the building (`docs/specs/job-places.md` D1, D7) | `Job.map_point` in [jobs/models.py](../apps/jobs/models.py), [jobs/places.py](../apps/jobs/places.py) | `test_map_point_is_the_district_centre`, `test_job_has_no_coordinate_fields` in [test_places.py](../tests/unit/jobs/test_places.py) |
| The place search stores nothing | `/jobs/places/?q=` answers with public place names and postcodes only and neither stores nor logs the query (`job-places.md` D18). Open to everyone since #42: the job filter uses it too (`docs/specs/job-map.md` D15) | `PlaceSearchView` in [jobs/views.py](../apps/jobs/views.py) | `test_place_search_answers_a_guest_and_a_worker` in [test_place_radius_views.py](../tests/integration/jobs/test_place_radius_views.py) |
| "Near me" sends only a rough point | The browser asks for the location; the page sends it as `?near=lat,lng` rounded to 2 decimals (~1 km), never the exact point. It is not stored, but it ends up in the URL, the browser history and Render's request logs (`job-map.md` D1). A value that is not a point is ignored | the inline script in [_job_filters.html](../templates/jobs/_job_filters.html), `JobFilterForm.clean_near` in [jobs/forms.py](../apps/jobs/forms.py) | `test_near_is_a_hidden_field`, `test_an_invalid_point_filters_nothing` in [test_near_me.py](../tests/unit/jobs/test_near_me.py) |
| Map tiles see as little as possible | Leaflet is served from our server; only `/jobs/map/` and the map next to the list load tiles from `tile.openstreetmap.org`, so OpenStreetMap sees the visitor's IP. The Referer carries only our origin (`referrerPolicy: "strict-origin-when-cross-origin"`), never the page's query with `near` | [_job_map.html](../templates/jobs/_job_map.html), `static/leaflet/` | `test_map_loads_leaflet_from_our_server_and_tiles_from_osm` in [test_job_map_views.py](../tests/integration/jobs/test_job_map_views.py) |

## Data export and account deletion (#44)

| Protection | How | Code | Tests |
|---|---|---|---|
| Only the logged-in user, only their own data | Both pages need a login and work on `request.user` only | `DataExportView`, `AccountDeleteView` (`LoginRequiredMixin`) in [accounts/views.py](../apps/accounts/views.py) | `test_guest_is_sent_to_login` in [test_export_views.py](../tests/integration/accounts/test_export_views.py) and [test_account_delete_views.py](../tests/integration/accounts/test_account_delete_views.py) |
| The export shows nothing the user cannot already see on the site | No password hash, no review that is still hidden, a worker's review signed "Worker" / "Crew of 3", never their name; no other user's applications or jobs (`docs/specs/account-deletion.md` D2) | `export_data` in [accounts/export.py](../apps/accounts/export.py) | `test_password_is_not_exported`, `test_hidden_review_about_me_stays_out`, `test_workers_review_does_not_name_the_worker`, `test_worker_does_not_get_others_applications`, `test_employer_does_not_get_others_jobs` in [test_export.py](../tests/unit/accounts/test_export.py) |
| The file is never cached | `never_cache` sets `Cache-Control: no-store, private` | `DataExportView` | `test_file_is_never_cached` in [test_export_views.py](../tests/integration/accounts/test_export_views.py) |
| Deleting only on purpose, by the owner | The user's password is asked (D4); a POST with a CSRF token; the user is logged out; only the user id is logged | `AccountDeleteForm` in [accounts/forms.py](../apps/accounts/forms.py) | `test_wrong_password_is_refused` in [test_deletion.py](../tests/unit/accounts/test_deletion.py); `test_wrong_password_deletes_nothing`, `test_right_password_deletes_and_logs_out` in [test_account_delete_views.py](../tests/integration/accounts/test_account_delete_views.py) |
| Deleting removes everything | `CASCADE` from the user, photo files in the storage included (D1) | the models' foreign keys | `test_deleting_a_worker_deletes_their_applications_and_chats`, `test_deleting_an_employer_deletes_photo_files` in [test_account_delete_views.py](../tests/integration/accounts/test_account_delete_views.py) |
| No one is left without their worker | An accepted job still ahead blocks the deletion, also for a hand-made POST (D6) | `jobs_in_the_way` in [accounts/deletion.py](../apps/accounts/deletion.py) | `test_post_with_a_job_ahead_deletes_nothing` in [test_account_delete_views.py](../tests/integration/accounts/test_account_delete_views.py) |
| A user without a role can still leave | Both pages are open before onboarding (D11) | `OnboardingMiddleware.is_allowed` in [accounts/middleware.py](../apps/accounts/middleware.py) | `test_user_without_role_reaches_both_pages` in [test_account_delete_views.py](../tests/integration/accounts/test_account_delete_views.py) |

## Moderation (#45)

| Protection | How | Code | Tests |
|---|---|---|---|
| A blocked user is out at once | `User.blocked_at` / `blocked_reason` / `blocked_note`: a blocked user cannot log in and an open session ends on its next request; their open and filled jobs are removed, contacts with them are hidden, they get no emails; a moderator cannot block themselves (`docs/specs/moderation.md` D8–D15) | `User.block` in [accounts/models.py](../apps/accounts/models.py) | [test_blocking.py](../tests/unit/accounts/test_blocking.py) (e.g. `test_moderator_cannot_block_themselves`), [test_blocking_views.py](../tests/integration/accounts/test_blocking_views.py) (e.g. `test_open_session_ends_after_the_block`) |
| A removed job is hidden | It answers 404 to everyone but its employer and the workers who applied; its contacts are hidden and nobody can apply (D1–D7, D20–D22) | `Job.objects.visible_to` in [jobs/models.py](../apps/jobs/models.py) | [test_moderation.py](../tests/unit/jobs/test_moderation.py), [test_moderation_views.py](../tests/integration/jobs/test_moderation_views.py) (e.g. `test_guest_gets_404_for_a_removed_job`) |
| Appeals reach only the right person | `/blocked/` opens only after the right password, through a session mark that holds the user's id for 15 minutes; the page is `never_cache`; one appeal per block or removal; only the job's employer appeals a removed job; the "Appeals" count is shown to staff only. The moderator's note is never shown to the user (D16–D26) | [accounts/views.py](../apps/accounts/views.py), `Appeal` in [accounts/models.py](../apps/accounts/models.py) | [test_appeals.py](../tests/unit/accounts/test_appeals.py), [test_appeal_pages.py](../tests/unit/accounts/test_appeal_pages.py), [test_appeal_views.py](../tests/integration/accounts/test_appeal_views.py) (e.g. `test_blocked_page_is_never_cached`, `test_another_employer_cannot_appeal_the_job`) |
| A hidden review is gone everywhere | `Review.removed_at` leaves it out of every page, rating and the "about me" part of the export; the row stays, so its author cannot rate again (D30) | `ReviewQuerySet` in [reviews/models.py](../apps/reviews/models.py) | [test_moderation.py](../tests/unit/reviews/test_moderation.py), [test_moderation_views.py](../tests/integration/reviews/test_moderation_views.py) |

## Rate limits (#91)

The counters live in the memory of the one gunicorn worker (Django's default local-memory
cache, `docs/specs/rate-limits.md` D1, [ADR-0009](adr/0009-one-gunicorn-worker.md)).

| Protection | How | Code | Tests |
|---|---|---|---|
| Password guessing is slowed down | 5 failed logins per email and 30 per IP in 15 minutes (a fixed period from the first failure). While blocked even the right password is refused, with one message for every address, so it tells nothing about which accounts exist; a successful login resets only the email's count | `LoginForm.clean` in [accounts/forms.py](../apps/accounts/forms.py), `RateLimit` in [accounts/ratelimit.py](../apps/accounts/ratelimit.py) | `test_after_five_failures_even_the_right_password_is_refused`, `test_an_unknown_email_is_blocked_with_the_same_message`, `test_thirty_failures_from_one_ip_block_every_email`, `test_a_successful_login_keeps_the_ip_counter` in [test_rate_limits.py](../tests/unit/accounts/test_rate_limits.py); `test_login_page_refuses_the_right_password_after_five_failures` in [test_rate_limit_views.py](../tests/integration/accounts/test_rate_limit_views.py) |
| No one can flood an inbox through us | Password reset and "Send the link again" share 5 per address and 30 per IP in 15 minutes; over the limit nothing is sent, and the page looks the same | `EmailRequestLimitMixin` in [accounts/views.py](../apps/accounts/views.py) | `test_password_reset_sends_at_most_five_emails`, `test_password_reset_limit_does_not_tell_which_addresses_exist`, `test_reset_and_resend_share_one_count_per_address` in [test_rate_limit_views.py](../tests/integration/accounts/test_rate_limit_views.py) |
| Blocks are logged without personal data | One WARNING when a block starts, with the user id only, never the email or the IP | [accounts/ratelimit.py](../apps/accounts/ratelimit.py) | `test_the_start_of_a_block_is_logged_once_with_the_user_id`, `test_the_block_of_an_ip_is_logged_without_the_ip` in [test_rate_limits.py](../tests/unit/accounts/test_rate_limits.py) |
| One user cannot use up the translation budget | At most 10 chat messages a minute and 100 a day per user, checked before Claude is asked for the language | [chat/limits.py](../apps/chat/limits.py), `ChatView.post` in [chat/views.py](../apps/chat/views.py) | `test_the_eleventh_message_in_a_minute_is_not_sent` (Claude asked 10 times, not 11) in [test_chat_limit_views.py](../tests/integration/chat/test_chat_limit_views.py), [test_chat_limits.py](../tests/unit/chat/test_chat_limits.py) |

## Django defaults we rely on

Not tested separately, because they are Django's own behaviour and not our settings:

- **XSS:** templates escape every value, so text a user typed is shown as text, not run as code.
- **SQL injection:** we use the ORM only, which sends values separately from the SQL query.
- **Clickjacking:** `XFrameOptionsMiddleware` ([base.py](../config/settings/base.py)) stops other
  sites from showing our pages in a hidden frame. It is part of the deploy check below.

## HTTPS in production (#5)

Locally the traffic never leaves the computer and `runserver` has no HTTPS, so these settings
are on only in [config/settings/production.py](../config/settings/production.py):

| Setting | Why |
|---|---|
| `SECURE_PROXY_SSL_HEADER` | Render's proxy handles HTTPS and passes the request on as http, with a header saying it was https. Without trusting that header, the redirect below would loop forever |
| `SECURE_SSL_REDIRECT` | Every `http://` request is sent to `https://` |
| `SECURE_HSTS_SECONDS = 3600` | The browser remembers to use only HTTPS for one hour. Short on purpose until HTTPS is confirmed working; to be raised later |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | Cookies only travel over HTTPS, never as plain text on public Wi-Fi |
| `DEBUG = False` | Error pages do not show code, paths or settings |

Tests in [tests/unit/project/test_deploy.py](../tests/unit/project/test_deploy.py):
`test_production_uses_https_only` checks the values above, and
`test_production_passes_the_django_deploy_check` runs Django's own checklist
(`manage.py check --deploy`). Both are needed: the checklist does not look at
`SECURE_PROXY_SSL_HEADER`, but it covers about 15 other points. Two of its warnings are
accepted on purpose, see [Known limitations](#known-limitations).

## Hosting and secrets

- **No secrets in the repo.** `SECRET_KEY` and `DATABASE_URL` come from environment variables
  and have no default, so the app does not start without them
  ([base.py](../config/settings/base.py)). Locally they live in `.env`, which is in
  [.gitignore](../.gitignore); [.env.example](../.env.example) has only placeholders. On Render
  the secret key is generated once by Render ([render.yaml](../render.yaml)); CI uses a dummy key
  ([ci.yml](../.github/workflows/ci.yml)).
- **Data is stored in the EU.** The web service runs on Render, the database and the job photos
  on Supabase, all in Frankfurt ([render.yaml](../render.yaml)); emails go through Brevo in
  France (#27). The exception is translation: job descriptions and application messages are
  processed by Anthropic in the US (#31), see [Known limitations](#known-limitations).
- **Email key only on Render.** The Brevo key `bauhelfer-render` has only the "Transactional
  email" permission and lives only in Render's environment (`sync: false` in
  [render.yaml](../render.yaml)); production does not start without `BREVO_API_KEY` or
  `DEFAULT_FROM_EMAIL` (tests `test_production_does_not_start_without_an_email_variable`,
  `test_render_asks_for_the_email_variables` in
  [tests/unit/project/test_email_production.py](../tests/unit/project/test_email_production.py)). Locally and in tests the
  console backend is used, so no email leaves the computer.
- **Django Debug Toolbar never reaches the live site (#135).** It shows SQL with its values,
  settings and the request. It is a dev dependency (`uv sync --no-dev` on Render does not
  install it), added only in [config/settings/local.py](../config/settings/local.py), shown only
  with DEBUG on and to `INTERNAL_IPS = ["127.0.0.1"]`; [config/urls.py](../config/urls.py) adds
  `/__debug__/` only when the app is installed (tests `test_production_does_not_add_the_toolbar`,
  `test_the_test_run_does_not_add_the_toolbar` in
  [tests/unit/project/test_debug_toolbar_settings.py](../tests/unit/project/test_debug_toolbar_settings.py);
  `test_toolbar_hides_with_debug_off`, `test_urls_load_without_the_toolbar_package` in
  [tests/integration/project/test_debug_toolbar_page.py](../tests/integration/project/test_debug_toolbar_page.py)).
- **Photo storage keys only on Render.** The S3 key pair of Supabase Storage bypasses Supabase's
  row-level security, so it lives only in Render's environment (`sync: false` in
  [render.yaml](../render.yaml)), never in the repo; production does not start without the six
  `MEDIA_*` variables ([production.py](../config/settings/production.py); tests
  `test_production_does_not_start_without_a_storage_variable`,
  `test_render_asks_for_the_storage_variables` in
  [tests/unit/project/test_media_production.py](../tests/unit/project/test_media_production.py)).
- **Only allowed host names.** Production answers only on the name Render gives the service
  (`ALLOWED_HOSTS` in [production.py](../config/settings/production.py); tests
  `test_production_allows_the_host_name_render_gives_the_service` and
  `test_production_without_render_adds_no_empty_host`).
- **No CDN.** CSS and HTMX are served from our own server, so no third party sees our visitors or
  can change the code they run (`test_layout_loads_css_and_htmx`,
  `test_htmx_file_is_served_in_the_chosen_version` in
  [tests/integration/project/test_base_layout.py](../tests/integration/project/test_base_layout.py)). Job photos are the exception: the
  browser loads them from Supabase's public address (`MEDIA_PUBLIC_URL`), so Supabase — already
  our database host, in the EU — sees the IP address of visitors of pages with photos. Map
  tiles are the other exception (#42): pages with a map load them from OpenStreetMap, which
  sees the visitor's IP, see [Job places and the map](#job-places-and-the-map-41-42).

## Tests

- **Fast password hashing only in tests.** The root [conftest.py](../conftest.py) switches tests
  to one MD5 round (the run went from ~2 min to ~30 s); production keeps PBKDF2, checked by
  `test_production_hashes_passwords_with_pbkdf2` in [tests/unit/project/test_deploy.py](../tests/unit/project/test_deploy.py).
- **`DJANGO_ALLOW_ASYNC_UNSAFE`** is set only in [tests/e2e/conftest.py](../tests/e2e/conftest.py)
  (Playwright's event loop), never in the site settings.
- **Playwright traces hold only test data.** `test-results/` holds everything the E2E tests
  typed, passwords included, so it is in [.gitignore](../.gitignore). Since #21 a failed CI run
  uploads it as the `playwright-traces` artifact, which anyone signed in to GitHub can download
  from this public repo: the E2E tests use made-up accounts only, never real data.
- **Photos never go to a real bucket in tests.** The root [conftest.py](../conftest.py) switches
  file storage to memory (`in_memory_file_storage`); the production storage settings are tested
  with made-up values and no network ([tests/unit/project/test_media_production.py](../tests/unit/project/test_media_production.py)).

## Repository and CI

- **`main` is protected** (ruleset "Protect main"): no direct pushes, no force pushes, no
  deleting; every change goes through a pull request, and the CI check `test` (ruff + pytest)
  must be green before merging.
- **Deploy only after green CI:** Render deploys `main` only when the checks pass
  (`autoDeployTrigger: checksPass` in [render.yaml](../render.yaml)).
- **CI can only read:** the workflow's token may read the code and issues, nothing else
  (`permissions` in [ci.yml](../.github/workflows/ci.yml)).
- **Private vulnerability reporting** is on, see
  [Reporting a vulnerability](#reporting-a-vulnerability).

## Known limitations

- **Signup shows that an email is taken** ("User with this Email already exists.",
  `test_register_with_taken_email_shows_an_error`). Someone could use it to check whether an
  address is registered. Accepted in #81 (`docs/specs/email-verification.md` D3): hiding it
  would mean emailing the owner on every attempt, and anyone could use that to flood a real
  person. #91 limits logins and emails, not signup: revisit when signup gets its own rate
  limit.
- **Rate limits (#91, `docs/specs/rate-limits.md`):** (a) anyone who knows an address can keep
  its owner from logging in with 5 wrong passwords every 15 minutes; password reset still
  works, and the block ends by itself. (b) A deploy or restart sets all counters to zero.
  (c) **The IP limit can be skipped:** Render keeps an `X-Forwarded-For` header sent by the
  visitor and appends the real address after it, and `client_ip` takes the leftmost one, so a
  script with a new fake address on every try is never blocked by it (checked on the live site
  on 2026-12-25: 31 tries, never blocked). A normal browser sends no such header, and the email
  limit does not depend on the IP. Fix: #198. (d) The chat day limit is per user: a hundred
  accounts with accepted applications could still send more, but each needs an employer to
  accept them first.
- **No privacy page (#43 in Stretch).** The site is a non-commercial student project with test
  data only, and the footer of every page says so: "Student project with test data only.
  Please do not enter real personal data." (`templates/base.html`,
  `test_footer_says_the_site_holds_test_data_only` in
  [test_base_layout.py](../tests/integration/project/test_base_layout.py)). A privacy notice is
  required before a real launch (GDPR Art. 13): it must name Anthropic, Brevo, Supabase and
  OpenStreetMap, and the rights to access, portability and erasure.
- **Account deletion (#44, `docs/specs/account-deletion.md`):** the other side loses the shared
  chats and both reviews; an export holds the other person's name and messages; photo links in
  an old export stop working once the job is deleted.
- **A blocked user learns why (#45, `moderation.md` D13):** with the right password the login
  says the account is blocked and why; with a wrong one it shows the usual error, so it still
  does not reveal which addresses are registered.
- **Address confirmation (#81):** accounts that are never confirmed stay in the database,
  inactive. One email goes to every address typed at signup, made-up ones included; Brevo
  blocks an address after a hard bounce. While the demo switch is off, new accounts are active
  but unconfirmed and get no email, password reset included, until they confirm with the
  resend page.
- **Email (#27):** (a) Brevo adds a List-Unsubscribe header; clicking "Unsubscribe" in Gmail puts
  the address on Brevo's blocklist, so no email reaches it any more, password reset included,
  while the site still shows the checkbox on. (b) Reply-To is the project mailbox, so users'
  replies land there. (c) 300 emails a day; above that, sending fails and is only logged.
  (d) A decision made in Django admin sends no email.
- **Logs (#124, #137):** Render keeps them 7 days (Hobby workspace) and silently drops lines
  above 6,000 per minute per instance. Only the events listed above are checked for personal
  data: a new `logger.info(user.email)` elsewhere would fail no test. Django's own
  `django.request` lines (404, 500) still hold the full path: if the reset page itself crashes,
  the 500 line holds the uid and token (visible only in the Render dashboard; the token dies
  with a password change or after 3 days; revisit when such a line shows up). A 404 path is
  logged as typed. Anyone can send the User-Agent `Render/1.0` and get no request line (our
  events and Django's 4xx/5xx lines still appear).
- **Django Debug Toolbar with `runserver 0.0.0.0`.** `local.py` with DEBUG on is meant for one's
  own machine; started that way, the toolbar is still shown only to 127.0.0.1.
- **HSTS only for one hour, no subdomains, no preload list.** The site lives on
  `bauhelfer.onrender.com`, a subdomain of Render's domain. The preload list needs our own
  domain, which is not on the free plan. These are the two accepted deploy-check warnings
  (`security.W005`, `security.W021`).
- **The work permit is the worker's own statement**, not a document check: anyone can tick the
  box. Employers remain responsible for checking papers before hiring (SchwarzArbG, AufenthG
  § 4a); BauHelfer does not claim otherwise.
- **Phone numbers saved before #109 are not re-checked.** A validator runs only when a form is
  saved, so an old wrong number stays until the user edits the profile. Today the database has
  only test accounts. With real users: count the invalid numbers, fix only the unambiguous ones
  in a data migration, ask users to correct the rest, never delete silently; a database
  constraint last.
- **Two applications at the same instant** by the same worker: the second gets a 500 from the
  unique constraint instead of a message; the data stays right (`docs/specs/application.md`
  D5).
- **A status changed in Django admin skips the rules:** no filling, no closing, no email
  (`docs/specs/accept-reject.md` D17).
- **The browser's `confirm()`** before Reject, Cancel, Withdraw and Mark as done (#37) guards against a mistake, not
  an attack: the server checks every POST anyway.
- **A work permit cleared by an admin** leaves the worker's applications as they are; they show
  a red "Work permit not confirmed" chip, and the employer can still accept. Decided in #96:
  rare, and checking papers is the employer's duty anyway (see the work permit above).
- **A phone that was seen cannot be taken back.** Hiding it after the job only stops the site
  from showing it. Phones given before #25 were saved without the "who sees it" hint (but shown
  to no one until then).
- **The address is hidden in text only.** A job photo can still show a house number, a facade,
  a face or a number plate (`docs/specs/job-photos.md` D32). Decided in #95 to keep it simple
  for now: no upload hint, no private photos.
- **Photos are public.** The bucket is public: anyone with a photo's address can open it. The
  names are random (128 bits) and the job list is public anyway (`docs/specs/job-photos.md`
  D30).
- **Cancelled and past jobs keep a public page** with district, date and description, and their
  photos stay until the job or the account is deleted. Revisit before a real launch (data
  minimisation).
- **Translated texts leave the EU (#31–#36).** Job descriptions, application messages and chat
  messages go to
  Anthropic's API, which processes them in the US (no EU region). They can hold personal data,
  e.g. a name and a phone number. Legal basis: Anthropic's Data Processing Addendum with the EU
  Standard Contractual Clauses (GDPR Art. 46). Remaining risk: the contract does not stop US
  authorities from requesting data from a US company (why the EU court struck down Privacy
  Shield, Schrems II, 2020). What limits it: only the text is sent, no training, deleted within
  30 days, at most 1000 characters and 300 new translations a day, no source text in our
  database or logs (see [Translation](#translation-3136)). Missing before a real launch: the
  privacy page must name Anthropic and the transfer to the US (GDPR Art. 13, #43); possibly an
  EU-hosted translator (Claude on AWS Bedrock in Frankfurt, or DeepL). Not done now: a new
  dependency and account, and the project has test data only.
- **Translation details:** detecting a text's language is not counted in the daily limit of 300
  (about $0.0001 each; the Console's spend limit still caps the month; job-translation.md D11).
  Two texts that are the same (two jobs, or two "Hallo" messages) share their cached
  translations, so deleting one forgets them for both (ai-translation.md D3). Applications sent
  before #33 have no language and are translated for every reader (application-translation.md
  D10). Chat messages share the daily limit of 300 with the other texts, so a busy chat day
  can use it up for everyone (`docs/specs/chat-translation.md`).
- **"Done" is the employer's word (#37).** The app cannot know whether the work happened, so
  an employer can mark done work that did not take place; the reviews of #38 are the only
  check, and only if the workers write one.
- **A filled job whose work did not happen stays "Filled" for ever** if it was not cancelled
  before its day ended (#37, `docs/specs/job-done.md`).
- **Ratings do not show everything (#38).** A late cancellation by either side leaves no trace
  in the ratings (an idea for later: `docs/specs/reviews.md` D1, option B). Two users who know
  each other can rate each other 5★ for work that did not happen.
- **A new review shows up late (#39):** only when both sides have rated, or 14 days after
  "done" — the price of no revenge ratings.
- **The employer's page is public (#39):** anyone can see a company's latest ratings with the
  job types and dates of its done jobs (`docs/specs/ratings.md` D4).
- **Chat (#35):** an open chat asks the server every 4 seconds, also in a background tab
  (`docs/specs/chat.md` D11, D13). Each sent message costs a language detection, which is not
  counted in the 300 a day (`docs/specs/chat-translation.md`); since #91 a user can send at most
  10 messages a minute and 100 a day, see [Rate limits](#rate-limits-91). Messages are
  stored in plain text: whoever has database access can read them.
- **Only the phone format is checked:** "+49 (0)151 …" passes, though some phones cannot dial
  the "(0)". Decided not to add a rule for it.
