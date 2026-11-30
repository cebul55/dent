(function () {
  "use strict";

  /** Add .scrolled to <body> once the page is scrolled down */
  function toggleScrolled() {
    const header = document.querySelector("#header");
    if (!header || !header.classList.contains("sticky-top")) return;
    document.body.classList.toggle("scrolled", window.scrollY > 100);
  }
  document.addEventListener("scroll", toggleScrolled);
  window.addEventListener("load", toggleScrolled);

  /** Mobile nav toggle */
  const navToggle = document.querySelector(".mobile-nav-toggle");

  function toggleMobileNav() {
    const active = document.body.classList.toggle("mobile-nav-active");
    navToggle.classList.toggle("bi-list", !active);
    navToggle.classList.toggle("bi-x", active);
    navToggle.setAttribute("aria-expanded", String(active));
  }
  if (navToggle) {
    navToggle.addEventListener("click", toggleMobileNav);
    navToggle.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        toggleMobileNav();
      }
    });
  }
  document.querySelectorAll("#navmenu a").forEach((link) => {
    link.addEventListener("click", () => {
      if (document.body.classList.contains("mobile-nav-active")) toggleMobileNav();
    });
  });

  /** Scroll-to-top button */
  const scrollTop = document.querySelector(".scroll-top");
  function toggleScrollTop() {
    if (scrollTop) scrollTop.classList.toggle("active", window.scrollY > 100);
  }
  if (scrollTop) {
    scrollTop.addEventListener("click", (e) => {
      e.preventDefault();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }
  window.addEventListener("load", toggleScrollTop);
  document.addEventListener("scroll", toggleScrollTop);

  /** Phone clicks -> GA4 event (sent only if the visitor accepted cookies; gtag is defined in consent.js) */
  document.querySelectorAll('a[href^="tel:"]').forEach((a) => {
    a.addEventListener("click", () => {
      if (typeof gtag === "function") {
        gtag("event", "phone_click", { link_location: a.classList.contains("call-fab") ? "sticky" : "page" });
      }
    });
  });

  /** Swiper sliders */
  window.addEventListener("load", () => {
    if (typeof Swiper === "undefined") return;
    document.querySelectorAll(".init-swiper").forEach((el) => {
      const config = JSON.parse(el.querySelector(".swiper-config").textContent.trim());
      new Swiper(el, config);
    });
  });

  /** Contact forms (EmailJS) */
  if (typeof emailjs !== "undefined") {
    emailjs.init({ publicKey: "bE1GsxcTrQshuRZA7" });
  }

  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function validate(form) {
    const val = (n) => (form.querySelector('[name="' + n + '"]') || { value: "" }).value.trim();
    if (!val("from_name") || !val("reply_to") || !val("message")) {
      showPopup("Proszę wypełnić wszystkie pola.");
      return false;
    }
    if (!EMAIL_RE.test(val("reply_to"))) {
      showPopup("Proszę wprowadzić poprawny adres email.");
      return false;
    }
    return true;
  }

  function submitMail(event) {
    event.preventDefault();
    const form = event.target;
    if (!validate(form)) return;

    // Honeypot: real visitors never fill this field. Pretend success to bots.
    const trap = form.querySelector('[name="website"]');
    if (trap && trap.value) {
      showPopup("Wiadomość została wysłana, niedługo się z Tobą skontaktujemy.");
      form.reset();
      return;
    }

    const buttons = form.querySelectorAll('[type="submit"]');
    buttons.forEach((b) => b.setAttribute("disabled", true));
    emailjs
      .sendForm("default_service", "template_212ue69", form)
      .then(
        () => {
          showPopup("Wiadomość została wysłana, niedługo się z Tobą skontaktujemy.");
          form.reset();
        },
        () => showPopup("Nie udało się wysłać wiadomości. Spróbuj ponownie za momencik.")
      )
      .finally(() => buttons.forEach((b) => b.removeAttribute("disabled")));
  }

  document.querySelectorAll("#contact-form, #contact-form-big").forEach((form) => {
    form.addEventListener("submit", submitMail);
  });

  function showPopup(message) {
    const popup = document.createElement("div");
    popup.className = "popup-container";
    popup.setAttribute("role", "status");
    const text = document.createElement("span");
    text.textContent = message;
    const close = document.createElement("button");
    close.type = "button";
    close.className = "popup-close-btn";
    close.setAttribute("aria-label", "Zamknij");
    close.textContent = "×";
    close.addEventListener("click", () => popup.remove());
    popup.append(text, close);
    document.body.appendChild(popup);
    setTimeout(() => popup.remove(), 5000);
  }
})();
