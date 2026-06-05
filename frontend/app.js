const loginView = document.getElementById("loginView");
const workspaceView = document.getElementById("workspaceView");
const staffLayout = document.getElementById("staffLayout");
const customerLayout = document.getElementById("customerLayout");
const loginForm = document.getElementById("loginForm");
const loanForm = document.getElementById("loanForm");
const appointmentForm = document.getElementById("appointmentForm");
const documentCompletionForm = document.getElementById("documentCompletionForm");
const loanDecisionForm = document.getElementById("loanDecisionForm");
const disbursementForm = document.getElementById("disbursementForm");
const loginMessage = document.getElementById("loginMessage");
const formMessage = document.getElementById("formMessage");
const appointmentMessage = document.getElementById("appointmentMessage");
const documentCompletionMessage = document.getElementById("documentCompletionMessage");
const loanDecisionMessage = document.getElementById("loanDecisionMessage");
const disbursementMessage = document.getElementById("disbursementMessage");
const logoutButton = document.getElementById("logoutButton");
const customerSelect = document.getElementById("customerSelect");
const loanProfileSelect = document.getElementById("loanProfileSelect");
const documentTaskSelect = document.getElementById("documentTaskSelect");
const documentCompletionStatus = document.getElementById("documentCompletionStatus");
const documentCompletionChecklist = document.getElementById("documentCompletionChecklist");
const documentCompletionSubmitButton = document.getElementById("documentCompletionSubmitButton");
const decisionTaskSelect = document.getElementById("decisionTaskSelect");
const disbursementTaskSelect = document.getElementById("disbursementTaskSelect");
const disbursedButton = document.getElementById("disbursedButton");
const rejectionFields = document.getElementById("rejectionFields");
const approvalFields = document.getElementById("approvalFields");
const selectAllDocuments = document.getElementById("selectAllDocuments");
const documentCheckboxes = Array.from(document.querySelectorAll("[data-document-option]"));
const roleLabel = document.getElementById("roleLabel");
const workspaceTitle = document.getElementById("workspaceTitle");
const currentUserBadge = document.getElementById("currentUserBadge");
const staffTimeline = document.getElementById("staffTimeline");
const customerTimeline = document.getElementById("customerTimeline");
const reminderBanner = document.getElementById("reminderBanner");
const appointmentLetter = document.getElementById("appointmentLetter");
const letterGreeting = document.getElementById("letterGreeting");
const letterBody = document.getElementById("letterBody");
const letterDateTime = document.getElementById("letterDateTime");
const letterAddress = document.getElementById("letterAddress");
const letterDocuments = document.getElementById("letterDocuments");
const confirmationControls = document.getElementById("confirmationControls");
const confirmAppointmentCheckbox = document.getElementById("confirmAppointmentCheckbox");
const confirmAppointmentButton = document.getElementById("confirmAppointmentButton");
const confirmMessage = document.getElementById("confirmMessage");
const supplementLetter = document.getElementById("supplementLetter");
const supplementLetterText = document.getElementById("supplementLetterText");
const supplementDocuments = document.getElementById("supplementDocuments");
const supplementThanks = document.getElementById("supplementThanks");
const supplementConfirmCheckbox = document.getElementById("supplementConfirmCheckbox");
const supplementConfirmButton = document.getElementById("supplementConfirmButton");
const supplementMessage = document.getElementById("supplementMessage");
const decisionLetter = document.getElementById("decisionLetter");
const decisionLetterTitle = document.getElementById("decisionLetterTitle");
const decisionLetterGreeting = document.getElementById("decisionLetterGreeting");
const decisionLetterIntro = document.getElementById("decisionLetterIntro");
const rejectionLetterDetails = document.getElementById("rejectionLetterDetails");
const rejectionReasonText = document.getElementById("rejectionReasonText");
const rejectionSolutionText = document.getElementById("rejectionSolutionText");
const approvalLetterDetails = document.getElementById("approvalLetterDetails");
const approvalDecisionList = document.getElementById("approvalDecisionList");
const confirmDisbursementButton = document.getElementById("confirmDisbursementButton");
const loanDecisionCustomerMessage = document.getElementById("loanDecisionCustomerMessage");
const completionModal = document.getElementById("completionModal");
const completionModalText = document.getElementById("completionModalText");
const completionNoButton = document.getElementById("completionNoButton");
const completionYesButton = document.getElementById("completionYesButton");
const disbursementModal = document.getElementById("disbursementModal");
const disbursementModalText = document.getElementById("disbursementModalText");
const disbursementNoButton = document.getElementById("disbursementNoButton");
const disbursementYesButton = document.getElementById("disbursementYesButton");

let currentUser = JSON.parse(localStorage.getItem("agribankUser") || "null");
let pollingHandle = null;
let currentAppointment = null;
let pendingCompletion = null;
let documentTasks = [];
let currentDocumentRequest = null;
let decisionTasks = [];
let currentLoanDecision = null;
let disbursementTasks = [];
let pendingDisbursement = null;

const DOCUMENT_GROUPS = [
    {
        title: "Legal Documents",
        documents: ["ID/Passport", "Family register", "Marriage certificate"],
    },
    {
        title: "Income Proof",
        documents: [
            "Labor contract",
            "3-6 months income statement",
            "Business license/tax reports",
        ],
    },
    {
        title: "Loan Purpose",
        documents: ["Business plan"],
    },
    {
        title: "Collateral",
        documents: [
            "Land use right certificate",
            "Asset ownership certificate",
        ],
    },
];

function authHeaders() {
    return {
        "Content-Type": "application/json",
        "X-User-Id": String(currentUser.id),
    };
}

function setMessage(element, text, isSuccess = false) {
    element.textContent = text;
    element.classList.toggle("success", isSuccess);
}

async function apiFetch(path, options = {}) {
    const response = await fetch(path, options);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error || "Request failed.");
    }
    return data;
}

async function loadLoginUsers() {
    const usernameSelect = document.getElementById("username");
    usernameSelect.innerHTML = '<option value="">Loading accounts...</option>';
    usernameSelect.disabled = true;

    try {
        const data = await apiFetch("/api/users");
        usernameSelect.innerHTML = "";

        for (const user of data.users) {
            const option = document.createElement("option");
            option.value = user.username;
            option.textContent = `${user.username} - ${formatRoleLabel(user.role)}`;
            usernameSelect.appendChild(option);
        }

        usernameSelect.disabled = false;
    } catch (error) {
        usernameSelect.innerHTML = '<option value="">Unable to load accounts</option>';
        setMessage(loginMessage, error.message);
    }
}

function formatRoleLabel(role) {
    return role === "staff" ? "Bank Staff" : "Customer";
}

function formatUserBadge(user) {
    if (!user.display_name || user.display_name === user.username) {
        return user.username;
    }
    return `${user.display_name} - ${user.username}`;
}

async function handleLogin(event) {
    event.preventDefault();
    setMessage(loginMessage, "");

    const formData = new FormData(loginForm);
    const payload = {
        username: formData.get("username"),
        password: formData.get("password"),
    };

    try {
        const data = await apiFetch("/api/login", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(payload),
        });
        currentUser = data.user;
        localStorage.setItem("agribankUser", JSON.stringify(currentUser));
        renderWorkspace();
    } catch (error) {
        setMessage(loginMessage, error.message);
    }
}

async function loadCustomers() {
    const data = await apiFetch("/api/customers", {
        headers: authHeaders(),
    });

    customerSelect.innerHTML = "";
    for (const customer of data.customers) {
        const option = document.createElement("option");
        option.value = customer.id;
        option.textContent = `${customer.display_name} (${customer.username})`;
        customerSelect.appendChild(option);
    }
}

async function loadLoanProfiles(selectedProfileId = null) {
    const data = await apiFetch("/api/loan-profiles", {
        headers: authHeaders(),
    });

    loanProfileSelect.innerHTML = "";
    if (!data.profiles.length) {
        appointmentForm.classList.add("hidden");
        return;
    }

    for (const profile of data.profiles) {
        const option = document.createElement("option");
        option.value = profile.id;
        const statusText = profile.appointment_status
            ? ` - ${profile.appointment_status}`
            : "";
        option.textContent = `${profile.name} (${profile.customer_username})${statusText}`;
        loanProfileSelect.appendChild(option);
    }

    if (selectedProfileId) {
        loanProfileSelect.value = String(selectedProfileId);
    }
    appointmentForm.classList.remove("hidden");
}

async function loadDocumentTasks({preserveSelection = false} = {}) {
    const selectedAppointmentId = preserveSelection ? documentTaskSelect.value : "";
    const data = await apiFetch("/api/document-completion", {
        headers: authHeaders(),
    });

    documentTasks = data.tasks || [];
    documentTaskSelect.innerHTML = "";

    if (!documentTasks.length) {
        documentCompletionForm.classList.add("hidden");
        return;
    }

    for (const task of documentTasks) {
        const option = document.createElement("option");
        option.value = task.appointment_id;
        const suffix = task.state === "waiting_customer"
            ? " - waiting for customer"
            : "";
        option.textContent = `${task.customer_name} (${task.customer_username})${suffix}`;
        documentTaskSelect.appendChild(option);
    }

    if (
        selectedAppointmentId &&
        documentTasks.some((task) => String(task.appointment_id) === selectedAppointmentId)
    ) {
        documentTaskSelect.value = selectedAppointmentId;
    }

    documentCompletionForm.classList.remove("hidden");
    renderDocumentTask();
}

function renderDocumentTask() {
    const task = documentTasks.find(
        (item) => String(item.appointment_id) === String(documentTaskSelect.value),
    );

    documentCompletionChecklist.innerHTML = "";
    setMessage(documentCompletionMessage, "");

    if (!task) {
        documentCompletionStatus.textContent = "";
        documentCompletionSubmitButton.disabled = true;
        return;
    }

    const reviewText = task.state === "follow_up"
        ? "Review the remaining documents confirmed by the customer."
        : "Review the required documents received from the customer.";
    documentCompletionStatus.textContent = task.can_submit
        ? reviewText
        : "Waiting for the customer to confirm the supplement request.";
    documentCompletionStatus.classList.toggle("waiting", !task.can_submit);
    documentCompletionSubmitButton.disabled = !task.can_submit;

    renderGroupedDocumentChecklist(task);
}

function renderGroupedDocumentChecklist(task) {
    const displayedDocuments = new Set(task.display_documents);
    const selectAllLabel = document.createElement("label");
    selectAllLabel.className = "checkbox-row select-all-row";

    const selectAll = document.createElement("input");
    selectAll.type = "checkbox";
    selectAll.disabled = !task.can_submit;

    const selectAllText = document.createElement("span");
    selectAllText.textContent = "Select All";
    selectAllLabel.append(selectAll, selectAllText);
    documentCompletionChecklist.appendChild(selectAllLabel);

    const documentInputs = [];
    for (const group of DOCUMENT_GROUPS) {
        const groupDocuments = group.documents.filter((documentName) =>
            displayedDocuments.has(documentName),
        );
        if (!groupDocuments.length) {
            continue;
        }

        const groupElement = document.createElement("div");
        groupElement.className = "document-group";

        const heading = document.createElement("h4");
        heading.textContent = group.title;
        groupElement.appendChild(heading);

        for (const documentName of groupDocuments) {
            const label = document.createElement("label");
            label.className = "checkbox-row";

            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.name = "provided_documents";
            checkbox.value = documentName;
            checkbox.disabled = !task.can_submit;

            const text = document.createElement("span");
            text.textContent = documentName;

            label.append(checkbox, text);
            groupElement.appendChild(label);
            documentInputs.push(checkbox);
        }

        documentCompletionChecklist.appendChild(groupElement);
    }

    selectAll.addEventListener("change", () => {
        for (const input of documentInputs) {
            input.checked = selectAll.checked;
        }
    });

    for (const input of documentInputs) {
        input.addEventListener("change", () => {
            selectAll.checked = documentInputs.every((item) => item.checked);
        });
    }
}

async function loadDecisionTasks({preserveSelection = false} = {}) {
    const selectedTaskId = preserveSelection ? decisionTaskSelect.value : "";
    const data = await apiFetch("/api/loan-decision", {
        headers: authHeaders(),
    });

    decisionTasks = data.tasks || [];
    decisionTaskSelect.innerHTML = "";

    if (!decisionTasks.length) {
        loanDecisionForm.classList.add("hidden");
        return;
    }

    for (const task of decisionTasks) {
        const option = document.createElement("option");
        option.value = task.document_completion_id;
        option.textContent = `${task.customer_name} (${task.customer_username})`;
        decisionTaskSelect.appendChild(option);
    }

    if (
        selectedTaskId &&
        decisionTasks.some((task) => String(task.document_completion_id) === selectedTaskId)
    ) {
        decisionTaskSelect.value = selectedTaskId;
    }

    loanDecisionForm.classList.remove("hidden");
    updateDecisionFields();
}

async function loadDisbursementTasks({preserveSelection = false} = {}) {
    const selectedDecisionId = preserveSelection ? disbursementTaskSelect.value : "";
    const data = await apiFetch("/api/disbursement", {
        headers: authHeaders(),
    });

    disbursementTasks = data.tasks || [];
    disbursementTaskSelect.innerHTML = "";

    if (!disbursementTasks.length) {
        disbursementForm.classList.add("hidden");
        return;
    }

    for (const task of disbursementTasks) {
        const option = document.createElement("option");
        option.value = task.decision_id;
        option.textContent = `${task.customer_name} (${task.customer_username}) - ${formatDisplayDate(task.disbursement_date)}`;
        disbursementTaskSelect.appendChild(option);
    }

    if (
        selectedDecisionId &&
        disbursementTasks.some((task) => String(task.decision_id) === selectedDecisionId)
    ) {
        disbursementTaskSelect.value = selectedDecisionId;
    }

    disbursementForm.classList.remove("hidden");
}

function updateDecisionFields() {
    const selectedDecision = new FormData(loanDecisionForm).get("decision");
    const rejectionInputs = rejectionFields.querySelectorAll("input");
    const approvalInputs = approvalFields.querySelectorAll("input");

    rejectionFields.classList.toggle("hidden", selectedDecision !== "rejection");
    approvalFields.classList.toggle("hidden", selectedDecision !== "approval");

    for (const input of rejectionInputs) {
        input.required = selectedDecision === "rejection";
    }
    for (const input of approvalInputs) {
        input.required = selectedDecision === "approval";
    }
}

async function handleLoanSubmit(event) {
    event.preventDefault();
    setMessage(formMessage, "");

    const formData = new FormData(loanForm);
    const payload = {
        customer_id: Number(formData.get("customer_id")),
        name: String(formData.get("name")).trim(),
        age: Number(formData.get("age")),
        gender: String(formData.get("gender")).trim(),
        address: String(formData.get("address")).trim(),
        marital_status: String(formData.get("marital_status")).trim(),
        occupation: String(formData.get("occupation")).trim(),
        income: Number(formData.get("income")),
        loan_purpose: String(formData.get("loan_purpose")).trim(),
        cic_credit_history: String(formData.get("cic_credit_history")).trim(),
    };

    try {
        const data = await apiFetch("/api/loan-applications", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        setMessage(formMessage, data.notification_text, true);
        loanForm.reset();
        await loadCustomers();
        await loadLoanProfiles(data.profile_id);
        await loadTimeline();
    } catch (error) {
        setMessage(formMessage, error.message);
    }
}

async function handleAppointmentSubmit(event) {
    event.preventDefault();
    setMessage(appointmentMessage, "");

    const selectedDocuments = documentCheckboxes
        .filter((checkbox) => checkbox.checked)
        .map((checkbox) => checkbox.value);

    if (!selectedDocuments.length) {
        setMessage(appointmentMessage, "Select at least one required document.");
        return;
    }

    const formData = new FormData(appointmentForm);
    const payload = {
        loan_profile_id: Number(formData.get("loan_profile_id")),
        appraisal_date: String(formData.get("appraisal_date")),
        required_documents: selectedDocuments,
    };

    try {
        const data = await apiFetch("/api/appraisal-appointments", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        setMessage(appointmentMessage, data.notification_text, true);
        appointmentForm.reset();
        selectAllDocuments.checked = false;
        await loadLoanProfiles(data.appointment.loan_profile_id);
        await loadTimeline();
    } catch (error) {
        setMessage(appointmentMessage, error.message);
    }
}

async function handleDocumentCompletionSubmit(event) {
    event.preventDefault();
    setMessage(documentCompletionMessage, "");

    const task = documentTasks.find(
        (item) => String(item.appointment_id) === String(documentTaskSelect.value),
    );
    if (!task) {
        setMessage(documentCompletionMessage, "Select a customer profile.");
        return;
    }

    if (!task.can_submit) {
        setMessage(documentCompletionMessage, "Customer confirmation is required before the follow-up review.");
        return;
    }

    const providedDocuments = Array.from(
        documentCompletionChecklist.querySelectorAll('input[name="provided_documents"]:checked'),
    ).map((checkbox) => checkbox.value);

    try {
        const data = await apiFetch("/api/document-completion", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({
                appointment_id: task.appointment_id,
                provided_documents: providedDocuments,
            }),
        });
        setMessage(documentCompletionMessage, data.notification_text, true);
        await loadDocumentTasks();
        await loadDecisionTasks();
        await loadTimeline();
    } catch (error) {
        setMessage(documentCompletionMessage, error.message);
    }
}

async function handleLoanDecisionSubmit(event) {
    event.preventDefault();
    setMessage(loanDecisionMessage, "");

    const formData = new FormData(loanDecisionForm);
    const decision = String(formData.get("decision") || "");
    const payload = {
        document_completion_id: Number(formData.get("document_completion_id")),
        decision,
    };

    if (decision === "rejection") {
        payload.rejection_reason = String(formData.get("rejection_reason") || "").trim();
        payload.proposed_solution = String(formData.get("proposed_solution") || "").trim();
    }

    if (decision === "approval") {
        payload.disbursement_date = String(formData.get("disbursement_date") || "");
    }

    try {
        const data = await apiFetch("/api/loan-decision", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        setMessage(loanDecisionMessage, data.notification_text, true);
        loanDecisionForm.reset();
        updateDecisionFields();
        await loadDecisionTasks();
        await loadTimeline();
    } catch (error) {
        setMessage(loanDecisionMessage, error.message);
    }
}

async function loadTimeline() {
    if (!currentUser) {
        return;
    }

    try {
        const data = await apiFetch("/api/timeline", {
            headers: authHeaders(),
        });
        const target = currentUser.role === "staff" ? staffTimeline : customerTimeline;
        renderTimeline(target, data.notifications);
    } catch (error) {
        const target = currentUser.role === "staff" ? staffTimeline : customerTimeline;
        target.innerHTML = `<p class="empty-state">${error.message}</p>`;
    }
}

async function loadAppointment() {
    if (!currentUser || currentUser.role !== "customer") {
        return;
    }

    try {
        const data = await apiFetch("/api/appraisal-appointment", {
            headers: authHeaders(),
        });
        currentAppointment = data.appointment;
        renderAppointmentLetter(currentAppointment);
    } catch (error) {
        appointmentLetter.classList.add("hidden");
        reminderBanner.classList.add("hidden");
        setMessage(confirmMessage, error.message);
    }
}

async function loadDocumentRequest() {
    if (!currentUser || currentUser.role !== "customer") {
        return;
    }

    try {
        const data = await apiFetch("/api/document-completion", {
            headers: authHeaders(),
        });
        currentDocumentRequest = data.document_request;
        renderSupplementLetter(currentDocumentRequest);
    } catch (error) {
        supplementLetter.classList.add("hidden");
        setMessage(supplementMessage, error.message);
    }
}

async function loadLoanDecision() {
    if (!currentUser || currentUser.role !== "customer") {
        return;
    }

    try {
        const data = await apiFetch("/api/loan-decision", {
            headers: authHeaders(),
        });
        currentLoanDecision = data.decision;
        renderLoanDecisionLetter(currentLoanDecision);
    } catch (error) {
        decisionLetter.classList.add("hidden");
        setMessage(loanDecisionCustomerMessage, error.message);
    }
}

function renderLoanDecisionLetter(decision) {
    setMessage(loanDecisionCustomerMessage, "");

    if (!decision) {
        decisionLetter.classList.add("hidden");
        return;
    }

    decisionLetter.classList.remove("hidden");
    rejectionLetterDetails.classList.add("hidden");
    approvalLetterDetails.classList.add("hidden");
    decisionLetterGreeting.textContent = `Dear ${decision.customer_name},`;

    if (decision.decision === "rejection") {
        decisionLetterTitle.textContent = "Loan Application Result";
        decisionLetterIntro.textContent =
            "Agribank regrets to inform you that your loan application is temporarily ineligible for approval at this time.";
        rejectionReasonText.textContent = decision.rejection_reason;
        rejectionSolutionText.textContent = decision.proposed_solution;
        rejectionLetterDetails.classList.remove("hidden");
        reminderBanner.classList.add("hidden");
        return;
    }

    decisionLetterTitle.textContent = "Loan Disbursement Confirmation";
    decisionLetterIntro.textContent =
        "Agribank congratulates you! Your loan application has been successfully approved. Your business plan now has the companion resources it needs. To ensure timely fund transfer, please review the proposed disbursement schedule:";
    approvalDecisionList.innerHTML = "";

    const items = [
        `Expected disbursement time: ${formatDisplayDate(decision.disbursement_date)}`,
        `Receiving method: ${decision.receiving_method}`,
        `Confirmation deadline: Before ${formatDisplayDate(decision.confirmation_deadline)} (Note: Not exceeding 30 days from approval date)`,
    ];
    for (const itemText of items) {
        const item = document.createElement("li");
        item.textContent = itemText;
        approvalDecisionList.appendChild(item);
    }

    approvalLetterDetails.classList.remove("hidden");
    confirmDisbursementButton.classList.toggle("hidden", Boolean(decision.customer_confirmed_at));
    if (decision.customer_confirmed_at) {
        setMessage(loanDecisionCustomerMessage, "Disbursement confirmed.", true);
    }

    if (decision.reminder_active) {
        reminderBanner.textContent =
            `Reminder: Your loan disbursement is scheduled for ${formatDisplayDate(decision.disbursement_date)}.`;
        reminderBanner.classList.remove("hidden");
    } else {
        reminderBanner.classList.add("hidden");
    }
}

async function handleDisbursementConfirmation() {
    setMessage(loanDecisionCustomerMessage, "");

    if (!currentLoanDecision) {
        setMessage(loanDecisionCustomerMessage, "No approved loan decision is available.");
        return;
    }

    try {
        const data = await apiFetch("/api/loan-decision/confirm-disbursement", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({decision_id: currentLoanDecision.id}),
        });
        currentLoanDecision = data.decision;
        renderLoanDecisionLetter(currentLoanDecision);
        await loadTimeline();
    } catch (error) {
        setMessage(loanDecisionCustomerMessage, error.message);
    }
}

function openDisbursementModal() {
    const task = disbursementTasks.find(
        (item) => String(item.decision_id) === String(disbursementTaskSelect.value),
    );

    if (!task) {
        setMessage(disbursementMessage, "Select a customer profile.");
        return;
    }

    pendingDisbursement = task;
    disbursementModalText.textContent =
        `Confirm that the loan for ${task.customer_name} has been successfully disbursed?`;
    disbursementModal.classList.remove("hidden");
}

function closeDisbursementModal() {
    pendingDisbursement = null;
    disbursementModal.classList.add("hidden");
}

async function confirmLoanDisbursement() {
    if (!pendingDisbursement) {
        closeDisbursementModal();
        return;
    }

    const decisionId = pendingDisbursement.decision_id;
    closeDisbursementModal();
    setMessage(disbursementMessage, "");

    try {
        const data = await apiFetch("/api/disbursement", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({decision_id: decisionId}),
        });
        setMessage(disbursementMessage, data.notification_text, true);
        await loadDisbursementTasks();
        await loadTimeline();
    } catch (error) {
        setMessage(disbursementMessage, error.message);
    }
}

function renderSupplementLetter(request) {
    setMessage(supplementMessage, "");

    if (!request) {
        supplementLetter.classList.add("hidden");
        return;
    }

    supplementLetter.classList.remove("hidden");
    supplementLetterText.textContent =
        `Dear ${request.customer_name}, Agribank is pleased to inform you that your loan application is being processed on schedule. To ensure the fastest appraisal and disbursement process, please prepare the following additional documents:`;

    supplementDocuments.innerHTML = "";
    for (const documentName of request.missing_documents) {
        const item = document.createElement("li");
        item.textContent = documentName;
        supplementDocuments.appendChild(item);
    }

    supplementThanks.textContent = "Agribank sincerely thanks you for your cooperation!";
    supplementConfirmCheckbox.checked = false;
}

async function handleSupplementConfirmation() {
    setMessage(supplementMessage, "");

    if (!currentDocumentRequest) {
        setMessage(supplementMessage, "No document supplement request is available.");
        return;
    }

    if (!supplementConfirmCheckbox.checked) {
        setMessage(supplementMessage, "Please check Confirm before submitting.");
        return;
    }

    try {
        await apiFetch("/api/document-completion/confirm", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({document_completion_id: currentDocumentRequest.id}),
        });
        currentDocumentRequest = null;
        supplementLetter.classList.add("hidden");
        setMessage(supplementMessage, "", true);
        await loadTimeline();
    } catch (error) {
        setMessage(supplementMessage, error.message);
    }
}

function renderAppointmentLetter(appointment) {
    setMessage(confirmMessage, "");

    if (!appointment) {
        appointmentLetter.classList.add("hidden");
        reminderBanner.classList.add("hidden");
        return;
    }

    appointmentLetter.classList.remove("hidden");
    letterGreeting.textContent = `Dear ${appointment.customer_name},`;
    letterBody.textContent =
        "Agribank respectfully informs you: Your loan application has reached the actual appraisal stage. To ensure the approval process is as quick and smooth as possible, Agribank would like to send the proposed appointment schedule as follows:";
    letterDateTime.textContent = `${formatDisplayDate(appointment.appraisal_date)} at ${appointment.appraisal_time}`;
    letterAddress.textContent = appointment.address;

    letterDocuments.innerHTML = "";
    for (const documentName of appointment.required_documents) {
        const item = document.createElement("li");
        item.textContent = documentName;
        letterDocuments.appendChild(item);
    }

    if (appointment.status === "confirmed") {
        confirmationControls.classList.add("hidden");
        setMessage(confirmMessage, "Appointment confirmed.", true);
    } else {
        confirmationControls.classList.remove("hidden");
        confirmAppointmentCheckbox.checked = false;
    }

    if (appointment.reminder_active) {
        reminderBanner.textContent =
            `Reminder: Your appraisal appointment is scheduled for ${formatDisplayDate(appointment.appraisal_date)}. Please prepare the required documents.`;
        reminderBanner.classList.remove("hidden");
    } else {
        reminderBanner.classList.add("hidden");
    }
}

async function handleAppointmentConfirmation() {
    setMessage(confirmMessage, "");

    if (!currentAppointment) {
        setMessage(confirmMessage, "No appointment is available for confirmation.");
        return;
    }

    if (!confirmAppointmentCheckbox.checked) {
        setMessage(confirmMessage, "Please check Confirm appointment before sending.");
        return;
    }

    try {
        const data = await apiFetch("/api/appraisal-appointments/confirm", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({appointment_id: currentAppointment.id}),
        });
        currentAppointment = data.appointment;
        renderAppointmentLetter(currentAppointment);
        await loadTimeline();
    } catch (error) {
        setMessage(confirmMessage, error.message);
    }
}

function openCompletionModal(notification) {
    pendingCompletion = {
        appointmentId: notification.appointment_id,
        customerName: notification.customer_name,
    };
    completionModalText.textContent =
        `Confirm completion of appraisal for customer ${notification.customer_name}?`;
    completionModal.classList.remove("hidden");
}

function closeCompletionModal() {
    pendingCompletion = null;
    completionModal.classList.add("hidden");
}

async function confirmAppraisalCompletion() {
    if (!pendingCompletion) {
        closeCompletionModal();
        return;
    }

    const appointmentId = pendingCompletion.appointmentId;
    closeCompletionModal();

    try {
        await apiFetch("/api/appraisal-appointments/complete", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({appointment_id: appointmentId}),
        });
        await loadTimeline();
        await loadLoanProfiles();
        await loadDocumentTasks();
    } catch (error) {
        window.alert(error.message);
    }
}

function renderTimeline(container, notifications) {
    container.innerHTML = "";

    if (!notifications.length) {
        container.innerHTML = '<p class="empty-state">No timeline notifications yet.</p>';
        return;
    }

    for (const notification of notifications) {
        const item = document.createElement("article");
        item.className = "timeline-item";

        const line = document.createElement("div");
        line.className = "timeline-entry-line";

        const message = document.createElement("p");
        message.className = "timeline-message";
        message.textContent = notification.message;

        line.appendChild(message);

        if (currentUser.role === "staff" && notification.can_complete_appraisal) {
            const doneButton = document.createElement("button");
            doneButton.className = "done-button";
            doneButton.type = "button";
            doneButton.textContent = "Done";
            doneButton.addEventListener("click", () => {
                openCompletionModal(notification);
            });
            line.appendChild(doneButton);
        }

        const meta = document.createElement("p");
        meta.className = "timeline-meta";
        meta.textContent = `Submitted by ${notification.actor_username} at ${formatTime(notification.created_at)}`;

        item.append(line, meta);
        container.appendChild(item);
    }
}

function formatTime(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
        return value;
    }
    return date.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"});
}

function formatDisplayDate(value) {
    const date = new Date(`${value}T00:00:00`);
    if (Number.isNaN(date.getTime())) {
        return value;
    }
    return date.toLocaleDateString([], {
        weekday: "long",
        year: "numeric",
        month: "long",
        day: "numeric",
    });
}

async function renderWorkspace() {
    if (!currentUser) {
        loginView.classList.remove("hidden");
        workspaceView.classList.add("hidden");
        logoutButton.classList.add("hidden");
        appointmentForm.classList.add("hidden");
        documentCompletionForm.classList.add("hidden");
        loanDecisionForm.classList.add("hidden");
        disbursementForm.classList.add("hidden");
        reminderBanner.classList.add("hidden");
        appointmentLetter.classList.add("hidden");
        supplementLetter.classList.add("hidden");
        decisionLetter.classList.add("hidden");
        stopPolling();
        return;
    }

    loginView.classList.add("hidden");
    workspaceView.classList.remove("hidden");
    logoutButton.classList.remove("hidden");

    const roleName = currentUser.role === "staff" ? "Bank Staff Workspace" : "Customer Workspace";
    roleLabel.textContent = roleName;
    workspaceTitle.textContent =
        currentUser.role === "staff"
            ? "Submit Customer Information"
            : "Timeline Notifications";
    currentUserBadge.textContent = formatUserBadge(currentUser);

    if (currentUser.role === "staff") {
        staffLayout.classList.remove("hidden");
        customerLayout.classList.add("hidden");
        await loadCustomers();
        await loadLoanProfiles();
        await loadDocumentTasks();
        await loadDecisionTasks();
        await loadDisbursementTasks();
    } else {
        staffLayout.classList.add("hidden");
        customerLayout.classList.remove("hidden");
    }

    await refreshWorkspaceData();
    startPolling();
}

async function refreshWorkspaceData() {
    await loadTimeline();
    if (currentUser && currentUser.role === "staff") {
        if (!documentCompletionForm.matches(":focus-within")) {
            await loadDocumentTasks({preserveSelection: true});
        }
        if (!loanDecisionForm.matches(":focus-within")) {
            await loadDecisionTasks({preserveSelection: true});
        }
        if (!disbursementForm.matches(":focus-within")) {
            await loadDisbursementTasks({preserveSelection: true});
        }
    }
    if (currentUser && currentUser.role === "customer") {
        await loadAppointment();
        await loadDocumentRequest();
        await loadLoanDecision();
    }
}

function startPolling() {
    stopPolling();
    pollingHandle = window.setInterval(refreshWorkspaceData, 3000);
}

function stopPolling() {
    if (pollingHandle) {
        window.clearInterval(pollingHandle);
        pollingHandle = null;
    }
}

function logout() {
    currentUser = null;
    currentAppointment = null;
    closeCompletionModal();
    localStorage.removeItem("agribankUser");
    loanForm.reset();
    appointmentForm.reset();
    documentCompletionForm.reset();
    loanDecisionForm.reset();
    closeDisbursementModal();
    renderWorkspace();
}

loginForm.addEventListener("submit", handleLogin);
loanForm.addEventListener("submit", handleLoanSubmit);
appointmentForm.addEventListener("submit", handleAppointmentSubmit);
documentCompletionForm.addEventListener("submit", handleDocumentCompletionSubmit);
loanDecisionForm.addEventListener("submit", handleLoanDecisionSubmit);
documentTaskSelect.addEventListener("change", renderDocumentTask);
logoutButton.addEventListener("click", logout);
confirmAppointmentButton.addEventListener("click", handleAppointmentConfirmation);
supplementConfirmButton.addEventListener("click", handleSupplementConfirmation);
confirmDisbursementButton.addEventListener("click", handleDisbursementConfirmation);
disbursedButton.addEventListener("click", openDisbursementModal);
for (const radio of loanDecisionForm.querySelectorAll('input[name="decision"]')) {
    radio.addEventListener("change", updateDecisionFields);
}
completionNoButton.addEventListener("click", closeCompletionModal);
completionYesButton.addEventListener("click", confirmAppraisalCompletion);
disbursementNoButton.addEventListener("click", closeDisbursementModal);
disbursementYesButton.addEventListener("click", confirmLoanDisbursement);
completionModal.addEventListener("click", (event) => {
    if (event.target === completionModal) {
        closeCompletionModal();
    }
});
disbursementModal.addEventListener("click", (event) => {
    if (event.target === disbursementModal) {
        closeDisbursementModal();
    }
});
selectAllDocuments.addEventListener("change", () => {
    for (const checkbox of documentCheckboxes) {
        checkbox.checked = selectAllDocuments.checked;
    }
});
for (const checkbox of documentCheckboxes) {
    checkbox.addEventListener("change", () => {
        selectAllDocuments.checked = documentCheckboxes.every((item) => item.checked);
    });
}

loadLoginUsers();
renderWorkspace();
