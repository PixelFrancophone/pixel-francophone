(() => {
  "use strict";

  const SUPABASE_URL = "https://gucodzwgpwkpdjggmqlx.supabase.co";
  const SUPABASE_KEY = "sb_publishable_ghnFjAbQiBCD7WHjUJe72Q_xJ7mWRn0";
  const VISITOR_KEY = "pixel_francophone_unique_visitor_v1";
  const CONSENT_KEY = "pixel_ga4_consent_v1";
  const OPTOUT_KEY = "pixel_francophone_counter_optout_v1";

  function uuid() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    if (!window.crypto || !window.crypto.getRandomValues) return null;
    const bytes = new Uint8Array(16);
    window.crypto.getRandomValues(bytes);
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    const hex = Array.from(bytes, value => value.toString(16).padStart(2, "0"));
    return hex.slice(0, 4).join("") + "-" + hex.slice(4, 6).join("") + "-" +
      hex.slice(6, 8).join("") + "-" + hex.slice(8, 10).join("") + "-" + hex.slice(10).join("");
  }

  function visitorId() {
    try {
      let id = localStorage.getItem(VISITOR_KEY);
      if (!id) {
        id = uuid();
        if (!id) return null;
        localStorage.setItem(VISITOR_KEY, id);
      }
      return id;
    } catch (_) {
      return null;
    }
  }

  async function counterRequest(action, id) {
    const response = await fetch(SUPABASE_URL + "/functions/v1/site-visitor-counter", {
      method: "POST",
      mode: "cors",
      credentials: "omit",
      cache: "no-store",
      headers: {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ action, visitorId: id })
    });
    if (!response.ok) throw new Error("Visitor counter request failed: " + response.status);
    return response.json();
  }

  function mountCounter() {
    const style = document.createElement("style");
    style.textContent = [
      ".px-unique-counter{box-sizing:border-box;position:fixed;right:18px;bottom:82px;z-index:9997;display:inline-flex!important;align-items:center;justify-content:flex-start;gap:6px;width:fit-content!important;min-width:0!important;max-width:calc(100vw - 28px);flex:0 0 auto;padding:6px 8px;border:1px solid #e8def0;border-radius:999px;background:rgba(255,255,255,.96);box-shadow:0 3px 12px rgba(35,18,50,.10);color:#51495b;font:600 10px/1.2 Inter,Arial,sans-serif;backdrop-filter:blur(10px);white-space:nowrap}",
      ".px-unique-counter strong{color:#62596b;font-size:11px;font-weight:700;white-space:nowrap;flex:0 0 auto}",
      ".px-unique-counter span{color:#7023b5;font-size:13px;line-height:1;font-weight:850;font-variant-numeric:tabular-nums;letter-spacing:-.03em;white-space:nowrap;flex:0 0 auto}",
      ".px-unique-counter small{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}",
      ".px-unique-counter button{display:inline-flex;align-items:center;justify-content:center;flex:0 0 18px;width:18px;height:18px;min-width:18px;padding:0;border:0;border-radius:50%;background:transparent;color:#81768b;font:700 12px/1 Inter,Arial,sans-serif;cursor:pointer}",
      ".px-unique-counter button:hover{background:#f5ebff;border-color:#cba7ee}",
      ".px-unique-counter button:focus-visible{outline:2px solid #922bff;outline-offset:3px}",
      ".px-unique-counter[hidden]{display:none}",
      "@media(max-width:620px){.px-unique-counter{right:10px;bottom:76px;gap:5px;padding:5px 7px}.px-unique-counter strong{font-size:10px}.px-unique-counter span{font-size:12px}}",
      "@media(prefers-reduced-motion:reduce){.px-unique-counter *{transition:none}}"
    ].join("");
    document.head.appendChild(style);

    const box = document.createElement("div");
    box.className = "px-unique-counter";
    box.setAttribute("role", "status");
    box.setAttribute("aria-live", "polite");
    box.setAttribute("aria-atomic", "true");
    const label = document.createElement("strong");
    label.textContent = "Visiteurs";
    const value = document.createElement("span");
    value.textContent = "chargement…";
    const detail = document.createElement("small");
    detail.textContent = "Visiteurs uniques estimés sur les 13 derniers mois. Comptage par navigateur.";
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.textContent = "×";
    toggle.setAttribute("aria-label", "Désactiver le compteur sur ce navigateur");
    toggle.title = "Désactiver le compteur sur ce navigateur";
    toggle.disabled = true;
    box.append(label, value, detail, toggle);
    document.body.appendChild(box);

    function hasAudienceConsent() {
      try { return localStorage.getItem(CONSENT_KEY) === "accepted"; } catch (_) { return false; }
    }

    async function update() {
      if (!hasAudienceConsent()) {
        label.textContent = "Compteur en pause";
        value.textContent = "—";
        detail.textContent = "Le compteur est activé uniquement après accord de mesure d’audience.";
        toggle.hidden = true;
        return;
      }
      toggle.hidden = false;
      let optedOut = false;
      try { optedOut = localStorage.getItem(OPTOUT_KEY) === "1"; } catch (_) {}
      if (optedOut) {
        label.textContent = "Compteur désactivé";
        value.textContent = "—";
        detail.textContent = "Aucune nouvelle visite ne sera comptée ici.";
        toggle.textContent = "↻";
        toggle.setAttribute("aria-label", "Réactiver le compteur sur ce navigateur");
        toggle.title = "Réactiver le compteur sur ce navigateur";
        return;
      }

      const id = visitorId();
      if (!id) {
        value.textContent = "indisponible";
        detail.textContent = "Le stockage local est nécessaire pour éviter les doublons.";
        toggle.hidden = true;
        return;
      }

      try {
        const total = await counterRequest("register", id);
        value.textContent = Number(total.uniqueVisitors).toLocaleString("fr-FR");
        detail.textContent = "Visiteurs uniques estimés sur les 13 derniers mois. Comptage par navigateur.";
      } catch (error) {
        value.textContent = "indisponible";
        detail.textContent = "Le compteur sera réessayé lors d’une prochaine visite.";
        console.warn("PIXEL FRANCOPHONE — compteur visiteurs :", error);
      }
    }

    window.addEventListener("pixel:analytics-consent", async event => {
      const selected = event && event.detail && event.detail.choice;
      if (selected === "accepted") {
        toggle.hidden = false;
        await update();
      } else if (selected === "rejected") {
        let id = null;
        try { id = localStorage.getItem(VISITOR_KEY); } catch (_) {}
        if (id) {
          try { await counterRequest("unregister", id); } catch (error) {
            console.warn("PIXEL FRANCOPHONE — retrait du compteur :", error);
          }
        }
        try { localStorage.removeItem(VISITOR_KEY); } catch (_) {}
        label.textContent = "Compteur désactivé";
        value.textContent = "—";
        detail.textContent = "Aucun nouvel identifiant de comptage ne sera créé sans accord.";
        toggle.hidden = true;
      }
    });

    toggle.addEventListener("click", async () => {
      toggle.disabled = true;
      try {
        const optedOut = localStorage.getItem(OPTOUT_KEY) === "1";
        if (optedOut) {
          localStorage.removeItem(OPTOUT_KEY);
          toggle.textContent = "×";
          toggle.setAttribute("aria-label", "Désactiver le compteur sur ce navigateur");
          toggle.title = "Désactiver le compteur sur ce navigateur";
          await update();
        } else {
          const id = localStorage.getItem(VISITOR_KEY);
          if (id) await counterRequest("unregister", id);
          localStorage.removeItem(VISITOR_KEY);
          localStorage.setItem(OPTOUT_KEY, "1");
          label.textContent = "Compteur désactivé";
          value.textContent = "—";
          detail.textContent = "Identifiant de comptage supprimé.";
          toggle.textContent = "↻";
          toggle.setAttribute("aria-label", "Réactiver le compteur sur ce navigateur");
          toggle.title = "Réactiver le compteur sur ce navigateur";
        }
      } catch (error) {
        detail.textContent = "Impossible de modifier le réglage pour le moment.";
        console.warn("PIXEL FRANCOPHONE — préférence compteur :", error);
      } finally {
        toggle.disabled = false;
      }
    });

    update().finally(() => { toggle.disabled = false; });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountCounter, { once: true });
  } else {
    mountCounter();
  }
})();