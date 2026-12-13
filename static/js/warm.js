/* ============================================================
   warm.js · 基础工具（无业务逻辑、无循环动画）
   ============================================================ */
(function () {
  "use strict";
  window.Warm = {
    qs: function (sel, root) {
      return (root || document).querySelector(sel);
    },
    qsa: function (sel, root) {
      return Array.prototype.slice.call((root || document).querySelectorAll(sel));
    },
    ready: function (fn) {
      if (document.readyState !== "loading") {
        fn();
      } else {
        document.addEventListener("DOMContentLoaded", fn);
      }
    },
    on: function (el, ev, fn, opt) {
      if (el) {
        el.addEventListener(ev, fn, opt);
      }
    },
  };
})();