/* ============================================================
   charts.js · 纯 SVG 图表交互
   为服务端渲染的柱状图 / 分布条提供悬停数值提示，无第三方依赖。
   ============================================================ */
(function () {
  "use strict";
  var W = window.Warm;

  W.ready(function () {
    var charts = W.qsa("[data-chart]");
    charts.forEach(function (chart) {
      var tip = chart.querySelector(".chart-tip");
      var marks = W.qsa("[data-value]", chart);
      marks.forEach(function (mark) {
        W.on(mark, "mouseenter", function () {
          if (!tip) {
            return;
          }
          tip.textContent = mark.getAttribute("data-value");
          tip.classList.add("show");
        });
        W.on(mark, "mousemove", function (e) {
          if (!tip) {
            return;
          }
          var rect = chart.getBoundingClientRect();
          tip.style.left = e.clientX - rect.left + "px";
          tip.style.top = e.clientY - rect.top + "px";
        });
        W.on(mark, "mouseleave", function () {
          if (tip) {
            tip.classList.remove("show");
          }
        });
      });
    });
  });
})();