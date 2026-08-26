// Teaser lightbox + "Show All News" toggle. No dependencies.
(function () {
  "use strict";

  function initLightbox() {
    var modal = document.querySelector(".teaser-modal");
    if (!modal) return;

    var image = modal.querySelector(".teaser-modal-content img");
    var closeBtn = modal.querySelector(".teaser-modal-close");
    var backdrop = modal.querySelector(".teaser-modal-bg");

    function open(src, alt) {
      image.src = src;
      image.alt = alt || "";
      modal.classList.add("is-open");
      document.documentElement.style.overflow = "hidden";
    }

    function close() {
      modal.classList.remove("is-open");
      document.documentElement.style.overflow = "";
      image.removeAttribute("src");
    }

    document.querySelectorAll(".publication-image").forEach(function (el) {
      el.addEventListener("click", function () {
        var src = el.getAttribute("data-teaser");
        var img = el.querySelector("img");
        if (src) open(src, img ? img.alt : "");
      });
    });

    if (closeBtn) closeBtn.addEventListener("click", close);
    if (backdrop) backdrop.addEventListener("click", close);
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") close();
    });
  }

  function initNewsToggle() {
    var button = document.getElementById("toggle-news-btn");
    var list = document.getElementById("news-list");
    if (!button || !list) return;

    // Nothing to expand — hide the control entirely.
    if (!list.querySelector(".is-hidden-news")) {
      button.style.display = "none";
      return;
    }

    var label = button.querySelector(".toggle-label");
    button.addEventListener("click", function () {
      var expanded = list.classList.toggle("show-all");
      button.classList.toggle("expanded", expanded);
      button.setAttribute("aria-expanded", expanded ? "true" : "false");
      if (label) label.textContent = expanded ? "Show Less" : "Show All News";
    });
  }

  // "Home" returns to the top of the page instead of reloading it. The href
  // stays a real link so the nav still works with JS off.
  function initHomeLink() {
    var home = document.querySelector('.site-nav a[href="index.html"]');
    if (!home) return;

    home.addEventListener("click", function (event) {
      event.preventDefault();
      // No explicit behavior: CSS scroll-behavior decides, so a visitor who
      // asked for reduced motion gets an instant jump.
      window.scrollTo({ top: 0 });
      if (window.location.hash) {
        history.replaceState(null, "", window.location.pathname + window.location.search);
      }
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initLightbox();
    initNewsToggle();
    initHomeLink();
  });
})();
