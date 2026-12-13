/* ============================================================
   app.js · 交互层
   导航汉堡、体验账号下拉、data-once 防重复提交、
   站内链接与表单提交触发加载动画（若 cozy.js 存在）。
   ============================================================ */
(function () {
  "use strict";
  var W = window.Warm;

  function triggerLoader() {
    if (window.Cozy && typeof window.Cozy.show === "function" && !window.Cozy.persistent) {
      window.Cozy.show();
    }
  }

  W.ready(function () {
    // 导航汉堡
    var toggle = W.qs(".nav-toggle");
    var nav = W.qs(".main-nav");
    W.on(toggle, "click", function () {
      if (nav) {
        nav.classList.toggle("open");
      }
    });

    // 体验账号下拉
    W.qsa("[data-dropdown]").forEach(function (box) {
      var btn = box.querySelector(".dropdown-toggle");
      W.on(btn, "click", function (e) {
        e.preventDefault();
        box.classList.toggle("open");
      });
    });
    document.addEventListener("click", function (e) {
      W.qsa("[data-dropdown].open").forEach(function (box) {
        if (!box.contains(e.target)) {
          box.classList.remove("open");
        }
      });
    });

    // data-once：表单提交只触发一次，按钮追加「・稍等」
    W.qsa("form[data-once]").forEach(function (form) {
      W.on(form, "submit", function () {
        if (form.dataset.submitting === "1") {
          return false;
        }
        form.dataset.submitting = "1";
        var btn = form.querySelector('button[type="submit"], .btn[type="submit"]');
        if (btn && !btn.classList.contains("is-loading")) {
          btn.classList.add("is-loading");
          if (btn.dataset.originalText === undefined) {
            btn.dataset.originalText = btn.textContent;
          }
          btn.textContent = btn.dataset.originalText + "・稍等";
        }
        triggerLoader();
        return true;
      });
    });

    // 站内链接点击触发加载（仅在线、同源、非锚点、非新窗口）
    var online = location.protocol === "http:" || location.protocol === "https:";
    if (online) {
      W.qsa('a[href]').forEach(function (a) {
        var href = a.getAttribute("href");
        if (!href || href.charAt(0) === "#") {
          return;
        }
        if (href.indexOf("http") === 0 && href.indexOf(location.origin) !== 0) {
          return;
        }
        if (a.target === "_blank" || a.hasAttribute("download")) {
          return;
        }
        if (a.hasAttribute("data-no-loader")) {
          return;
        }
        W.on(a, "click", function () {
          triggerLoader();
        });
      });
    }
  });
})();