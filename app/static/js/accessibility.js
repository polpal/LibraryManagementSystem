document.addEventListener("DOMContentLoaded", function () {
    const FONT_SIZE_KEY = "lms_font_size";

    const DEFAULT_FONT_SIZE = 100;
    const MIN_FONT_SIZE = 90;
    const MAX_FONT_SIZE = 150;
    const FONT_STEP = 10;

    const fontDecrease = document.getElementById("fontDecrease");
    const fontReset = document.getElementById("fontReset");
    const fontIncrease = document.getElementById("fontIncrease");

    let currentFontSize = DEFAULT_FONT_SIZE;

    // Restore saved font size
    try {
        const savedFontSize = Number(localStorage.getItem(FONT_SIZE_KEY));

        if (
            Number.isFinite(savedFontSize) &&
            savedFontSize >= MIN_FONT_SIZE &&
            savedFontSize <= MAX_FONT_SIZE
        ) {
            currentFontSize = savedFontSize;
        }
    } catch (error) {
        console.warn("Unable to read font size preference.", error);
    }

    function applyFontSize() {
        document.documentElement.style.fontSize = `${currentFontSize}%`;

        if (fontDecrease) {
            fontDecrease.disabled = currentFontSize <= MIN_FONT_SIZE;
        }

        if (fontIncrease) {
            fontIncrease.disabled = currentFontSize >= MAX_FONT_SIZE;
        }

        try {
            localStorage.setItem(FONT_SIZE_KEY, String(currentFontSize));
        } catch (error) {
            console.warn("Unable to save font size preference.", error);
        }
    }

    if (fontDecrease) {
        fontDecrease.addEventListener("click", function () {
            currentFontSize = Math.max(MIN_FONT_SIZE, currentFontSize - FONT_STEP);

            applyFontSize();
        });
    }

    if (fontReset) {
        fontReset.addEventListener("click", function () {
            currentFontSize = DEFAULT_FONT_SIZE;

            applyFontSize();
        });
    }

    if (fontIncrease) {
        fontIncrease.addEventListener("click", function () {
            currentFontSize = Math.min(MAX_FONT_SIZE, currentFontSize + FONT_STEP);

            applyFontSize();
        });
    }

    // Apply saved or default font size
    applyFontSize();

    /* =====================================
       Dark / Light Mode
    ===================================== */

    const THEME_KEY = "lms_theme";

    const themeToggle = document.getElementById("themeToggle");
    const themeIcon = document.getElementById("themeIcon");

    const moonIcon = `
        <svg width="20" height="20"
             viewBox="0 0 24 24"
             fill="none"
             stroke="currentColor"
             stroke-width="2"
             stroke-linecap="round"
             stroke-linejoin="round">

            <path d="M20.9 13.35A9 9 0 0 1
                     10.65 3.1 9 9 0 1 0
                     20.9 13.35Z"/>

        </svg>
    `;

    const sunIcon = `
        <svg width="20" height="20"
             viewBox="0 0 24 24"
             fill="none"
             stroke="currentColor"
             stroke-width="2"
             stroke-linecap="round"
             stroke-linejoin="round">

            <circle cx="12" cy="12" r="4"/>

            <path d="M12 2v2"/>
            <path d="M12 20v2"/>
            <path d="M2 12h2"/>
            <path d="M20 12h2"/>
            <path d="m4.93 4.93 1.42 1.42"/>
            <path d="m17.65 17.65 1.42 1.42"/>
            <path d="m4.93 19.07 1.42-1.42"/>
            <path d="m17.65 6.35 1.42-1.42"/>

        </svg>
    `;

    let currentTheme = document.documentElement.getAttribute("data-bs-theme");

    if (currentTheme !== "dark") {
        currentTheme = "light";
    }

    function applyTheme() {
        document.documentElement.setAttribute("data-bs-theme", currentTheme);
        document.documentElement.classList.toggle("dark", currentTheme === "dark");

        if (themeIcon) {
            themeIcon.innerHTML = currentTheme === "dark" ? sunIcon : moonIcon;
        }

        if (themeToggle) {
            const label =
                currentTheme === "dark"
                    ? themeToggle.dataset.lightLabel
                    : themeToggle.dataset.darkLabel;

            themeToggle.setAttribute("title", label);
            themeToggle.setAttribute("aria-label", label);
        }

        try {
            localStorage.setItem(THEME_KEY, currentTheme);
        } catch (error) {
            console.warn("Unable to save theme preference.", error);
        }
    }

    if (themeToggle) {
        themeToggle.addEventListener("click", function () {
            currentTheme = currentTheme === "dark" ? "light" : "dark";

            applyTheme();
        });
    }

    // Synchronize icon with the restored theme
    applyTheme();
});
