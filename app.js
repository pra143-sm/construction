document.addEventListener("click", function (event) {
  const activePopover = event.target.closest(".popover > button");
  document.querySelectorAll(".popover").forEach(function (popover) {
    const panel = popover.querySelector(".popover-panel");
    const trigger = popover.querySelector("button");
    if (!panel) return;
    const shouldOpen = activePopover && trigger === activePopover;
    panel.hidden = shouldOpen ? !panel.hidden : true;
    trigger.setAttribute("aria-expanded", String(!panel.hidden));
  });
  if (event.target.closest("[data-drawer-toggle]")) {
    document.body.classList.toggle("drawer-open");
  }
  const tab = event.target.closest(".tab-link");
  if (tab) {
    document.querySelectorAll(".tab-link").forEach(function (link) {
      link.removeAttribute("aria-current");
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        document.querySelectorAll(".popover-panel").forEach(function (panel) {
          panel.hidden = true;
          const trigger = panel.parentElement.querySelector("button");
          if (trigger) trigger.setAttribute("aria-expanded", "false");
        });
        document.body.classList.remove("drawer-open");
      }
    });
    tab.setAttribute("aria-current", "page");
  }
  if (event.target.closest("[data-drawer-close]")) {
    document.body.classList.remove("drawer-open");
  }
  if (event.target.closest("[data-sidebar-collapse]")) {
    document.body.classList.toggle("collapsed-sidebar");
  }
  const passwordToggle = event.target.closest("[data-password-toggle]");
  if (passwordToggle) {
    const input = document.getElementById(passwordToggle.getAttribute("aria-controls"));
    if (input) {
      input.type = input.type === "password" ? "text" : "password";
      passwordToggle.setAttribute("aria-pressed", String(input.type === "text"));
    }
  }
});

document.addEventListener("change", function (event) {
  if (event.target.matches("[data-role-switch]")) {
    window.location.href = "/demo/role/" + encodeURIComponent(event.target.value);
  }
});

document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("[data-quantity], [data-rate]").forEach(function (input) {
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
});

document.addEventListener("input", function (event) {
  if (!event.target.matches("[data-quantity], [data-rate]")) return;
  const row = event.target.closest("[data-purchase-row]");
  if (!row) return;
  const quantity = Number(row.querySelector("[data-quantity]").value);
  const rate = Number(row.querySelector("[data-rate]").value);
  const subtotal = Math.max(quantity, 0) * Math.max(rate, 0);
  row.querySelector("[data-subtotal]").textContent = subtotal.toFixed(2);
  let total = 0;
  document.querySelectorAll("[data-subtotal]").forEach(function (element) {
    total += Number(element.textContent) || 0;
  });
  const grandTotal = document.querySelector("[data-grand-total]");
  if (grandTotal) grandTotal.textContent = total.toFixed(2);
});

document.addEventListener("htmx:afterSwap", function (event) {
  if (event.detail.target && event.detail.target.id === "purchase-rows") {
    event.detail.target.querySelectorAll("[data-purchase-row]").forEach(function (row) {
      row.querySelectorAll("[data-quantity], [data-rate]").forEach(function (input) {
        input.dispatchEvent(new Event("input", { bubbles: true }));
      });
    });
  }
  if (event.detail.target && event.detail.target.id === "stock-check") {
    updateStockSubmitState();
  }
});

function updateStockSubmitState() {
  const check = document.getElementById("stock-check");
  const submit = document.getElementById("stock-movement-submit");
  if (check && submit) {
    submit.disabled = Boolean(check.querySelector(".notice-danger"));
  }
}

document.addEventListener("DOMContentLoaded", updateStockSubmitState);
