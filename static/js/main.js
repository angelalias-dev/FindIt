
document.addEventListener("DOMContentLoaded", function () {

    // MOBILE NAVIGATION
    const menuToggle = document.getElementById("menuToggle");
    const navLinks = document.getElementById("navLinks");

    if (menuToggle && navLinks) {
        menuToggle.addEventListener("click", function () {
            navLinks.classList.toggle("show");
        });
    }


    // DISMISS FLASH MESSAGES
    document.querySelectorAll(".flash-close").forEach(function (button) {
        button.addEventListener("click", function () {
            const message = button.closest(".flash-message");

            if (message) {
                message.remove();
            }
        });
    });


    // IMAGE PREVIEW
    const imageInput = document.getElementById("image");
    const imagePreview = document.getElementById("imagePreview");

    if (imageInput && imagePreview) {

        imageInput.addEventListener("change", function () {

            imagePreview.innerHTML = "";

            const file = imageInput.files[0];

            if (!file) {
                return;
            }

            const allowedTypes = [
                "image/jpeg",
                "image/png",
                "image/webp"
            ];

            if (!allowedTypes.includes(file.type)) {
                alert("Please select a JPG, PNG or WEBP image.");
                imageInput.value = "";
                return;
            }

            if (file.size > 5 * 1024 * 1024) {
                alert("Image size must be less than 5 MB.");
                imageInput.value = "";
                return;
            }

            const preview = document.createElement("img");
            preview.src = URL.createObjectURL(file);
            preview.alt = "Selected image preview";

            imagePreview.appendChild(preview);

        });
    }


    // PREVENT FUTURE DATES
    const dateInput = document.getElementById("item_date");

    if (dateInput) {
        const today = new Date();
        const localDate = new Date(
            today.getTime() - today.getTimezoneOffset() * 60000
        ).toISOString().split("T")[0];

        dateInput.max = localDate;
    }

});
