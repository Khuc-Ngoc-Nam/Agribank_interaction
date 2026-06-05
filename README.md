# Agribank Loan Interaction Simulation (Production Loan for Household Businesses)

## Quick Start / How to Run

Follow these commands to clone, prepare, and run the project locally.

```powershell
git clone https://github.com/Khuc-Ngoc-Nam/Agribank_interaction.git
cd Agribank_interaction
python -m pip install pyngrok
python .\backend\seed.py
python .\backend\prepare_demo_users.py
python .\backend\app.py --host 127.0.0.1 --port 8000
```

Open the local UI:

```text
http://127.0.0.1:8000/
```

Optional Ngrok demo tunnel:

```powershell
$env:NGROK_AUTHTOKEN="YOUR_NGROK_AUTHTOKEN"
python .\start_demo.py
```

The script prints a public Ngrok URL for live testing. Keep that terminal open while presenting.

Demo account password:

```text
247195
```

## Detailed Workflow

This application simulates a full production-loan interaction between bank staff and household-business customers. The interface is role-based: staff users see operational forms and task controls, while customers see formal letters, reminders, and timeline updates.

### 1. Customer Information Initiation

Bank staff starts the workflow by submitting a customer profile for a production loan. The form captures identity, demographics, address, occupation, income, loan purpose, and CIC credit history.

After submission, the backend stores the loan profile in SQLite and creates timestamped timeline notifications for both the staff member and the target customer.

### 2. Appraisal Appointment Scheduling & Confirmation

Staff schedules an appraisal appointment for a saved customer profile. The appointment form includes the appraisal date and a grouped checklist of required documents:

- Legal Documents
- Income Proof
- Loan Purpose
- Collateral

The customer receives a formal appointment letter showing the scheduled date, address, and only the documents selected by staff. The customer can confirm the appointment from the dashboard.

Reminder logic is included: after confirmation, the customer dashboard displays a gentle reminder banner until the appraisal date passes.

### 3. Appraisal Completion

Once the customer confirms the appraisal appointment, staff can mark the appraisal as complete through a protected confirmation modal.

The system records the completion and creates separate timeline messages for staff and customer. The customer sees a simple status update, while the staff timeline includes the customer name for operational clarity.

### 4. Document Completion

After appraisal, staff reviews whether the customer has provided the required documents. The UI dynamically displays only the documents selected in the appraisal stage and groups them into the same categories used earlier.

The system branches automatically:

- If documents are missing, staff and customer timelines are updated, and the customer receives a formal supplement-request letter listing only the missing documents.
- After the customer confirms the supplement request, staff sees only the missing documents in a follow-up checklist.
- If all documents are complete, the customer receives completion and automated review timeline messages.

The customer completion timeline uses the message:

```text
Your document is complete.
```

### 5. Loan Decision

Staff makes the final decision through a branching form:

- Approval
- Rejection

For rejection, staff must provide a reason and proposed solution. The customer receives a formal rejection letter and timeline notification.

For approval, staff sets a disbursement appointment date. The customer receives a formal loan disbursement confirmation letter, including expected disbursement time, receiving method, and a confirmation deadline not exceeding 30 days from approval.

After the customer confirms disbursement, the dashboard displays a reminder banner until the disbursement date or until staff marks the loan as disbursed.

### 6. Disbursement Confirmation

After customer disbursement confirmation, staff sees a prominent `Disbursed` button for eligible approved loans. A safety modal asks staff to confirm that the loan was successfully disbursed.

When confirmed, the system records the disbursement, updates staff and customer timelines, and removes the customer reminder banner.

## Standout Ideas & Technical Features

- Dynamic role-based UI rendering for staff and customer workflows.
- Timeline-first interaction model that makes every state transition visible.
- Separate timeline outputs for staff and customer, with staff messages including customer names for clarity.
- Formal customer letters generated from backend state for appointment, missing documents, approval, rejection, and disbursement.
- Branching business logic for document completion and loan decisions.
- Simulated daily reminder banners for appointment and disbursement deadlines.
- SQLite-backed persistence with safe incremental migrations.
- No heavyweight framework dependencies for the core app server.
- Vanilla HTML, CSS, and JavaScript frontend for easy inspection and demo portability.
- Dynamic login dropdown populated from the database through `/api/users`.
- Optional Ngrok support through `pyngrok` for public live demos.

## Customer Experience (UX) Optimization

The system turns a complex banking process into a transparent, guided experience. Customers can track their loan status from initiation through disbursement without needing to interpret internal banking steps.

Key UX improvements include:

- Clear status tracking through a vertical timeline.
- Formal, respectful letters for important milestones.
- Document supplement requests that list only missing items.
- Reminder banners for confirmed appointments and disbursement schedules.
- Confirmation actions that reduce uncertainty for both customers and staff.
- Clean role-specific screens that avoid exposing staff-only controls to customers.

For bank staff, the workflow reduces manual follow-up by organizing each customer state into actionable forms and buttons. For customers, the process feels predictable, transparent, and easier to complete.

## Architecture

Backend:

- Python standard library HTTP server
- SQLite database
- Incremental migration logic in `backend/db.py`
- JSON API endpoints served from `backend/app.py`

Frontend:

- HTML
- CSS
- Vanilla JavaScript
- Agribank-inspired red, white, and clean card-based styling

Demo utilities:

- `backend/seed.py` initializes base data
- `backend/prepare_demo_users.py` prepares live-demo accounts
- `start_demo.py` starts the backend and opens an Ngrok tunnel

## Main Local Files

```text
backend/app.py
backend/db.py
backend/schema.sql
backend/seed.py
backend/prepare_demo_users.py
frontend/index.html
frontend/styles.css
frontend/app.js
start_demo.py
```

## Notes

This project is designed for simulation and demonstration. It is not a production banking system and does not implement real authentication, encryption-at-rest, audit controls, or integration with actual banking infrastructure.
