console.log("Library Management System JavaScript loaded.");

// =========================
// DataTables language configurations
// =========================

const dataTableLanguages = {
    en: {
        emptyTable: "No records available.",
        zeroRecords: "No matching records found.",
        info: "Showing _START_ to _END_ of _TOTAL_ entries",
        infoEmpty: "Showing 0 to 0 of 0 entries",
        infoFiltered: "(filtered from _MAX_ total entries)",
        lengthMenu: "Show _MENU_ entries",
        loadingRecords: "Loading...",
        processing: "Processing...",
        search: "Search:",
        paginate: {
            first: "First",
            last: "Last",
            next: "Next",
            previous: "Previous",
        },
        aria: {
            orderable: "Order by this column",
            orderableReverse: "Reverse order this column",
            orderableRemove: "Remove ordering for this column",
        },
    },

    bn: {
        emptyTable: "কোনো রেকর্ড পাওয়া যায়নি।",
        zeroRecords: "কোনো মিলযুক্ত রেকর্ড পাওয়া যায়নি।",
        info: "মোট _TOTAL_টি রেকর্ডের মধ্যে _START_ থেকে _END_ দেখানো হচ্ছে",
        infoEmpty: "কোনো রেকর্ড দেখানো হচ্ছে না",
        infoFiltered: "(মোট _MAX_টি রেকর্ড থেকে ফিল্টার করা হয়েছে)",
        lengthMenu: "_MENU_টি রেকর্ড দেখান",
        loadingRecords: "লোড হচ্ছে...",
        processing: "প্রক্রিয়াকরণ চলছে...",
        search: "অনুসন্ধান:",
        paginate: {
            first: "প্রথম",
            last: "শেষ",
            next: "পরবর্তী",
            previous: "পূর্ববর্তী",
        },
        aria: {
            orderable: "এই কলাম অনুযায়ী সাজান",
            orderableReverse: "এই কলামের বিপরীত ক্রমে সাজান",
            orderableRemove: "এই কলামের সাজানোর ক্রম সরান",
        },
    },

    hi: {
        emptyTable: "कोई रिकॉर्ड उपलब्ध नहीं है।",
        zeroRecords: "कोई मेल खाता रिकॉर्ड नहीं मिला।",
        info: "कुल _TOTAL_ रिकॉर्ड में से _START_ से _END_ तक दिखाए जा रहे हैं",
        infoEmpty: "कोई रिकॉर्ड नहीं दिखाया जा रहा है",
        infoFiltered: "(कुल _MAX_ रिकॉर्ड में से फ़िल्टर किए गए)",
        lengthMenu: "_MENU_ रिकॉर्ड दिखाएँ",
        loadingRecords: "लोड हो रहा है...",
        processing: "प्रक्रिया जारी है...",
        search: "खोजें:",
        paginate: {
            first: "प्रथम",
            last: "अंतिम",
            next: "अगला",
            previous: "पिछला",
        },
        aria: {
            orderable: "इस कॉलम के अनुसार क्रमबद्ध करें",
            orderableReverse: "इस कॉलम का क्रम उलटें",
            orderableRemove: "इस कॉलम का क्रम हटाएँ",
        },
    },
};

// =========================
// DataTables language selector
// =========================

function getDataTableLanguage() {
    const language = document.documentElement.lang;

    return Object.hasOwn(dataTableLanguages, language)
        ? dataTableLanguages[language]
        : dataTableLanguages.en;
}

// =========================
// Table-specific message translations
// =========================

const tableMessageTranslations = {
    "No books are currently available.": {
        bn: "বর্তমানে কোনো বই উপলব্ধ নেই।",
        hi: "वर्तमान में कोई पुस्तक उपलब्ध नहीं है।",
    },

    "No matching books found.": {
        bn: "অনুসন্ধানের সঙ্গে মেলে এমন কোনো বই পাওয়া যায়নি।",
        hi: "कोई मेल खाती पुस्तक नहीं मिली।",
    },

    "No books are currently issued.": {
        bn: "বর্তমানে কোনো বই ইস্যু করা নেই।",
        hi: "वर्तमान में कोई पुस्तक जारी नहीं है।",
    },

    "No matching issued books found.": {
        bn: "অনুসন্ধানের সঙ্গে মেলে এমন কোনো ইস্যু করা বই পাওয়া যায়নি।",
        hi: "कोई मेल खाती जारी पुस्तक नहीं मिली।",
    },

    "No users are currently available.": {
        bn: "বর্তমানে কোনো ব্যবহারকারী নেই।",
        hi: "वर्तमान में कोई उपयोगकर्ता उपलब्ध नहीं है।",
    },

    "No matching users found.": {
        bn: "অনুসন্ধানের সঙ্গে মেলে এমন কোনো ব্যবহারকারী পাওয়া যায়নি।",
        hi: "कोई मेल खाता उपयोगकर्ता नहीं मिला।",
    },

    "No members are currently available.": {
        bn: "বর্তমানে কোনো সদস্য নেই।",
        hi: "वर्तमान में कोई सदस्य उपलब्ध नहीं है।",
    },

    "No matching members found.": {
        bn: "অনুসন্ধানের সঙ্গে মেলে এমন কোনো সদস্য পাওয়া যায়নি।",
        hi: "कोई मेल खाता सदस्य नहीं मिला।",
    },

    "No matching borrowing records found.": {
        bn: "অনুসন্ধানের সঙ্গে মেলে এমন কোনো ধার নেওয়ার রেকর্ড পাওয়া যায়নি।",
        hi: "कोई मेल खाता उधार रिकॉर्ड नहीं मिला।",
    },

    "No matching report records found.": {
        bn: "অনুসন্ধানের সঙ্গে মেলে এমন কোনো রিপোর্ট রেকর্ড পাওয়া যায়নি।",
        hi: "कोई मेल खाता रिपोर्ट रिकॉर्ड नहीं मिला।",
    },

    "No discard requests available.": {
        bn: "কোনো বাতিলকরণের আবেদন নেই।",
        hi: "कोई पुस्तक निष्कासन अनुरोध उपलब्ध नहीं है।",
    },

    "No matching discard requests found.": {
        bn: "অনুসন্ধানের সঙ্গে মেলে এমন কোনো বাতিলকরণের আবেদন পাওয়া যায়নি।",
        hi: "कोई मेल खाता पुस्तक निष्कासन अनुरोध नहीं मिला।",
    },

    "No recent transactions found.": {
        bn: "কোনো সাম্প্রতিক লেনদেন পাওয়া যায়নি।",
        hi: "कोई हाल का लेनदेन नहीं मिला।",
    },
};

// =========================
// Table-specific message translator
// =========================

function translateTableMessage(message) {
    const language = document.documentElement.lang;

    return tableMessageTranslations[message]?.[language] ?? message;
}

// =========================
// Table-specific configurations
// =========================

const tableConfigs = {
    booksTable: {
        order: [[2, "asc"]],
        emptyTable: "No books are currently available.",
        zeroRecords: "No matching books found.",
    },

    issuedBooksTable: {
        emptyTable: "No books are currently issued.",
        zeroRecords: "No matching issued books found.",
    },

    usersTable: {
        order: [[2, "asc"]],
        emptyTable: "No users are currently available.",
        zeroRecords: "No matching users found.",
    },

    membersTable: {
        order: [[2, "asc"]],
        emptyTable: "No members are currently available.",
        zeroRecords: "No matching members found.",
    },

    myBooksTable: {
        order: [[1, "desc"]],
        zeroRecords: "No matching borrowing records found.",
    },

    reportsTable: {
        order: [],
        zeroRecords: "No matching report records found.",
    },
    discardRequestsTable: {
        order: [[0, "desc"]],
        emptyTable: "No discard requests available.",
        zeroRecords: "No matching discard requests found.",
    },

    recentActivityTable: {
        order: [],
        paging: false,
        searching: false,
        info: false,
        lengthChange: false,
        emptyTable: "No recent transactions found.",
    },
};

// =========================
// Reusable DataTables initializer
// =========================

function initializeLibraryTables(container = document) {
    $(container)
        .find(".library-table, #booksTable, #issuedBooksTable, #usersTable, #membersTable")
        .each(function () {
            const table = $(this);

            // Prevent duplicate initialization
            if ($.fn.dataTable.isDataTable(this)) {
                return;
            }

            // Retrieve table-specific configuration
            const config = tableConfigs[this.id] || {};

            // Initialize DataTables
            table.DataTable({
                pageLength: 10,

                lengthMenu: [10, 25, 50, 100],

                order: config.order || [[0, "asc"]],

                paging: config.paging ?? true,

                searching: config.searching ?? true,

                info: config.info ?? true,

                lengthChange: config.lengthChange ?? true,

                language: {
                    ...getDataTableLanguage(),

                    emptyTable:
                        table.attr("data-empty-message") ||
                        translateTableMessage(config.emptyTable) ||
                        getDataTableLanguage().emptyTable,

                    zeroRecords:
                        translateTableMessage(config.zeroRecords) ||
                        getDataTableLanguage().zeroRecords,
                },
            });
        });
}

// =========================
// Reusable DataTables destroyer
// =========================

function destroyLibraryTables(container = document) {
    $(container)
        .find("table")
        .each(function () {
            if ($.fn.dataTable.isDataTable(this)) {
                $(this).DataTable().destroy();
            }
        });
}

// =========================
// Initialize application on page load
// =========================

$(document).ready(function () {
    initializeLibraryTables();

    // Initialize discard request page
    if (document.getElementById("discardRequestsTable")) {
        initializeDiscardRequests();
    }

    // Register dashboard Socket.IO listener
    if (typeof socket !== "undefined" && document.getElementById("dashboard-statistics")) {
        socket.on("dashboard_updated", function () {
            console.log("Dashboard update notification received.");

            refreshDashboard();
        });
    }

    // Register Books Socket.IO listener
    if (typeof socket !== "undefined" && document.getElementById("booksTable")) {
        socket.on("books_updated", function () {
            console.log("Books update notification received.");

            refreshBooksTable();
        });
    }
});

// =========================
// AJAX dashboard refresh
// =========================

let dashboardRefreshInProgress = false;
let dashboardRefreshPending = false;

async function refreshDashboard() {
    const statisticsContainer = document.getElementById("dashboard-statistics");

    const recentActivityContainer = document.getElementById("dashboard-recent-activity");

    // Run only on the dashboard page
    if (!statisticsContainer || !recentActivityContainer) {
        return;
    }

    // Queue another refresh if one is already running
    if (dashboardRefreshInProgress) {
        dashboardRefreshPending = true;
        return;
    }
    const refreshUrl = statisticsContainer.dataset.refreshUrl;
    dashboardRefreshInProgress = true;
    dashboardRefreshPending = false;

    try {
        const response = await fetch(refreshUrl, {
            method: "GET",
            headers: {
                Accept: "application/json",
            },
            cache: "no-store",
        });

        if (response.redirected) {
            window.location.assign(response.url);
            return;
        }

        if (!response.ok) {
            throw new Error(`Dashboard refresh failed: ${response.status}`);
        }

        const data = await response.json();

        // Validate the response
        if (typeof data.statistics !== "string" || typeof data.recent_activity !== "string") {
            throw new Error("Invalid dashboard refresh response");
        }

        // Destroy existing DataTables
        destroyLibraryTables(recentActivityContainer);

        // Update dashboard statistics
        statisticsContainer.innerHTML = data.statistics;

        // Update recent transactions
        recentActivityContainer.innerHTML = data.recent_activity;

        // Reinitialize DataTables
        initializeLibraryTables(recentActivityContainer);

        console.log("Dashboard refreshed successfully.");
    } catch (error) {
        console.error("Unable to refresh dashboard:", error);
    } finally {
        // Release the refresh lock
        dashboardRefreshInProgress = false;

        // Process any pending refresh request
        if (dashboardRefreshPending) {
            dashboardRefreshPending = false;
            refreshDashboard();
        }
    }
}

// =========================
// AJAX Books table refresh
// =========================

let booksRefreshInProgress = false;
let booksRefreshPending = false;

async function refreshBooksTable() {
    const tableElement = document.getElementById("booksTable");

    // Run only on the Books page
    if (!tableElement) {
        return;
    }

    if (!$.fn.dataTable.isDataTable(tableElement)) {
        return;
    }

    // Queue another refresh if one is already running
    if (booksRefreshInProgress) {
        booksRefreshPending = true;
        return;
    }

    const refreshUrl = tableElement.dataset.refreshUrl;

    if (!refreshUrl) {
        return;
    }

    booksRefreshInProgress = true;
    booksRefreshPending = false;

    try {
        const response = await fetch(refreshUrl, {
            method: "GET",
            headers: {
                Accept: "text/html",
            },
            cache: "no-store",
        });

        if (response.redirected) {
            window.location.assign(response.url);
            return;
        }

        if (!response.ok) {
            throw new Error(`Books refresh failed: ${response.status}`);
        }

        const html = await response.text();

        // Parse the returned table rows
        const temporaryBody = document.createElement("tbody");

        temporaryBody.innerHTML = html;

        const newRows = Array.from(temporaryBody.children);

        const expectedColumns = tableElement.tHead.rows[0].cells.length;

        // Validate rows before replacing existing data
        if (temporaryBody.textContent.trim() !== "" && newRows.length === 0) {
            throw new Error("Invalid Books refresh response.");
        }

        if (newRows.some((row) => row.tagName !== "TR" || row.cells.length !== expectedColumns)) {
            throw new Error("Invalid Books table structure.");
        }

        const dataTable = $(tableElement).DataTable();

        // Remember the current page
        const currentPage = dataTable.page();

        // Replace table data
        dataTable.clear();

        dataTable.rows.add(newRows);

        // Preserve search, sorting and page length
        dataTable.draw(false);

        // Restore the page if it still exists
        const pageInfo = dataTable.page.info();

        const targetPage = Math.min(currentPage, Math.max(0, pageInfo.pages - 1));

        dataTable.page(targetPage).draw("page");

        console.log("Books table refreshed successfully.");
    } catch (error) {
        console.error("Unable to refresh Books table:", error);
    } finally {
        booksRefreshInProgress = false;

        // Process any pending refresh request
        if (booksRefreshPending) {
            booksRefreshPending = false;

            refreshBooksTable();
        }
    }
}

// =========================
// Initialize Discard Requests
// =========================

function initializeDiscardRequests() {
    const tableElement = document.getElementById("discardRequestsTable");

    if (!tableElement) {
        return;
    }

    initializeDiscardStatusFilter();
    initializeViewDiscardModal();
    initializeApproveDiscardModal();
    initializeRejectDiscardModal();

    console.log("Discard requests page initialized successfully.");
}

// =========================
// Discard Request Status Filter
// =========================

function initializeDiscardStatusFilter() {
    const tableElement = document.getElementById("discardRequestsTable");

    const statusFilter = document.getElementById("discardStatusFilter");

    if (!tableElement || !statusFilter) {
        return;
    }

    if (!$.fn.dataTable.isDataTable(tableElement)) {
        return;
    }

    const dataTable = $(tableElement).DataTable();

    // Request Status column index
    const statusColumnIndex = 6;

    statusFilter.addEventListener("change", function () {
        const selectedStatus = this.value;

        const escapedStatus = $.fn.dataTable.util.escapeRegex(selectedStatus);

        const searchValue = selectedStatus ? "^\\s*" + escapedStatus + "\\s*$" : "";

        dataTable.column(statusColumnIndex).search(searchValue, true, false).draw();
    });
}

// =========================
// Reusable Text Content Setter
// =========================

function setDiscardText(elementId, value) {
    const element = document.getElementById(elementId);

    if (element) {
        element.textContent = value || "-";
    }
}

// =========================
// View Discard Request Modal
// =========================

function initializeViewDiscardModal() {
    const modal = document.getElementById("viewDiscardModal");

    if (!modal) {
        return;
    }

    modal.addEventListener("show.bs.modal", function (event) {
        const button = event.relatedTarget;

        if (!button) {
            event.preventDefault();
            return;
        }

        const data = button.dataset;

        // Book Information
        setDiscardText("viewRequestId", data.requestId);
        setDiscardText("viewAccession", data.accession);
        setDiscardText("viewBookName", data.bookName);
        setDiscardText("viewPreviousStatus", data.previousStatus);
        setDiscardText("viewCurrentStatus", data.currentStatus);

        // Request Information
        setDiscardText("viewRequestedBy", data.requestedBy);
        setDiscardText("viewRequestedAt", data.requestedAt);
        setDiscardText("viewReason", data.reason);

        // Review Information
        setDiscardText("viewReviewedBy", data.reviewedBy);
        setDiscardText("viewReviewedAt", data.reviewedAt);
        setDiscardText("viewAuthorityReference", data.authorityReference);
        setDiscardText("viewReviewRemarks", data.reviewRemarks);

        // Request Status Badge
        const statusBadge = document.getElementById("viewRequestStatus");

        const statusColors = {
            Pending: "warning",
            Approved: "success",
            Rejected: "danger",
        };

        if (statusBadge) {
            const color = statusColors[data.requestStatus] || "secondary";

            statusBadge.className = `badge text-bg-${color}`;

            statusBadge.textContent = data.requestStatus || "-";
        }
    });
}

// =========================
// Approve Discard Request Modal
// =========================

function initializeApproveDiscardModal() {
    const modal = document.getElementById("approveDiscardModal");

    const form = document.getElementById("approveDiscardForm");

    // Approval modal is available only to Admin
    if (!modal || !form) {
        return;
    }

    modal.addEventListener("show.bs.modal", function (event) {
        const button = event.relatedTarget;

        // Clear previous form data
        form.reset();
        form.removeAttribute("action");

        if (!button || !button.dataset.actionUrl) {
            event.preventDefault();
            return;
        }

        const data = button.dataset;

        // Set approval URL dynamically
        form.action = data.actionUrl;

        // Populate request information
        setDiscardText("approveRequestId", data.requestId);
        setDiscardText("approveAccession", data.accession);
        setDiscardText("approveBookName", data.bookName);
        setDiscardText("approveRequestedBy", data.requestedBy);
        setDiscardText("approveReason", data.reason);
    });

    // Focus on authority reference after modal opens
    modal.addEventListener("shown.bs.modal", function () {
        const authorityField = form.querySelector('[name="authority_reference"]');

        if (authorityField) {
            authorityField.focus();
        }
    });

    // Clear form when modal closes
    modal.addEventListener("hidden.bs.modal", function () {
        form.reset();
        form.removeAttribute("action");
    });

    // Prevent submission without a valid action
    form.addEventListener("submit", function (event) {
        if (!form.getAttribute("action")) {
            event.preventDefault();

            console.error("Approval URL is missing.");
        }
    });
}

// =========================
// Reject Discard Request Modal
// =========================

function initializeRejectDiscardModal() {
    const modal = document.getElementById("rejectDiscardModal");

    const form = document.getElementById("rejectDiscardForm");

    // Rejection modal is available only to Admin
    if (!modal || !form) {
        return;
    }

    modal.addEventListener("show.bs.modal", function (event) {
        const button = event.relatedTarget;

        // Clear previous form data
        form.reset();
        form.removeAttribute("action");

        if (!button || !button.dataset.actionUrl) {
            event.preventDefault();
            return;
        }

        const data = button.dataset;

        // Set rejection URL dynamically
        form.action = data.actionUrl;

        // Populate request information
        setDiscardText("rejectRequestId", data.requestId);
        setDiscardText("rejectAccession", data.accession);
        setDiscardText("rejectBookName", data.bookName);
        setDiscardText("rejectRequestedBy", data.requestedBy);
        setDiscardText("rejectReason", data.reason);
    });

    // Focus on remarks after modal opens
    modal.addEventListener("shown.bs.modal", function () {
        const remarksField = form.querySelector('[name="remarks"]');

        if (remarksField) {
            remarksField.focus();
        }
    });

    // Clear form when modal closes
    modal.addEventListener("hidden.bs.modal", function () {
        form.reset();
        form.removeAttribute("action");
    });

    // Prevent submission without a valid action
    form.addEventListener("submit", function (event) {
        if (!form.getAttribute("action")) {
            event.preventDefault();

            console.error("Rejection URL is missing.");
        }
    });
}

document.addEventListener("DOMContentLoaded", function () {
    const confirmCheckbox = document.getElementById("confirm_deletion");

    const deleteButton = document.getElementById("permanentDeleteBtn");

    if (!confirmCheckbox || !deleteButton) {
        return;
    }

    function updateDeleteButton() {
        deleteButton.disabled = !confirmCheckbox.checked;
    }

    confirmCheckbox.addEventListener("change", updateDeleteButton);

    updateDeleteButton();
});
