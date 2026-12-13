/* ============================================================
   cozy.js · 「小暖」加载遮罩（点缀层，可整体删除）
   规则（界面规格 §9）：
   · 只在加载时出现，绝不常驻正文 / 右上角 / 空状态；
   · DOM 由本文件注入，不写进模板；
   · 触发：在线点站内链接与表单 submit（由 app.js 调用 window.Cozy.show）；
   · 首屏不自动播放；file:// 打开 160ms 后播一次；/?cozy=1 常驻验收；
   · show() 内 6.5s 兜底 hide，任何情况不许卡住页面。
   ============================================================ */
(function () {
  "use strict";
  var SUBTITLES = [
    "小暖正抱着一颗心，帮你跑一趟",
    "别急，慢慢来，我在这儿等你",
    "核验资质、核对流程，一样都不少",
  ];
  var loader = null;
  var subEl = null;
  var hideTimer = null;
  var rotateTimer = null;
  var subIndex = 0;
  var persistent = false;

  function buildSvg() {
    return (
      '<svg class="cozy-nuan" viewBox="0 0 116 88" role="img" aria-label="小暖">' +
      '<g class="nuan-ear left"><rect x="34" y="8" width="11" height="30" rx="5.5" fill="#F3D4BE"/></g>' +
      '<g class="nuan-ear right"><rect x="71" y="8" width="11" height="30" rx="5.5" fill="#F3D4BE"/></g>' +
      '<ellipse cx="58" cy="50" rx="31" ry="29" fill="#FBE3CF"/>' +
      '<circle cx="40" cy="53" r="5" fill="#F7C6B0"/>' +
      '<circle cx="76" cy="53" r="5" fill="#F7C6B0"/>' +
      '<path d="M42 46 q5 -6 10 0" fill="none" stroke="#7A5340" stroke-width="2.2" stroke-linecap="round"/>' +
      '<path d="M64 46 q5 -6 10 0" fill="none" stroke="#7A5340" stroke-width="2.2" stroke-linecap="round"/>' +
      '<path d="M55 55 q3 3 6 0" fill="none" stroke="#7A5340" stroke-width="2" stroke-linecap="round"/>' +
      '<rect x="33" y="71" width="50" height="8" rx="4" fill="#E9A06B"/>' +
      '<g class="nuan-heart"><path d="M58 60 c-3 -4 -9 -3 -9 2 c0 4 5 6 9 9 c4 -3 9 -5 9 -9 c0 -5 -6 -6 -9 -2 z" fill="#E4794F"/></g>' +
      '<g class="nuan-leg a"><rect x="47" y="78" width="7" height="9" rx="3.5" fill="#F3D4BE"/></g>' +
      '<g class="nuan-leg b"><rect x="62" y="78" width="7" height="9" rx="3.5" fill="#F3D4BE"/></g>' +
      "</svg>"
    );
  }

  function build() {
    if (loader) {
      return;
    }
    loader = document.createElement("div");
    loader.className = "cozy-loader";
    loader.setAttribute("data-cozy-loader", "");
    loader.innerHTML =
      '<div class="cozy-card" role="status" aria-live="polite">' +
      '<div class="cozy-stage">' +
      '<span class="cozy-cloud c1"></span><span class="cozy-cloud c2"></span>' +
      '<span class="cozy-petal p1">♥</span><span class="cozy-petal p2">♥</span>' +
      buildSvg() +
      '<div class="cozy-dots"><i></i><i></i><i></i></div>' +
      "</div>" +
      '<div class="cozy-title">正在加载，请稍候…' +
      ' <span class="cozy-loading-text"><i></i><i></i><i></i></span></div>' +
      '<div class="cozy-subtitle">' + SUBTITLES[0] + "</div>" +
      "</div>";
    document.body.appendChild(loader);
    subEl = loader.querySelector(".cozy-subtitle");
  }

  function startRotate() {
    stopRotate();
    subIndex = 0;
    if (subEl) {
      subEl.textContent = SUBTITLES[0];
    }
    rotateTimer = window.setInterval(function () {
      subIndex = (subIndex + 1) % SUBTITLES.length;
      if (subEl) {
        subEl.textContent = SUBTITLES[subIndex];
      }
    }, 1700);
  }

  function stopRotate() {
    if (rotateTimer) {
      window.clearInterval(rotateTimer);
      rotateTimer = null;
    }
  }

  function hide() {
    if (!loader) {
      return;
    }
    loader.classList.remove("on");
    if (hideTimer) {
      window.clearTimeout(hideTimer);
      hideTimer = null;
    }
    stopRotate();
  }

  function show() {
    build();
    loader.classList.add("on");
    startRotate();
    if (!persistent) {
      if (hideTimer) {
        window.clearTimeout(hideTimer);
      }
      // 兜底：任何情况 6.5s 后隐藏，绝不卡住页面
      hideTimer = window.setTimeout(hide, 6500);
    }
  }

  function enablePersistent() {
    persistent = true;
    build();
    loader.classList.add("on");
    loader.style.pointerEvents = "none";
    startRotate();
  }

  window.Cozy = {
    show: show,
    hide: hide,
    get persistent() {
      return persistent;
    },
  };

  function boot() {
    var params = new URLSearchParams(location.search);
    if (params.get("cozy") === "1") {
      enablePersistent();
      return;
    }
    // file:// 离线快照：160ms 后播一次
    if (location.protocol === "file:") {
      window.setTimeout(function () {
        show();
        window.setTimeout(hide, 1800);
      }, 160);
    }
    // 在线首屏：不自动播放
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();