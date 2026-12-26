# NutriSolve redesign

The approved design for the app (KAN-87, KAN-86): 54 screens, each for desktop and phone.
This folder is reference only. Nothing here is part of the running app, and all people and data in it are made up.

| Folder | What it is |
|---|---|
| `screens/` | Pictures of every screen, desktop (1440 px wide) and phone (390 px wide) |
| `prototype/` | The clickable Vue prototype the pictures come from |
| `figma-plugin/` | The local Figma plugin that draws these screens as editable layers |

Figma file: https://www.figma.com/design/ozx7OKS7H38Ls43Up7Mjkp

## Open the prototype

```
cd design/prototype
npm install
npm run dev
```

Open http://127.0.0.1:5180/#screens for the list of screens. The routes in the tables below go after the address, such as http://127.0.0.1:5180/#signin.

## Use it when building the app

- Look at the picture first, then the matching file in `prototype/src/v6/`.
- Colours: `prototype/src/v6/t.css` sets the final values. `prototype/src/app.css` holds the base token names, and its green colours and Instrument Sans font are older and get overridden.
- Copy the look, not the code. The prototype is compressed and keeps its data in memory; the app needs readable components that call the real API.
- The prototype shows features the app does not have yet, such as Google sign-in, password reset, email invites, meal plans and allergy checks. Leave those out until their Jira story is built.
- `figma-plugin/code.js` is a large generated file. There is no need to read it.

## Photos

`prototype/src/photos/` holds food photos from Flickr under CC BY 2.0. The licence asks for credit, so keep the list in `prototype/src/v6/photos.js` with them, and show it wherever the app uses the photos.

## Screens

### Before signing in

| Screen | Prototype route | Jira | Shows |
|---|---|---|---|
| [Landing page](screens/desktop/01-landing-page.jpg) ([phone](screens/phone/01-landing-page.jpg)) | `#welcome` | KAN-86 | What NutriSolve does |
| [Sign in](screens/desktop/02-sign-in.jpg) ([phone](screens/phone/02-sign-in.jpg)) | `#signin` | KAN-9, 42, 85 | Email or Google |
| [Create an account](screens/desktop/03-create-an-account.jpg) ([phone](screens/phone/03-create-an-account.jpg)) | `#register` | KAN-42, 84 | Patient or dietitian |
| [Confirm your email](screens/desktop/04-confirm-your-email.jpg) ([phone](screens/phone/04-confirm-your-email.jpg)) | `#verify` | KAN-84 | After signing up |
| [About you](screens/desktop/05-about-you.jpg) ([phone](screens/phone/05-about-you.jpg)) | `#about` | KAN-44, 84 | New patient profile |
| [Signed up, no dietitian yet](screens/desktop/06-signed-up-no-dietitian-yet.jpg) ([phone](screens/phone/06-signed-up-no-dietitian-yet.jpg)) | `#unassigned` | KAN-84 | Patient waits for a match |
| [Dietitian request pending](screens/desktop/07-dietitian-request-pending.jpg) ([phone](screens/phone/07-dietitian-request-pending.jpg)) | `#pending` | KAN-84 | No access until approved |
| [Dietitian request rejected](screens/desktop/08-dietitian-request-rejected.jpg) ([phone](screens/phone/08-dietitian-request-rejected.jpg)) | `#rejected` | KAN-84 | Reason and next step |
| [Accept an invite](screens/desktop/09-accept-an-invite.jpg) ([phone](screens/phone/09-accept-an-invite.jpg)) | `#invite-1047` | KAN-106 | Patient sets a password |
| [Link expired](screens/desktop/10-link-expired.jpg) ([phone](screens/phone/10-link-expired.jpg)) | `#expired` | KAN-106 | Invites and resets |
| [Connect Google](screens/desktop/11-connect-google.jpg) ([phone](screens/phone/11-connect-google.jpg)) | `#google` | KAN-85 | Proves the account is yours |
| [Forgot password](screens/desktop/12-forgot-password.jpg) ([phone](screens/phone/12-forgot-password.jpg)) | `#forgot` | KAN-75 | Ask for a reset link |
| [Set a new password](screens/desktop/13-set-a-new-password.jpg) ([phone](screens/phone/13-set-a-new-password.jpg)) | `#reset` | KAN-75 | From the reset link |
| [Change temporary password](screens/desktop/14-change-temporary-password.jpg) ([phone](screens/phone/14-change-temporary-password.jpg)) | `#newpassword` | Built already | First sign-in |

### Dietitian

| Screen | Prototype route | Jira | Shows |
|---|---|---|---|
| [Home](screens/desktop/15-home.jpg) ([phone](screens/phone/15-home.jpg)) | `#home` | KAN-43, 105 | Who needs you, and their plan |
| [Patients](screens/desktop/16-patients.jpg) ([phone](screens/phone/16-patients.jpg)) | `#patients` | KAN-13, 106 | List, search and add |
| [Patient: plan](screens/desktop/17-patient-plan.jpg) ([phone](screens/phone/17-patient-plan.jpg)) | `#patient-1036` | KAN-47, 30, 46 | Targets and the week |
| [Nutrition targets](screens/desktop/18-nutrition-targets.jpg) ([phone](screens/phone/18-nutrition-targets.jpg)) | `#patient-1036-targets` | KAN-25, 26, 27, 46 | Energy, shares, assumptions |
| [Write a plan](screens/desktop/19-write-a-plan.jpg) ([phone](screens/phone/19-write-a-plan.jpg)) | `#patient-1042-write` | KAN-31, 34 | Repeats, budget, what to avoid |
| [Plan can’t be written](screens/desktop/20-plan-cant-be-written.jpg) ([phone](screens/phone/20-plan-cant-be-written.jpg)) | `#patient-1031-conflict` | KAN-33 | Which rules clash, and ways out |
| [Replace a meal](screens/desktop/21-replace-a-meal.jpg) ([phone](screens/phone/21-replace-a-meal.jpg)) | `#patient-1021-meal` | KAN-49, 35, 36, 38 | Portion, ingredients, suggestions |
| [Review and approve](screens/desktop/22-review-and-approve.jpg) ([phone](screens/phone/22-review-and-approve.jpg)) | `#patient-1036-approve` | KAN-50, 32 | Checks, note, approval |
| [Patient: food and conditions](screens/desktop/23-patient-food-and-conditions.jpg) ([phone](screens/phone/23-patient-food-and-conditions.jpg)) | `#patient-1031-food` | KAN-14, 15, 28, 45 | Rules, likes, budget |
| [Patient: diary and progress](screens/desktop/24-patient-diary-and-progress.jpg) ([phone](screens/phone/24-patient-diary-and-progress.jpg)) | `#patient-1033-diary` | KAN-52, 53 | What the patient logged |
| [Patient: saved plans](screens/desktop/25-patient-saved-plans.jpg) ([phone](screens/phone/25-patient-saved-plans.jpg)) | `#patient-1033-history` | KAN-20 | Versions, view, reuse |
| [Import a health record](screens/desktop/26-import-a-health-record.jpg) ([phone](screens/phone/26-import-a-health-record.jpg)) | `#import-1045` | KAN-19 | Match, compare, choose |
| [Meal plans](screens/desktop/27-meal-plans.jpg) ([phone](screens/phone/27-meal-plans.jpg)) | `#plans` | KAN-105, 47 | Every plan by status |
| [Recipes](screens/desktop/28-recipes.jpg) ([phone](screens/phone/28-recipes.jpg)) | `#recipes` | KAN-48, 29 | Search and filter |
| [Nutrition questions](screens/desktop/29-nutrition-questions.jpg) ([phone](screens/phone/29-nutrition-questions.jpg)) | `#ask` | KAN-39 | Answers with sources |
| [Plan as PDF](screens/desktop/30-plan-as-pdf.jpg) ([phone](screens/phone/30-plan-as-pdf.jpg)) | `#doc-plan-1033` | KAN-23 | Print or save |
| [Account and clinic](screens/desktop/31-account-and-clinic.jpg) ([phone](screens/phone/31-account-and-clinic.jpg)) | `#account` | KAN-12 | Profile, clinic, password |

### Patient

| Screen | Prototype route | Jira | Shows |
|---|---|---|---|
| [My plan](screens/desktop/32-my-plan.jpg) ([phone](screens/phone/32-my-plan.jpg)) | `#me` | KAN-51 | The approved week |
| [Food diary](screens/desktop/33-food-diary.jpg) ([phone](screens/phone/33-food-diary.jpg)) | `#me-diary` | KAN-52 | Log meals and servings |
| [Progress](screens/desktop/34-progress.jpg) ([phone](screens/phone/34-progress.jpg)) | `#me-progress` | KAN-53 | Energy and weight charts |
| [Grocery list](screens/desktop/35-grocery-list.jpg) ([phone](screens/phone/35-grocery-list.jpg)) | `#me-grocery` | KAN-24, 54 | Added up from the plan |
| [Documents](screens/desktop/36-documents.jpg) ([phone](screens/phone/36-documents.jpg)) | `#me-docs` | KAN-54, 23 | Plan, list and targets |
| [Ask a question](screens/desktop/37-ask-a-question.jpg) ([phone](screens/phone/37-ask-a-question.jpg)) | `#me-ask` | KAN-39 | Answers with sources |
| [My profile](screens/desktop/38-my-profile.jpg) ([phone](screens/phone/38-my-profile.jpg)) | `#me-profile` | KAN-44, 45, 83 | Goal, allergies, food likes |
| [Plan not ready](screens/desktop/39-plan-not-ready.jpg) ([phone](screens/phone/39-plan-not-ready.jpg)) | `#me` | KAN-50 | Before approval |
| [Password and sign-in](screens/desktop/40-password-and-sign-in.jpg) ([phone](screens/phone/40-password-and-sign-in.jpg)) | `#me-account` | KAN-85 | Change password |

### Administrator

| Screen | Prototype route | Jira | Shows |
|---|---|---|---|
| [Overview](screens/desktop/41-overview.jpg) ([phone](screens/phone/41-overview.jpg)) | `#admin` | KAN-55 | What is waiting |
| [People](screens/desktop/42-people.jpg) ([phone](screens/phone/42-people.jpg)) | `#people` | KAN-11 | Edit, assign, deactivate |
| [Dietitian requests](screens/desktop/43-dietitian-requests.jpg) ([phone](screens/phone/43-dietitian-requests.jpg)) | `#people-requests` | KAN-84 | Approve or reject |
| [Recipes](screens/desktop/44-recipes.jpg) ([phone](screens/phone/44-recipes.jpg)) | `#manage` | KAN-22, 16 | Create, edit, approve |
| [Food data](screens/desktop/45-food-data.jpg) ([phone](screens/phone/45-food-data.jpg)) | `#fooddata` | KAN-17 | CSV import with checks |
| [Activity](screens/desktop/46-activity.jpg) ([phone](screens/phone/46-activity.jpg)) | `#activity` | KAN-21 | Who changed what |
| [Password and sign-in](screens/desktop/47-password-and-sign-in.jpg) ([phone](screens/phone/47-password-and-sign-in.jpg)) | `#admin-account` | KAN-85 | Change password |

### When something goes wrong

| Screen | Prototype route | Jira | Shows |
|---|---|---|---|
| [Loading](screens/desktop/48-loading.jpg) ([phone](screens/phone/48-loading.jpg)) | `#state-loading` | KAN-87 | Placeholder rows |
| [Couldn’t load](screens/desktop/49-couldnt-load.jpg) ([phone](screens/phone/49-couldnt-load.jpg)) | `#state-error` | KAN-87, 76 | Try again |
| [Nothing here yet](screens/desktop/50-nothing-here-yet.jpg) ([phone](screens/phone/50-nothing-here-yet.jpg)) | `#state-empty` | KAN-87 | First patient |
| [Offline](screens/desktop/51-offline.jpg) ([phone](screens/phone/51-offline.jpg)) | `#state-offline` | KAN-76 | Reading only |
| [Signed out](screens/desktop/52-signed-out.jpg) ([phone](screens/phone/52-signed-out.jpg)) | `#session` | KAN-75 | After time away |
| [No permission](screens/desktop/53-no-permission.jpg) ([phone](screens/phone/53-no-permission.jpg)) | `#noaccess` | KAN-10 | Wrong role |
| [Page not found](screens/desktop/54-page-not-found.jpg) ([phone](screens/phone/54-page-not-found.jpg)) | `#missing` | KAN-41 | Unknown address |
