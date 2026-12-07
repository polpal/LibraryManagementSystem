console.log("Library Management System JavaScript loaded.");

$(document).ready(function () {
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
    // Common DataTables initializer
    // =========================

    $(".library-table, #booksTable, #issuedBooksTable, #usersTable, #membersTable").each(
        function () {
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
        },
    );
});
