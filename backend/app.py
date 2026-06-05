import argparse
from datetime import datetime, timedelta
import hashlib
import json
import mimetypes
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from db import get_connection, init_db


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
FRONTEND_DIR = ROOT_DIR / "frontend"


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def format_notification_message(created_at):
    return (
        f"[{created_at.strftime('%A')}, {created_at.day} "
        f"{created_at.strftime('%B')} {created_at.year}]: "
        "Customer information updated."
    )


DEFAULT_APPRAISAL_TIME = "09:00"
REQUIRED_DOCUMENT_GROUPS = {
    "Legal Documents": [
        "ID/Passport",
        "Family register",
        "Marriage certificate",
    ],
    "Income Proof": [
        "Labor contract",
        "3-6 months income statement",
        "Business license/tax reports",
    ],
    "Loan Purpose": [
        "Business plan",
    ],
    "Collateral": [
        "Land use right certificate",
        "Asset ownership certificate",
    ],
}
ALLOWED_REQUIRED_DOCUMENTS = {
    document
    for documents in REQUIRED_DOCUMENT_GROUPS.values()
    for document in documents
}


def format_timeline_message(created_at, event_text):
    return (
        f"[{created_at.strftime('%A')}, {created_at.day} "
        f"{created_at.strftime('%B')} {created_at.year}]: "
        f"{event_text}"
    )


def format_automated_message(created_at, event_text):
    return (
        f"[{created_at.strftime('%A')}, {created_at.day} "
        f"{created_at.strftime('%B')} {created_at.year}] - "
        f"Automated Message: {event_text}"
    )


def read_document_list(value):
    try:
        documents = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return []
    return [str(document) for document in documents if str(document).strip()]


def ordered_document_subset(source_documents, selected_documents):
    selected = {str(document).strip() for document in selected_documents}
    return [document for document in source_documents if document in selected]


def row_to_dict(row):
    return dict(row) if row is not None else None


class AgribankHandler(BaseHTTPRequestHandler):
    server_version = "AgribankInteraction/1.0"

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_common_headers("application/json")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/health":
            self._send_json(200, {"status": "ok", "message": "Backend is running."})
            return

        if parsed.path == "/api/users":
            self._handle_users()
            return

        if parsed.path == "/api/customers":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            self._handle_customers()
            return

        if parsed.path == "/api/timeline":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            self._handle_timeline(user, parse_qs(parsed.query))
            return

        if parsed.path == "/api/loan-profiles":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "staff":
                self._send_json(403, {"error": "Only bank staff can view loan profiles."})
                return
            self._handle_staff_loan_profiles(user)
            return

        if parsed.path == "/api/appraisal-appointment":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            self._handle_current_appraisal(user)
            return

        if parsed.path == "/api/document-completion":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            self._handle_document_completion_state(user)
            return

        if parsed.path == "/api/loan-decision":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            self._handle_loan_decision_state(user)
            return

        if parsed.path == "/api/disbursement":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "staff":
                self._send_json(403, {"error": "Only bank staff can view disbursement tasks."})
                return
            self._handle_disbursement_tasks(user)
            return

        self._serve_static(parsed.path)

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/login":
            self._handle_login()
            return

        if parsed.path == "/api/loan-applications":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "staff":
                self._send_json(403, {"error": "Only bank staff can submit profiles."})
                return
            self._handle_loan_application(user)
            return

        if parsed.path == "/api/appraisal-appointments":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "staff":
                self._send_json(403, {"error": "Only bank staff can schedule appraisals."})
                return
            self._handle_appraisal_schedule(user)
            return

        if parsed.path == "/api/appraisal-appointments/confirm":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "customer":
                self._send_json(403, {"error": "Only customers can confirm appointments."})
                return
            self._handle_appraisal_confirmation(user)
            return

        if parsed.path == "/api/appraisal-appointments/complete":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "staff":
                self._send_json(403, {"error": "Only bank staff can complete appraisals."})
                return
            self._handle_appraisal_completion(user)
            return

        if parsed.path == "/api/document-completion":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "staff":
                self._send_json(403, {"error": "Only bank staff can submit document checks."})
                return
            self._handle_document_completion_submit(user)
            return

        if parsed.path == "/api/document-completion/confirm":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "customer":
                self._send_json(403, {"error": "Only customers can confirm document supplements."})
                return
            self._handle_document_supplement_confirmation(user)
            return

        if parsed.path == "/api/loan-decision":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "staff":
                self._send_json(403, {"error": "Only bank staff can submit loan decisions."})
                return
            self._handle_loan_decision_submit(user)
            return

        if parsed.path == "/api/loan-decision/confirm-disbursement":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "customer":
                self._send_json(403, {"error": "Only customers can confirm disbursement."})
                return
            self._handle_disbursement_confirmation(user)
            return

        if parsed.path == "/api/disbursement":
            user = self._authenticated_user()
            if not user:
                self._send_json(401, {"error": "Authentication is required."})
                return
            if user["role"] != "staff":
                self._send_json(403, {"error": "Only bank staff can mark loans as disbursed."})
                return
            self._handle_loan_disbursement(user)
            return

        self._send_json(404, {"error": "Endpoint not found."})

    def _handle_login(self):
        payload = self._read_json()
        if payload is None:
            return

        username = str(payload.get("username", "")).strip()
        password = str(payload.get("password", ""))

        if not username or not password:
            self._send_json(400, {"error": "Username and password are required."})
            return

        with get_connection() as connection:
            user = connection.execute(
                """
                SELECT id, username, role, display_name
                FROM users
                WHERE username = ? AND password_hash = ?
                """,
                (username, hash_password(password)),
            ).fetchone()

        if not user:
            self._send_json(401, {"error": "Invalid username or password."})
            return

        self._send_json(
            200,
            {
                "message": "Login successful.",
                "user": row_to_dict(user),
            },
        )

    def _handle_users(self):
        with get_connection() as connection:
            users = connection.execute(
                """
                SELECT username, role
                FROM users
                ORDER BY
                    CASE role WHEN 'staff' THEN 0 ELSE 1 END,
                    username
                """
            ).fetchall()

        self._send_json(
            200,
            {"users": [row_to_dict(row) for row in users]},
        )

    def _handle_customers(self):
        with get_connection() as connection:
            customers = connection.execute(
                """
                SELECT id, username, display_name
                FROM users
                WHERE role = 'customer'
                ORDER BY id
                """
            ).fetchall()

        self._send_json(200, {"customers": [row_to_dict(row) for row in customers]})

    def _handle_staff_loan_profiles(self, staff_user):
        with get_connection() as connection:
            profiles = connection.execute(
                """
                SELECT
                    lp.id,
                    lp.customer_id,
                    lp.name,
                    lp.address,
                    lp.created_at,
                    customer.username AS customer_username,
                    customer.display_name AS customer_display_name,
                    appointment.id AS appointment_id,
                    appointment.appraisal_date,
                    appointment.status AS appointment_status,
                    appointment.completed_at
                FROM loan_profiles lp
                JOIN users customer ON customer.id = lp.customer_id
                LEFT JOIN appraisal_appointments appointment
                    ON appointment.loan_profile_id = lp.id
                WHERE lp.staff_id = ?
                ORDER BY lp.created_at DESC, lp.id DESC
                """,
                (staff_user["id"],),
            ).fetchall()

        self._send_json(
            200,
            {"profiles": [row_to_dict(row) for row in profiles]},
        )

    def _handle_current_appraisal(self, user):
        if user["role"] != "customer":
            self._send_json(403, {"error": "Only customers can view appointment letters."})
            return

        with get_connection() as connection:
            appointment = connection.execute(
                """
                SELECT
                    appointment.id,
                    appointment.loan_profile_id,
                    appointment.staff_id,
                    appointment.customer_id,
                    appointment.appraisal_date,
                    appointment.appraisal_time,
                    appointment.required_documents,
                    appointment.status,
                    appointment.confirmed_at,
                    appointment.completed_at,
                    appointment.created_at,
                    appointment.updated_at,
                    lp.name AS customer_name,
                    lp.address,
                    staff.username AS staff_username
                FROM appraisal_appointments appointment
                JOIN loan_profiles lp ON lp.id = appointment.loan_profile_id
                JOIN users staff ON staff.id = appointment.staff_id
                WHERE appointment.customer_id = ?
                ORDER BY appointment.updated_at DESC, appointment.id DESC
                LIMIT 1
                """,
                (user["id"],),
            ).fetchone()

        self._send_json(
            200,
            {"appointment": self._serialize_appointment(appointment)},
        )

    def _handle_document_completion_state(self, user):
        if user["role"] == "staff":
            self._handle_staff_document_tasks(user)
            return
        self._handle_customer_document_request(user)

    def _handle_staff_document_tasks(self, staff_user):
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    appointment.id AS appointment_id,
                    appointment.loan_profile_id,
                    appointment.staff_id,
                    appointment.customer_id,
                    appointment.required_documents AS appointment_required_documents,
                    lp.name AS customer_name,
                    lp.address,
                    customer.username AS customer_username,
                    completion.id AS document_completion_id,
                    completion.required_documents AS completion_required_documents,
                    completion.provided_documents,
                    completion.missing_documents,
                    completion.status AS document_status,
                    completion.customer_confirmed_at,
                    completion.completed_at AS document_completed_at
                FROM appraisal_appointments appointment
                JOIN loan_profiles lp ON lp.id = appointment.loan_profile_id
                JOIN users customer ON customer.id = appointment.customer_id
                LEFT JOIN document_completions completion
                    ON completion.appointment_id = appointment.id
                WHERE appointment.staff_id = ?
                    AND appointment.completed_at IS NOT NULL
                    AND (completion.id IS NULL OR completion.status != 'complete')
                ORDER BY appointment.updated_at DESC, appointment.id DESC
                """,
                (staff_user["id"],),
            ).fetchall()

        tasks = [self._serialize_document_task(row) for row in rows]
        self._send_json(200, {"tasks": tasks})

    def _handle_customer_document_request(self, customer_user):
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT
                    completion.id,
                    completion.appointment_id,
                    completion.loan_profile_id,
                    completion.missing_documents,
                    completion.updated_at,
                    lp.name AS customer_name
                FROM document_completions completion
                JOIN loan_profiles lp ON lp.id = completion.loan_profile_id
                WHERE completion.customer_id = ?
                    AND completion.status = 'pending_supplement'
                    AND completion.customer_confirmed_at IS NULL
                ORDER BY completion.updated_at DESC, completion.id DESC
                LIMIT 1
                """,
                (customer_user["id"],),
            ).fetchone()

        self._send_json(
            200,
            {"document_request": self._serialize_document_request(row)},
        )

    def _handle_loan_decision_state(self, user):
        if user["role"] == "staff":
            self._handle_staff_decision_tasks(user)
            return
        self._handle_customer_loan_decision(user)

    def _handle_staff_decision_tasks(self, staff_user):
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    completion.id AS document_completion_id,
                    completion.loan_profile_id,
                    completion.staff_id,
                    completion.customer_id,
                    completion.completed_at AS documents_completed_at,
                    lp.name AS customer_name,
                    customer.username AS customer_username
                FROM document_completions completion
                JOIN loan_profiles lp ON lp.id = completion.loan_profile_id
                JOIN users customer ON customer.id = completion.customer_id
                LEFT JOIN loan_decisions decision
                    ON decision.document_completion_id = completion.id
                WHERE completion.staff_id = ?
                    AND completion.status = 'complete'
                    AND completion.completed_at IS NOT NULL
                    AND decision.id IS NULL
                ORDER BY completion.completed_at DESC, completion.id DESC
                """,
                (staff_user["id"],),
            ).fetchall()

        self._send_json(
            200,
            {"tasks": [self._serialize_decision_task(row) for row in rows]},
        )

    def _handle_customer_loan_decision(self, customer_user):
        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT
                    decision.id,
                    decision.document_completion_id,
                    decision.loan_profile_id,
                    decision.staff_id,
                    decision.customer_id,
                    decision.decision,
                    decision.rejection_reason,
                    decision.proposed_solution,
                    decision.disbursement_date,
                    decision.receiving_method,
                    decision.confirmation_deadline,
                    decision.customer_confirmed_at,
                    decision.disbursed_at,
                    decision.created_at,
                    decision.updated_at,
                    lp.name AS customer_name
                FROM loan_decisions decision
                JOIN loan_profiles lp ON lp.id = decision.loan_profile_id
                WHERE decision.customer_id = ?
                ORDER BY decision.updated_at DESC, decision.id DESC
                LIMIT 1
                """,
                (customer_user["id"],),
            ).fetchone()

        self._send_json(
            200,
            {"decision": self._serialize_loan_decision(row)},
        )

    def _handle_disbursement_tasks(self, staff_user):
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    decision.id,
                    decision.loan_profile_id,
                    decision.staff_id,
                    decision.customer_id,
                    decision.disbursement_date,
                    decision.customer_confirmed_at,
                    decision.disbursed_at,
                    lp.name AS customer_name,
                    customer.username AS customer_username
                FROM loan_decisions decision
                JOIN loan_profiles lp ON lp.id = decision.loan_profile_id
                JOIN users customer ON customer.id = decision.customer_id
                WHERE decision.staff_id = ?
                    AND decision.decision = 'approval'
                    AND decision.customer_confirmed_at IS NOT NULL
                    AND decision.disbursed_at IS NULL
                ORDER BY decision.customer_confirmed_at DESC, decision.id DESC
                """,
                (staff_user["id"],),
            ).fetchall()

        self._send_json(
            200,
            {"tasks": [self._serialize_disbursement_task(row) for row in rows]},
        )

    def _handle_timeline(self, user, query):
        limit = 50
        if "limit" in query:
            try:
                limit = max(1, min(100, int(query["limit"][0])))
            except (TypeError, ValueError):
                self._send_json(400, {"error": "Timeline limit must be a number."})
                return

        with get_connection() as connection:
            notifications = connection.execute(
                """
                SELECT
                    n.id,
                    n.message,
                    n.created_at,
                    n.loan_profile_id,
                    actor.username AS actor_username,
                    lp.name AS customer_name,
                    appointment.id AS appointment_id,
                    appointment.status AS appointment_status,
                    appointment.completed_at AS appraisal_completed_at
                FROM notifications n
                JOIN users actor ON actor.id = n.actor_user_id
                LEFT JOIN loan_profiles lp ON lp.id = n.loan_profile_id
                LEFT JOIN appraisal_appointments appointment
                    ON appointment.loan_profile_id = n.loan_profile_id
                WHERE n.recipient_user_id = ?
                ORDER BY n.created_at DESC, n.id DESC
                LIMIT ?
                """,
                (user["id"], limit),
            ).fetchall()

        self._send_json(
            200,
            {
                "notifications": [
                    self._serialize_notification(row, user)
                    for row in notifications
                ]
            },
        )

    def _serialize_notification(self, notification, user):
        data = row_to_dict(notification)
        data["can_complete_appraisal"] = False

        if user["role"] == "staff" and data.get("customer_name"):
            data["message"] = self._staff_timeline_message(
                data["message"],
                data["customer_name"],
            )
            data["can_complete_appraisal"] = (
                data.get("appointment_id") is not None
                and data.get("appraisal_completed_at") is None
                and "confirmed appraisal time" in data["message"].lower()
            )

        return data

    def _staff_timeline_message(self, message, customer_name):
        if customer_name in message:
            return message

        replacements = {
            "]: Customer information updated.": f"]: Customer information updated for {customer_name}.",
            "]: Notified customer of appraisal time, address, and required documents.": (
                f"]: Notified {customer_name} of appraisal time, address, and required documents."
            ),
            "]: Confirmed appraisal time.": f"]: {customer_name} confirmed appraisal time.",
            "]: Appraised.": f"]: Appraised customer {customer_name}'s profile.",
            "]: Updated profile. Missing documents:": (
                f"]: Updated {customer_name}'s profile. Missing documents:"
            ),
            "]: Customer's loan is not eligible for approval.": (
                f"]: {customer_name}'s loan is not eligible for approval."
            ),
            "]: Notified customer of disbursement time": (
                f"]: Notified {customer_name} of disbursement time"
            ),
            "]: The loan has been disbursed": "]: The loan has been disbursed",
        }

        for old_text, new_text in replacements.items():
            if old_text in message:
                return message.replace(old_text, new_text, 1)

        return f"{message} Customer: {customer_name}."

    def _handle_loan_application(self, staff_user):
        payload = self._read_json()
        if payload is None:
            return

        required_fields = [
            "customer_id",
            "name",
            "age",
            "gender",
            "address",
            "marital_status",
            "occupation",
            "income",
            "loan_purpose",
            "cic_credit_history",
        ]
        missing = [field for field in required_fields if field not in payload]
        if missing:
            self._send_json(
                400,
                {"error": "Missing required fields: " + ", ".join(missing)},
            )
            return

        try:
            customer_id = int(payload["customer_id"])
            age = int(payload["age"])
            income = float(payload["income"])
        except (TypeError, ValueError):
            self._send_json(
                400,
                {"error": "customer_id and age must be integers, income must be numeric."},
            )
            return

        if age <= 0:
            self._send_json(400, {"error": "Age must be greater than zero."})
            return

        if income < 0:
            self._send_json(400, {"error": "Income cannot be negative."})
            return

        text_fields = {
            field: str(payload[field]).strip()
            for field in required_fields
            if field not in {"customer_id", "age", "income"}
        }
        empty_fields = [field for field, value in text_fields.items() if not value]
        if empty_fields:
            self._send_json(
                400,
                {"error": "Empty required fields: " + ", ".join(empty_fields)},
            )
            return

        now = datetime.now()
        created_at = now.isoformat(timespec="seconds")
        notification_message = format_notification_message(now)

        with get_connection() as connection:
            customer = connection.execute(
                "SELECT id FROM users WHERE id = ? AND role = 'customer'",
                (customer_id,),
            ).fetchone()
            if not customer:
                self._send_json(400, {"error": "Target customer account was not found."})
                return

            cursor = connection.execute(
                """
                INSERT INTO loan_profiles (
                    staff_id,
                    customer_id,
                    name,
                    age,
                    gender,
                    address,
                    marital_status,
                    occupation,
                    income,
                    loan_purpose,
                    cic_credit_history,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    staff_user["id"],
                    customer_id,
                    text_fields["name"],
                    age,
                    text_fields["gender"],
                    text_fields["address"],
                    text_fields["marital_status"],
                    text_fields["occupation"],
                    income,
                    text_fields["loan_purpose"],
                    text_fields["cic_credit_history"],
                    created_at,
                ),
            )
            profile_id = cursor.lastrowid

            for recipient_id in (staff_user["id"], customer_id):
                connection.execute(
                    """
                    INSERT INTO notifications (
                        recipient_user_id,
                        actor_user_id,
                        loan_profile_id,
                        message,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        recipient_id,
                        staff_user["id"],
                        profile_id,
                        notification_message,
                        created_at,
                    ),
                )

        self._send_json(
            201,
            {
                "message": "Customer profile saved.",
                "profile_id": profile_id,
                "notification_text": notification_message,
                "notifications_created": 2,
            },
        )

    def _handle_appraisal_schedule(self, staff_user):
        payload = self._read_json()
        if payload is None:
            return

        try:
            loan_profile_id = int(payload.get("loan_profile_id"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "loan_profile_id must be an integer."})
            return

        appraisal_date = str(payload.get("appraisal_date", "")).strip()
        try:
            datetime.strptime(appraisal_date, "%Y-%m-%d")
        except ValueError:
            self._send_json(400, {"error": "appraisal_date must use YYYY-MM-DD format."})
            return

        raw_documents = payload.get("required_documents")
        if not isinstance(raw_documents, list) or not raw_documents:
            self._send_json(400, {"error": "At least one required document must be selected."})
            return

        requested_documents = {str(document).strip() for document in raw_documents}
        unknown_documents = requested_documents - ALLOWED_REQUIRED_DOCUMENTS
        if unknown_documents:
            self._send_json(
                400,
                {"error": "Unknown required documents: " + ", ".join(sorted(unknown_documents))},
            )
            return

        selected_documents = [
            document
            for documents in REQUIRED_DOCUMENT_GROUPS.values()
            for document in documents
            if document in requested_documents
        ]

        now = datetime.now()
        event_time = now.isoformat(timespec="seconds")
        notification_message = format_timeline_message(
            now,
            "Notified customer of appraisal time, address, and required documents.",
        )

        with get_connection() as connection:
            profile = connection.execute(
                """
                SELECT id, customer_id
                FROM loan_profiles
                WHERE id = ? AND staff_id = ?
                """,
                (loan_profile_id, staff_user["id"]),
            ).fetchone()
            if not profile:
                self._send_json(404, {"error": "Loan profile was not found for this staff account."})
                return

            connection.execute(
                """
                INSERT INTO appraisal_appointments (
                    loan_profile_id,
                    staff_id,
                    customer_id,
                    appraisal_date,
                    appraisal_time,
                    required_documents,
                    status,
                    confirmed_at,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'scheduled', NULL, ?, ?)
                ON CONFLICT(loan_profile_id) DO UPDATE SET
                    staff_id = excluded.staff_id,
                    customer_id = excluded.customer_id,
                    appraisal_date = excluded.appraisal_date,
                    appraisal_time = excluded.appraisal_time,
                    required_documents = excluded.required_documents,
                    status = 'scheduled',
                    confirmed_at = NULL,
                    completed_at = NULL,
                    updated_at = excluded.updated_at
                """,
                (
                    loan_profile_id,
                    staff_user["id"],
                    profile["customer_id"],
                    appraisal_date,
                    DEFAULT_APPRAISAL_TIME,
                    json.dumps(selected_documents),
                    event_time,
                    event_time,
                ),
            )
            appointment = self._fetch_appointment_by_profile(connection, loan_profile_id)

            connection.execute(
                """
                INSERT INTO notifications (
                    recipient_user_id,
                    actor_user_id,
                    loan_profile_id,
                    message,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    staff_user["id"],
                    staff_user["id"],
                    loan_profile_id,
                    notification_message,
                    event_time,
                ),
            )

        self._send_json(
            201,
            {
                "message": "Appraisal appointment saved.",
                "notification_text": notification_message,
                "appointment": self._serialize_appointment(appointment),
            },
        )

    def _handle_appraisal_confirmation(self, customer_user):
        payload = self._read_json()
        if payload is None:
            return

        try:
            appointment_id = int(payload.get("appointment_id"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "appointment_id must be an integer."})
            return

        now = datetime.now()
        event_time = now.isoformat(timespec="seconds")

        with get_connection() as connection:
            appointment = self._fetch_appointment_by_id(
                connection,
                appointment_id,
                customer_user["id"],
            )
            if not appointment:
                self._send_json(404, {"error": "Appointment was not found for this customer account."})
                return

            if appointment["status"] == "confirmed":
                self._send_json(
                    200,
                    {
                        "message": "Appointment is already confirmed.",
                        "appointment": self._serialize_appointment(appointment),
                    },
                )
                return

            connection.execute(
                """
                UPDATE appraisal_appointments
                SET status = 'confirmed',
                    confirmed_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (event_time, event_time, appointment_id),
            )

            notification_message = format_timeline_message(
                now,
                (
                    "Confirmed appraisal time. "
                    f"Time: {appointment['appraisal_time']}, Address: {appointment['address']}."
                ),
            )
            for recipient_id in (appointment["staff_id"], appointment["customer_id"]):
                connection.execute(
                    """
                    INSERT INTO notifications (
                        recipient_user_id,
                        actor_user_id,
                        loan_profile_id,
                        message,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        recipient_id,
                        customer_user["id"],
                        appointment["loan_profile_id"],
                        notification_message,
                        event_time,
                    ),
                )

            updated_appointment = self._fetch_appointment_by_id(
                connection,
                appointment_id,
                customer_user["id"],
            )

        self._send_json(
            200,
            {
                "message": "Appointment confirmed.",
                "notification_text": notification_message,
                "appointment": self._serialize_appointment(updated_appointment),
            },
        )

    def _handle_appraisal_completion(self, staff_user):
        payload = self._read_json()
        if payload is None:
            return

        try:
            appointment_id = int(payload.get("appointment_id"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "appointment_id must be an integer."})
            return

        now = datetime.now()
        event_time = now.isoformat(timespec="seconds")

        with get_connection() as connection:
            appointment = self._fetch_appointment_for_staff(
                connection,
                appointment_id,
                staff_user["id"],
            )
            if not appointment:
                self._send_json(404, {"error": "Appointment was not found for this staff account."})
                return

            if appointment["status"] != "confirmed":
                self._send_json(400, {"error": "Only confirmed appointments can be completed."})
                return

            if appointment["completed_at"]:
                self._send_json(
                    200,
                    {
                        "message": "Appraisal is already completed.",
                        "appointment": self._serialize_appointment(appointment),
                    },
                )
                return

            connection.execute(
                """
                UPDATE appraisal_appointments
                SET completed_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (event_time, event_time, appointment_id),
            )

            staff_message = format_timeline_message(
                now,
                f"Appraised customer {appointment['customer_name']}'s profile.",
            )
            customer_message = format_timeline_message(now, "Appraised.")

            notifications = [
                (appointment["staff_id"], staff_message),
                (appointment["customer_id"], customer_message),
            ]
            for recipient_id, message in notifications:
                connection.execute(
                    """
                    INSERT INTO notifications (
                        recipient_user_id,
                        actor_user_id,
                        loan_profile_id,
                        message,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        recipient_id,
                        staff_user["id"],
                        appointment["loan_profile_id"],
                        message,
                        event_time,
                    ),
                )

            updated_appointment = self._fetch_appointment_for_staff(
                connection,
                appointment_id,
                staff_user["id"],
            )

        self._send_json(
            200,
            {
                "message": "Appraisal completed.",
                "notification_text": staff_message,
                "appointment": self._serialize_appointment(updated_appointment),
            },
        )

    def _handle_document_completion_submit(self, staff_user):
        payload = self._read_json()
        if payload is None:
            return

        try:
            appointment_id = int(payload.get("appointment_id"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "appointment_id must be an integer."})
            return

        provided_documents = payload.get("provided_documents")
        if not isinstance(provided_documents, list):
            self._send_json(400, {"error": "provided_documents must be a list."})
            return

        now = datetime.now()
        event_time = now.isoformat(timespec="seconds")

        with get_connection() as connection:
            task = self._fetch_document_task_for_staff(
                connection,
                appointment_id,
                staff_user["id"],
            )
            if not task:
                self._send_json(404, {"error": "Document task was not found for this staff account."})
                return

            if task["document_status"] == "complete":
                self._send_json(200, {"message": "Documents are already complete."})
                return

            if task["document_completion_id"] and not task["customer_confirmed_at"]:
                self._send_json(
                    400,
                    {"error": "Customer confirmation is required before the follow-up document check."},
                )
                return

            original_required = read_document_list(task["appointment_required_documents"])
            current_required = (
                read_document_list(task["missing_documents"])
                if task["document_completion_id"]
                else original_required
            )
            provided_current = ordered_document_subset(current_required, provided_documents)
            submitted_unknown = {
                str(document).strip()
                for document in provided_documents
                if str(document).strip()
            } - set(current_required)
            if submitted_unknown:
                self._send_json(
                    400,
                    {"error": "Unknown provided documents: " + ", ".join(sorted(submitted_unknown))},
                )
                return

            missing_documents = [
                document
                for document in current_required
                if document not in provided_current
            ]

            if missing_documents:
                existing_provided = (
                    read_document_list(task["provided_documents"])
                    if task["document_completion_id"]
                    else []
                )
                merged_provided = [
                    document
                    for document in original_required
                    if document in set(existing_provided + provided_current)
                ]
                document_completion_id = self._upsert_document_completion(
                    connection,
                    task,
                    original_required,
                    merged_provided,
                    missing_documents,
                    "pending_supplement",
                    None,
                    event_time,
                )
                missing_text = ", ".join(missing_documents)
                staff_message = format_timeline_message(
                    now,
                    f"Updated profile. Missing documents: {missing_text}.",
                )
                customer_message = format_timeline_message(
                    now,
                    f"Customer supplements documents. Missing: {missing_text}.",
                )
                self._insert_notification(
                    connection,
                    task["staff_id"],
                    staff_user["id"],
                    task["loan_profile_id"],
                    staff_message,
                    event_time,
                )
                self._insert_notification(
                    connection,
                    task["customer_id"],
                    staff_user["id"],
                    task["loan_profile_id"],
                    customer_message,
                    event_time,
                )
                self._send_json(
                    200,
                    {
                        "message": "Missing documents recorded.",
                        "status": "pending_supplement",
                        "document_completion_id": document_completion_id,
                        "missing_documents": missing_documents,
                        "notification_text": staff_message,
                    },
                )
                return

            existing_provided = (
                read_document_list(task["provided_documents"])
                if task["document_completion_id"]
                else []
            )
            merged_provided = [
                document
                for document in original_required
                if document in set(existing_provided + provided_current)
            ]
            if set(merged_provided) == set(original_required):
                merged_provided = original_required

            document_completion_id = self._upsert_document_completion(
                connection,
                task,
                original_required,
                merged_provided,
                [],
                "complete",
                event_time,
                event_time,
            )
            staff_message = format_timeline_message(
                now,
                f"Received full documents for {task['customer_name']}.",
            )
            customer_complete_message = format_timeline_message(
                now,
                "Your document is complete.",
            )
            customer_wait_message = format_automated_message(
                now,
                "The bank is reviewing your profile. Please wait 3-5 days.",
            )
            self._insert_notification(
                connection,
                task["staff_id"],
                staff_user["id"],
                task["loan_profile_id"],
                staff_message,
                event_time,
            )
            self._insert_notification(
                connection,
                task["customer_id"],
                staff_user["id"],
                task["loan_profile_id"],
                customer_complete_message,
                event_time,
            )
            self._insert_notification(
                connection,
                task["customer_id"],
                staff_user["id"],
                task["loan_profile_id"],
                customer_wait_message,
                event_time,
            )

        self._send_json(
            200,
            {
                "message": "Full documents received.",
                "status": "complete",
                "document_completion_id": document_completion_id,
                "missing_documents": [],
                "notification_text": staff_message,
            },
        )

    def _handle_document_supplement_confirmation(self, customer_user):
        payload = self._read_json()
        if payload is None:
            return

        try:
            document_completion_id = int(payload.get("document_completion_id"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "document_completion_id must be an integer."})
            return

        now = datetime.now()
        event_time = now.isoformat(timespec="seconds")

        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT id, status, customer_confirmed_at
                FROM document_completions
                WHERE id = ? AND customer_id = ?
                """,
                (document_completion_id, customer_user["id"]),
            ).fetchone()
            if not row:
                self._send_json(404, {"error": "Document supplement request was not found."})
                return

            if row["status"] != "pending_supplement":
                self._send_json(400, {"error": "This document request is no longer pending."})
                return

            if row["customer_confirmed_at"]:
                self._send_json(200, {"message": "Document supplement request is already confirmed."})
                return

            connection.execute(
                """
                UPDATE document_completions
                SET customer_confirmed_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (event_time, event_time, document_completion_id),
            )

        self._send_json(
            200,
            {"message": "Document supplement confirmation received."},
        )

    def _handle_loan_decision_submit(self, staff_user):
        payload = self._read_json()
        if payload is None:
            return

        try:
            document_completion_id = int(payload.get("document_completion_id"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "document_completion_id must be an integer."})
            return

        decision = str(payload.get("decision", "")).strip().lower()
        if decision not in {"approval", "rejection"}:
            self._send_json(400, {"error": "Decision must be approval or rejection."})
            return

        rejection_reason = str(payload.get("rejection_reason", "")).strip()
        proposed_solution = str(payload.get("proposed_solution", "")).strip()
        disbursement_date = str(payload.get("disbursement_date", "")).strip()

        if decision == "rejection" and (not rejection_reason or not proposed_solution):
            self._send_json(
                400,
                {"error": "Reason for rejection and proposed solution are required."},
            )
            return

        if decision == "approval":
            try:
                datetime.strptime(disbursement_date, "%Y-%m-%d")
            except ValueError:
                self._send_json(
                    400,
                    {"error": "Disbursement appointment time must use YYYY-MM-DD format."},
                )
                return
        else:
            disbursement_date = None

        now = datetime.now()
        event_time = now.isoformat(timespec="seconds")
        confirmation_deadline = (
            (now.date() + timedelta(days=30)).isoformat()
            if decision == "approval"
            else None
        )

        with get_connection() as connection:
            task = self._fetch_decision_task_for_staff(
                connection,
                document_completion_id,
                staff_user["id"],
            )
            if not task:
                self._send_json(404, {"error": "Loan decision task was not found for this staff account."})
                return

            cursor = connection.execute(
                """
                INSERT INTO loan_decisions (
                    document_completion_id,
                    loan_profile_id,
                    staff_id,
                    customer_id,
                    decision,
                    rejection_reason,
                    proposed_solution,
                    disbursement_date,
                    receiving_method,
                    confirmation_deadline,
                    customer_confirmed_at,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Bank Transfer / Cash at counter', ?, NULL, ?, ?)
                """,
                (
                    document_completion_id,
                    task["loan_profile_id"],
                    staff_user["id"],
                    task["customer_id"],
                    decision,
                    rejection_reason if decision == "rejection" else None,
                    proposed_solution if decision == "rejection" else None,
                    disbursement_date,
                    confirmation_deadline,
                    event_time,
                    event_time,
                ),
            )
            decision_id = cursor.lastrowid

            if decision == "rejection":
                staff_message = format_timeline_message(
                    now,
                    (
                        "Customer's loan is not eligible for approval. "
                        f"Reason: {rejection_reason}. Solution: {proposed_solution}"
                    ),
                )
                customer_message = format_timeline_message(
                    now,
                    (
                        "Your loan was not approved. "
                        f"Reason: {rejection_reason}. Solution: {proposed_solution}"
                    ),
                )
                self._insert_notification(
                    connection,
                    task["staff_id"],
                    staff_user["id"],
                    task["loan_profile_id"],
                    staff_message,
                    event_time,
                )
                self._insert_notification(
                    connection,
                    task["customer_id"],
                    staff_user["id"],
                    task["loan_profile_id"],
                    customer_message,
                    event_time,
                )
            else:
                staff_message = format_timeline_message(
                    now,
                    "Notified customer of disbursement time",
                )
                self._insert_notification(
                    connection,
                    task["staff_id"],
                    staff_user["id"],
                    task["loan_profile_id"],
                    staff_message,
                    event_time,
                )

            row = self._fetch_loan_decision_by_id(connection, decision_id)

        self._send_json(
            200,
            {
                "message": "Loan decision saved.",
                "notification_text": staff_message,
                "decision": self._serialize_loan_decision(row),
            },
        )

    def _handle_disbursement_confirmation(self, customer_user):
        payload = self._read_json()
        if payload is None:
            return

        try:
            decision_id = int(payload.get("decision_id"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "decision_id must be an integer."})
            return

        now = datetime.now()
        event_time = now.isoformat(timespec="seconds")

        with get_connection() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM loan_decisions
                WHERE id = ? AND customer_id = ?
                """,
                (decision_id, customer_user["id"]),
            ).fetchone()
            if not row:
                self._send_json(404, {"error": "Loan decision was not found for this customer account."})
                return

            if row["decision"] != "approval":
                self._send_json(400, {"error": "Only approved loans can confirm disbursement."})
                return

            if row["customer_confirmed_at"]:
                decision_row = self._fetch_loan_decision_by_id(connection, decision_id)
                self._send_json(
                    200,
                    {
                        "message": "Disbursement is already confirmed.",
                        "decision": self._serialize_loan_decision(decision_row),
                    },
                )
                return

            connection.execute(
                """
                UPDATE loan_decisions
                SET customer_confirmed_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (event_time, event_time, decision_id),
            )
            self._insert_notification(
                connection,
                row["customer_id"],
                customer_user["id"],
                row["loan_profile_id"],
                format_timeline_message(now, "Confirmed disbursement time"),
                event_time,
            )
            decision_row = self._fetch_loan_decision_by_id(connection, decision_id)

        self._send_json(
            200,
            {
                "message": "Disbursement confirmed.",
                "decision": self._serialize_loan_decision(decision_row),
            },
        )

    def _handle_loan_disbursement(self, staff_user):
        payload = self._read_json()
        if payload is None:
            return

        try:
            decision_id = int(payload.get("decision_id"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "decision_id must be an integer."})
            return

        now = datetime.now()
        event_time = now.isoformat(timespec="seconds")

        with get_connection() as connection:
            decision = self._fetch_disbursement_task_for_staff(
                connection,
                decision_id,
                staff_user["id"],
            )
            if not decision:
                self._send_json(404, {"error": "Disbursement task was not found for this staff account."})
                return

            connection.execute(
                """
                UPDATE loan_decisions
                SET disbursed_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (event_time, event_time, decision_id),
            )

            staff_message = format_timeline_message(now, "The loan has been disbursed")
            customer_message = format_timeline_message(now, "Your loan has been disbursed")
            self._insert_notification(
                connection,
                decision["staff_id"],
                staff_user["id"],
                decision["loan_profile_id"],
                staff_message,
                event_time,
            )
            self._insert_notification(
                connection,
                decision["customer_id"],
                staff_user["id"],
                decision["loan_profile_id"],
                customer_message,
                event_time,
            )
            updated_decision = self._fetch_loan_decision_by_id(connection, decision_id)

        self._send_json(
            200,
            {
                "message": "Loan disbursed.",
                "notification_text": staff_message,
                "decision": self._serialize_loan_decision(updated_decision),
            },
        )

    def _fetch_document_task_for_staff(self, connection, appointment_id, staff_id):
        return connection.execute(
            """
            SELECT
                appointment.id AS appointment_id,
                appointment.loan_profile_id,
                appointment.staff_id,
                appointment.customer_id,
                appointment.required_documents AS appointment_required_documents,
                lp.name AS customer_name,
                lp.address,
                customer.username AS customer_username,
                completion.id AS document_completion_id,
                completion.required_documents AS completion_required_documents,
                completion.provided_documents,
                completion.missing_documents,
                completion.status AS document_status,
                completion.customer_confirmed_at,
                completion.completed_at AS document_completed_at
            FROM appraisal_appointments appointment
            JOIN loan_profiles lp ON lp.id = appointment.loan_profile_id
            JOIN users customer ON customer.id = appointment.customer_id
            LEFT JOIN document_completions completion
                ON completion.appointment_id = appointment.id
            WHERE appointment.id = ?
                AND appointment.staff_id = ?
                AND appointment.completed_at IS NOT NULL
            """,
            (appointment_id, staff_id),
        ).fetchone()

    def _upsert_document_completion(
        self,
        connection,
        task,
        required_documents,
        provided_documents,
        missing_documents,
        status,
        completed_at,
        event_time,
    ):
        if task["document_completion_id"]:
            connection.execute(
                """
                UPDATE document_completions
                SET required_documents = ?,
                    provided_documents = ?,
                    missing_documents = ?,
                    status = ?,
                    customer_confirmed_at = NULL,
                    completed_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    json.dumps(required_documents),
                    json.dumps(provided_documents),
                    json.dumps(missing_documents),
                    status,
                    completed_at,
                    event_time,
                    task["document_completion_id"],
                ),
            )
            return task["document_completion_id"]

        cursor = connection.execute(
            """
            INSERT INTO document_completions (
                appointment_id,
                loan_profile_id,
                staff_id,
                customer_id,
                required_documents,
                provided_documents,
                missing_documents,
                status,
                customer_confirmed_at,
                completed_at,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?)
            """,
            (
                task["appointment_id"],
                task["loan_profile_id"],
                task["staff_id"],
                task["customer_id"],
                json.dumps(required_documents),
                json.dumps(provided_documents),
                json.dumps(missing_documents),
                status,
                completed_at,
                event_time,
                event_time,
            ),
        )
        return cursor.lastrowid

    def _insert_notification(
        self,
        connection,
        recipient_user_id,
        actor_user_id,
        loan_profile_id,
        message,
        created_at,
    ):
        connection.execute(
            """
            INSERT INTO notifications (
                recipient_user_id,
                actor_user_id,
                loan_profile_id,
                message,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                recipient_user_id,
                actor_user_id,
                loan_profile_id,
                message,
                created_at,
            ),
        )

    def _serialize_document_task(self, row):
        data = row_to_dict(row)
        original_required = read_document_list(data["appointment_required_documents"])
        missing_documents = read_document_list(data.get("missing_documents"))

        if not data.get("document_completion_id"):
            display_documents = original_required
            state = "initial_review"
            can_submit = True
        elif data.get("customer_confirmed_at"):
            display_documents = missing_documents
            state = "follow_up"
            can_submit = True
        else:
            display_documents = missing_documents
            state = "waiting_customer"
            can_submit = False

        return {
            "appointment_id": data["appointment_id"],
            "document_completion_id": data.get("document_completion_id"),
            "customer_name": data["customer_name"],
            "customer_username": data["customer_username"],
            "required_documents": original_required,
            "display_documents": display_documents,
            "missing_documents": missing_documents,
            "state": state,
            "can_submit": can_submit,
        }

    def _serialize_document_request(self, row):
        if not row:
            return None

        data = row_to_dict(row)
        data["missing_documents"] = read_document_list(data["missing_documents"])
        return data

    def _fetch_decision_task_for_staff(self, connection, document_completion_id, staff_id):
        return connection.execute(
            """
            SELECT
                completion.id AS document_completion_id,
                completion.loan_profile_id,
                completion.staff_id,
                completion.customer_id,
                completion.completed_at AS documents_completed_at,
                lp.name AS customer_name,
                customer.username AS customer_username
            FROM document_completions completion
            JOIN loan_profiles lp ON lp.id = completion.loan_profile_id
            JOIN users customer ON customer.id = completion.customer_id
            LEFT JOIN loan_decisions decision
                ON decision.document_completion_id = completion.id
            WHERE completion.id = ?
                AND completion.staff_id = ?
                AND completion.status = 'complete'
                AND completion.completed_at IS NOT NULL
                AND decision.id IS NULL
            """,
            (document_completion_id, staff_id),
        ).fetchone()

    def _fetch_loan_decision_by_id(self, connection, decision_id):
        return connection.execute(
            """
            SELECT
                decision.id,
                decision.document_completion_id,
                decision.loan_profile_id,
                decision.staff_id,
                decision.customer_id,
                decision.decision,
                decision.rejection_reason,
                decision.proposed_solution,
                decision.disbursement_date,
                decision.receiving_method,
                decision.confirmation_deadline,
                decision.customer_confirmed_at,
                decision.disbursed_at,
                decision.created_at,
                decision.updated_at,
                lp.name AS customer_name
            FROM loan_decisions decision
            JOIN loan_profiles lp ON lp.id = decision.loan_profile_id
            WHERE decision.id = ?
            """,
            (decision_id,),
        ).fetchone()

    def _fetch_disbursement_task_for_staff(self, connection, decision_id, staff_id):
        return connection.execute(
            """
            SELECT
                decision.id,
                decision.loan_profile_id,
                decision.staff_id,
                decision.customer_id,
                decision.disbursement_date,
                decision.customer_confirmed_at,
                decision.disbursed_at,
                lp.name AS customer_name,
                customer.username AS customer_username
            FROM loan_decisions decision
            JOIN loan_profiles lp ON lp.id = decision.loan_profile_id
            JOIN users customer ON customer.id = decision.customer_id
            WHERE decision.id = ?
                AND decision.staff_id = ?
                AND decision.decision = 'approval'
                AND decision.customer_confirmed_at IS NOT NULL
                AND decision.disbursed_at IS NULL
            """,
            (decision_id, staff_id),
        ).fetchone()

    def _serialize_decision_task(self, row):
        data = row_to_dict(row)
        return {
            "document_completion_id": data["document_completion_id"],
            "loan_profile_id": data["loan_profile_id"],
            "customer_name": data["customer_name"],
            "customer_username": data["customer_username"],
            "documents_completed_at": data["documents_completed_at"],
        }

    def _serialize_disbursement_task(self, row):
        data = row_to_dict(row)
        return {
            "decision_id": data["id"],
            "loan_profile_id": data["loan_profile_id"],
            "customer_name": data["customer_name"],
            "customer_username": data["customer_username"],
            "disbursement_date": data["disbursement_date"],
            "customer_confirmed_at": data["customer_confirmed_at"],
        }

    def _serialize_loan_decision(self, row):
        if not row:
            return None

        data = row_to_dict(row)
        data["reminder_active"] = False
        if (
            data["decision"] == "approval"
            and data.get("customer_confirmed_at")
            and data.get("disbursement_date")
            and not data.get("disbursed_at")
        ):
            try:
                disbursement_date = datetime.strptime(
                    data["disbursement_date"],
                    "%Y-%m-%d",
                ).date()
                data["reminder_active"] = datetime.now().date() < disbursement_date
            except ValueError:
                data["reminder_active"] = False

        return data

    def _fetch_appointment_by_profile(self, connection, loan_profile_id):
        return connection.execute(
            """
            SELECT
                appointment.id,
                appointment.loan_profile_id,
                appointment.staff_id,
                appointment.customer_id,
                appointment.appraisal_date,
                appointment.appraisal_time,
                appointment.required_documents,
                appointment.status,
                appointment.confirmed_at,
                appointment.completed_at,
                appointment.created_at,
                appointment.updated_at,
                lp.name AS customer_name,
                lp.address,
                staff.username AS staff_username
            FROM appraisal_appointments appointment
            JOIN loan_profiles lp ON lp.id = appointment.loan_profile_id
            JOIN users staff ON staff.id = appointment.staff_id
            WHERE appointment.loan_profile_id = ?
            """,
            (loan_profile_id,),
        ).fetchone()

    def _fetch_appointment_by_id(self, connection, appointment_id, customer_id):
        return connection.execute(
            """
            SELECT
                appointment.id,
                appointment.loan_profile_id,
                appointment.staff_id,
                appointment.customer_id,
                appointment.appraisal_date,
                appointment.appraisal_time,
                appointment.required_documents,
                appointment.status,
                appointment.confirmed_at,
                appointment.completed_at,
                appointment.created_at,
                appointment.updated_at,
                lp.name AS customer_name,
                lp.address,
                staff.username AS staff_username
            FROM appraisal_appointments appointment
            JOIN loan_profiles lp ON lp.id = appointment.loan_profile_id
            JOIN users staff ON staff.id = appointment.staff_id
            WHERE appointment.id = ? AND appointment.customer_id = ?
            """,
            (appointment_id, customer_id),
        ).fetchone()

    def _fetch_appointment_for_staff(self, connection, appointment_id, staff_id):
        return connection.execute(
            """
            SELECT
                appointment.id,
                appointment.loan_profile_id,
                appointment.staff_id,
                appointment.customer_id,
                appointment.appraisal_date,
                appointment.appraisal_time,
                appointment.required_documents,
                appointment.status,
                appointment.confirmed_at,
                appointment.completed_at,
                appointment.created_at,
                appointment.updated_at,
                lp.name AS customer_name,
                lp.address,
                staff.username AS staff_username
            FROM appraisal_appointments appointment
            JOIN loan_profiles lp ON lp.id = appointment.loan_profile_id
            JOIN users staff ON staff.id = appointment.staff_id
            WHERE appointment.id = ? AND appointment.staff_id = ?
            """,
            (appointment_id, staff_id),
        ).fetchone()

    def _serialize_appointment(self, appointment):
        if not appointment:
            return None

        data = row_to_dict(appointment)
        try:
            data["required_documents"] = json.loads(data["required_documents"])
        except (TypeError, json.JSONDecodeError):
            data["required_documents"] = []

        data["reminder_active"] = False
        if data["status"] == "confirmed" and not data.get("completed_at"):
            try:
                appraisal_date = datetime.strptime(
                    data["appraisal_date"],
                    "%Y-%m-%d",
                ).date()
                data["reminder_active"] = datetime.now().date() < appraisal_date
            except ValueError:
                data["reminder_active"] = False

        return data

    def _authenticated_user(self):
        raw_user_id = self.headers.get("X-User-Id", "").strip()
        if not raw_user_id:
            return None

        try:
            user_id = int(raw_user_id)
        except ValueError:
            return None

        with get_connection() as connection:
            user = connection.execute(
                "SELECT id, username, role, display_name FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()

        return row_to_dict(user)

    def _read_json(self):
        content_length = int(self.headers.get("Content-Length", "0"))
        try:
            body = self.rfile.read(content_length).decode("utf-8")
            return json.loads(body) if body else {}
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Request body must be valid JSON."})
            return None

    def _serve_static(self, request_path):
        if request_path in ("", "/"):
            file_path = FRONTEND_DIR / "index.html"
        else:
            relative_path = request_path.lstrip("/")
            file_path = FRONTEND_DIR / relative_path

        try:
            resolved = file_path.resolve()
            frontend_root = FRONTEND_DIR.resolve()
            if frontend_root not in resolved.parents and resolved != frontend_root:
                self._send_json(403, {"error": "Access denied."})
                return
            if not resolved.is_file():
                self._send_json(404, {"error": "File not found."})
                return

            content_type = mimetypes.guess_type(str(resolved))[0] or "application/octet-stream"
            content = resolved.read_bytes()
            self.send_response(200)
            self._send_common_headers(content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except OSError:
            self._send_json(500, {"error": "Unable to read static file."})

    def _send_json(self, status_code, payload):
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self._send_common_headers("application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_common_headers(self, content_type):
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-User-Id")

    def log_message(self, format, *args):
        print("%s - - [%s] %s" % (self.client_address[0], self.log_date_time_string(), format % args))


def main():
    parser = argparse.ArgumentParser(description="Agribank interaction local server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    init_db()
    server = ThreadingHTTPServer((args.host, args.port), AgribankHandler)
    print(f"Server running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Server stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
