console.log("Library Management System JavaScript loaded.");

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
                    emptyTable:
                        table.attr("data-empty-message") ||
                        config.emptyTable ||
                        "No records available.",

                    zeroRecords: config.zeroRecords || "No matching records found.",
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

    // Register dashboard Socket.IO listener
    if (typeof socket !== "undefined" && document.getElementById("dashboard-statistics")) {
        socket.on("dashboard_updated", function () {
            console.log("Dashboard update notification received.");

            refreshDashboard();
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
