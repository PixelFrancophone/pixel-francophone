(() => {
  "use strict";

  const ENDPOINT = "https://gucodzwgpwkpdjggmqlx.supabase.co/functions/v1/site-visitor-counter";
  const PUBLISHABLE_KEY = "sb_publishable_ghnFjAbQiBCD7WHjUJe72Q_xJ7mWRn0";
  const OPT_OUT_KEY = "pixel_aggregate_counter_optout_v1";
  const COUNTED_KEY = "pixel_qualified_visit_counted_v1";
  const REQUIRED_VISIBLE_MS = 1000;

  const numberFormat = new Intl.NumberFormat("fr-FR");
  async function refreshPublicTotals() {
    try {
      const response = await fetch(ENDPOINT, {
        method: "GET",
        mode: "cors",
        headers: { "apikey": PUBLISHABLE_KEY },
        credentials: "omit",
        cache: "no-store"
      });
      if (!response.ok) return;
      const totals = await response.json();
      document.querySelectorAll("[data-pixel-visit-today]").forEach(node => {
        node.textContent = numberFormat.format(Number(totals.today) || 0);
      });
      document.querySelectorAll("[data-pixel-visit-total]").forEach(node => {
        node.textContent = numberFormat.format(Number(totals.total) || 0);
      });
    } catch (_) {
      // Keep placeholders if the public aggregate endpoint is unavailable.
    }
  }

  // The public aggregate is readable regardless of the analytics-cookie choice.
  void refreshPublicTotals();

  function optedOut() {
    try { return localStorage.getItem(OPT_OUT_KEY) === "1"; }
    catch (_) { return false; }
  }

  function alreadyCountedInTab() {
    try {
      const previous = Number(sessionStorage.getItem(COUNTED_KEY) || 0);
      if (previous > 0 && Date.now() - previous < 30 * 60 * 1000) {
        sessionStorage.setItem(COUNTED_KEY, String(Date.now()));
        return true;
      }
    } catch (_) {}
    return false;
  }

  function markCountedInTab() {
    try { sessionStorage.setItem(COUNTED_KEY, String(Date.now())); } catch (_) {}
  }

  if (optedOut() || alreadyCountedInTab()) return;

  let remaining = REQUIRED_VISIBLE_MS;
  let startedAt = 0;
  let timer = null;
  let sent = false;

  function stopTimer() {
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
      remaining = Math.max(0, remaining - (performance.now() - startedAt));
    }
  }

  function sendCount() {
    if (sent || optedOut()) return;
    sent = true;
    markCountedInTab();
    fetch(ENDPOINT, {
      method: "POST",
      mode: "cors",
      headers: {
        "apikey": PUBLISHABLE_KEY,
        "Content-Type": "application/json"
      },
      body: "{}",
      keepalive: true,
      credentials: "omit"
    }).then(response => {
      if (response.ok) void refreshPublicTotals();
    }).catch(() => {
      // No retry: a failed request must not create repeated counts.
    });
  }

  function startTimer() {
    if (sent || timer !== null || optedOut() || document.visibilityState !== "visible") return;
    if (remaining <= 0) {
      sendCount();
      return;
    }
    startedAt = performance.now();
    timer = setTimeout(sendCount, remaining);
  }

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") stopTimer();
    else startTimer();
  });

  function syncOptOutPreference() {
    if (optedOut()) {
      stopTimer();
      sent = true;
    } else if (!sent) {
      startTimer();
    }
  }

  window.addEventListener("storage", event => {
    if (event.key === OPT_OUT_KEY) syncOptOutPreference();
  });
  window.addEventListener("pixel:aggregate-counter-preference", syncOptOutPreference);

  startTimer();
})();
