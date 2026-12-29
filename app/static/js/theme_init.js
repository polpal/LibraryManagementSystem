(function () {
    let theme = "light";

    try {
        const savedTheme = localStorage.getItem("lms_theme");

        if (savedTheme === "light" || savedTheme === "dark") {
            theme = savedTheme;
        }
    } catch (error) {
        console.warn("Unable to restore theme preference.", error);
    }

    document.documentElement.setAttribute("data-bs-theme", theme);
    document.documentElement.classList.toggle("dark", theme === "dark");
})();
