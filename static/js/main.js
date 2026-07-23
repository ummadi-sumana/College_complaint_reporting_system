document.addEventListener("DOMContentLoaded", function () {
    // 1. Sidebar toggling
    const sidebarCollapse = document.getElementById("sidebarCollapse");
    const sidebar = document.getElementById("sidebar");
    if (sidebarCollapse && sidebar) {
        sidebarCollapse.addEventListener("click", function () {
            sidebar.classList.toggle("active");
        });
    }

    // 2. Dark Mode Management
    const themeToggle = document.getElementById("checkboxTheme");
    const currentTheme = localStorage.getItem("theme");

    // Initialize theme
    if (currentTheme) {
        document.documentElement.setAttribute("data-theme", currentTheme);
        if (currentTheme === "dark" && themeToggle) {
            themeToggle.checked = true;
        }
    } else {
        // Fallback to system preference
        if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
            document.documentElement.setAttribute("data-theme", "dark");
            if (themeToggle) themeToggle.checked = true;
        }
    }

    // Theme switch event listener
    if (themeToggle) {
        themeToggle.addEventListener("change", function (e) {
            if (e.target.checked) {
                document.documentElement.setAttribute("data-theme", "dark");
                localStorage.setItem("theme", "dark");
            } else {
                document.documentElement.setAttribute("data-theme", "light");
                localStorage.setItem("theme", "light");
            }
        });
    }

    // 3. Interactive Star Ratings (Feedback)
    const stars = document.querySelectorAll(".rating-stars .fa-star");
    const ratingInput = document.getElementById("rating-input");

    if (stars.length > 0 && ratingInput) {
        stars.forEach(star => {
            star.addEventListener("mouseover", function () {
                const hoverValue = parseInt(this.getAttribute("data-value"));
                highlightStars(hoverValue);
            });

            star.addEventListener("mouseout", function () {
                const currentValue = parseInt(ratingInput.value) || 0;
                highlightStars(currentValue);
            });

            star.addEventListener("click", function () {
                const selectedValue = parseInt(this.getAttribute("data-value"));
                ratingInput.value = selectedValue;
                // Also update the select dropdown if it's there
                const selectElement = document.querySelector("select[name='rating']");
                if (selectElement) {
                    selectElement.value = selectedValue;
                }
                highlightStars(selectedValue);
            });
        });

        function highlightStars(value) {
            stars.forEach(star => {
                const starVal = parseInt(star.getAttribute("data-value"));
                if (starVal <= value) {
                    star.classList.add("active");
                    star.classList.remove("fa-regular");
                    star.classList.add("fa-solid");
                } else {
                    star.classList.remove("active");
                    star.classList.remove("fa-solid");
                    star.classList.add("fa-regular");
                }
            });
        }
        
        // Sync star selection on load if a rating select already has a value
        const initialSelect = document.querySelector("select[name='rating']");
        if (initialSelect && initialSelect.value) {
            ratingInput.value = initialSelect.value;
            highlightStars(parseInt(initialSelect.value));
        }
    }

    // 4. Auto-initialize Bootstrap Tooltips and Toasts
    var toastElList = [].slice.call(document.querySelectorAll('.toast'));
    var toastList = toastElList.map(function (toastEl) {
        var toast = new bootstrap.Toast(toastEl, { delay: 4000 });
        toast.show();
        return toast;
    });

    // 5. QR Code Generator Helper
    const qrcodeContainer = document.getElementById("qrcode");
    if (qrcodeContainer) {
        const text = qrcodeContainer.getAttribute("data-qr-text");
        if (text && typeof QRCode !== 'undefined') {
            new QRCode(qrcodeContainer, {
                text: text,
                width: 128,
                height: 128,
                colorDark: document.documentElement.getAttribute("data-theme") === "dark" ? "#ffffff" : "#0f172a",
                colorLight: "rgba(0,0,0,0)", // transparent background
                correctLevel: QRCode.CorrectLevel.H
            });
        }
    }
});
