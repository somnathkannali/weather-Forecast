const contactForm = document.getElementById("contact-form");
const contactSuccess = document.getElementById("contact-success");

if (contactForm) {
    contactForm.addEventListener("submit", (e) => {
        e.preventDefault();
        contactForm.classList.add("hidden");
        contactSuccess.classList.remove("hidden");
    });
}
