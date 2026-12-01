/**
 * Cookie consent + Google Analytics 4 (Consent Mode v2).
 *
 * - Nothing from Google is requested until the visitor clicks "Akceptuję".
 * - The choice is stored in localStorage (key: CONSENT_KEY) and can be changed
 *   any time via an element with id="cookie-settings".
 */
(function () {
  "use strict";

  var GA_ID = "G-6F8DD53RV5";
  var CONSENT_KEY = "consent-v1";
  var gaLoaded = false;

  // Consent Mode v2: default = everything denied.
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = gtag;
  gtag("consent", "default", {
    ad_storage: "denied",
    ad_user_data: "denied",
    ad_personalization: "denied",
    analytics_storage: "denied"
  });

  function readChoice() {
    try {
      var v = JSON.parse(localStorage.getItem(CONSENT_KEY));
      return v && typeof v.analytics === "boolean" ? v : null;
    } catch (e) { return null; }
  }

  function saveChoice(analytics) {
    try {
      localStorage.setItem(CONSENT_KEY, JSON.stringify({ analytics: analytics, ts: Date.now() }));
    } catch (e) { /* storage unavailable – choice lasts for this page view only */ }
  }

  function loadGA() {
    if (gaLoaded) return;
    gaLoaded = true;
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + GA_ID;
    document.head.appendChild(s);
    gtag("js", new Date());
    gtag("config", GA_ID);
  }

  function deleteGaCookies() {
    var hosts = [location.hostname, "." + location.hostname.replace(/^www\./, "")];
    document.cookie.split(";").forEach(function (c) {
      var name = c.split("=")[0].trim();
      if (name === "_ga" || name.indexOf("_ga_") === 0 || name === "_gid") {
        hosts.forEach(function (h) {
          document.cookie = name + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/; domain=" + h;
        });
        document.cookie = name + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
      }
    });
  }

  function apply(analytics) {
    if (analytics) {
      gtag("consent", "update", { analytics_storage: "granted" });
      loadGA();
    } else {
      gtag("consent", "update", { analytics_storage: "denied" });
      deleteGaCookies();
    }
  }

  function closeBanner() {
    var b = document.getElementById("cookie-banner");
    if (b) b.remove();
  }

  function openBanner() {
    if (document.getElementById("cookie-banner")) return;
    var b = document.createElement("div");
    b.id = "cookie-banner";
    b.className = "cookie-banner";
    b.setAttribute("role", "dialog");
    b.setAttribute("aria-label", "Zgoda na pliki cookies");
    b.innerHTML =
      '<p>Używamy plików cookies Google Analytics wyłącznie do anonimowych statystyk odwiedzin – ' +
      'tylko za Twoją zgodą. Możesz ją w każdej chwili zmienić. ' +
      '<a href="polityka-prywatnosci.html">Polityka prywatności</a></p>' +
      '<div class="cookie-banner__actions">' +
      '<button type="button" class="cookie-btn" data-consent="reject">Odrzucam</button>' +
      '<button type="button" class="cookie-btn" data-consent="accept">Akceptuję</button>' +
      '</div>';
    b.addEventListener("click", function (e) {
      var choice = e.target && e.target.getAttribute("data-consent");
      if (!choice) return;
      var analytics = choice === "accept";
      saveChoice(analytics);
      apply(analytics);
      closeBanner();
    });
    document.body.appendChild(b);
  }

  function init() {
    var choice = readChoice();
    if (choice) apply(choice.analytics); else openBanner();

    document.addEventListener("click", function (e) {
      var t = e.target && e.target.closest && e.target.closest("#cookie-settings");
      if (t) { e.preventDefault(); openBanner(); }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
