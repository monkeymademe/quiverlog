(function () {
  function applyRingListAjaxData(data) {
    if (!data.ok) {
      throw new Error();
    }
    var root = document.getElementById("js-ring-list-root");
    if (!root) {
      throw new Error();
    }
    root.innerHTML = data.ring_html;

    var filled = data.filled;
    var planned = data.planned;
    var remaining = data.remaining;
    var cEl = document.getElementById("score-progress-count");
    if (cEl != null && filled != null) {
      cEl.textContent = filled + " / " + planned + " arrows";
    }
    var rEl = document.getElementById("score-progress-remaining");
    if (rEl != null && remaining != null) {
      rEl.textContent = remaining + " remaining — tap a score";
    }
    var bar = document.getElementById("score-progress-bar");
    if (bar != null && planned) {
      bar.style.width =
        Math.min(100, (100 * filled) / planned).toFixed(1) + "%";
    }
  }

  document.body.addEventListener("submit", function (ev) {
    var form = ev.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    if (!form.classList.contains("ring-remove-ajax")) {
      return;
    }

    ev.preventDefault();

    var root = document.getElementById("js-ring-list-root");
    if (!root) {
      form.submit();
      return;
    }

    var fd = new FormData(form);
    fetch(form.action, {
      method: "POST",
      body: fd,
      headers: {
        "X-Requested-With": "XMLHttpRequest",
        Accept: "application/json",
      },
      credentials: "same-origin",
    })
      .then(function (r) {
        return r.json().then(function (j) {
          if (!r.ok) {
            throw new Error(j.error || String(r.status));
          }
          return j;
        });
      })
      .then(applyRingListAjaxData)
      .catch(function () {
        form.submit();
      });
  });
})();

(function () {
  var modal = document.getElementById("session-delete-modal");
  var form = document.getElementById("session-delete-form");
  var openBtn = document.getElementById("session-delete-open");
  if (!modal || !form || !openBtn) {
    return;
  }
  var cancel = document.getElementById("session-delete-cancel");
  var confirmBtn = document.getElementById("session-delete-confirm");

  function open() {
    modal.hidden = false;
    modal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    if (confirmBtn) {
      confirmBtn.focus();
    }
  }

  function close() {
    modal.hidden = true;
    modal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    openBtn.focus();
  }

  openBtn.addEventListener("click", open);
  if (cancel) {
    cancel.addEventListener("click", close);
  }
  modal.addEventListener("click", function (ev) {
    if (ev.target === modal) {
      close();
    }
  });
  if (confirmBtn) {
    confirmBtn.addEventListener("click", function () {
      form.submit();
    });
  }
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && !modal.hidden) {
      ev.preventDefault();
      close();
    }
  });
})();

(function () {
  var modal = document.getElementById("pass-delete-modal");
  var form = document.getElementById("pass-delete-form");
  if (!modal || !form) {
    return;
  }
  var cancel = document.getElementById("pass-delete-cancel");
  var confirmBtn = document.getElementById("pass-delete-confirm");
  var openBtns = document.querySelectorAll(".js-pass-delete-open");
  if (!openBtns.length) {
    return;
  }
  var lastOpener = null;

  function openFromButton(btn) {
    lastOpener = btn;
    var url = btn.getAttribute("data-pass-delete-url");
    if (url) {
      form.setAttribute("action", url);
    }
    modal.hidden = false;
    modal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    if (confirmBtn) {
      confirmBtn.focus();
    }
  }

  function close() {
    modal.hidden = true;
    modal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    if (lastOpener) {
      lastOpener.focus();
    }
  }

  openBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      openFromButton(btn);
    });
  });
  if (cancel) {
    cancel.addEventListener("click", close);
  }
  modal.addEventListener("click", function (ev) {
    if (ev.target === modal) {
      close();
    }
  });
  if (confirmBtn) {
    confirmBtn.addEventListener("click", function () {
      form.submit();
    });
  }
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && !modal.hidden) {
      ev.preventDefault();
      close();
    }
  });
})();
