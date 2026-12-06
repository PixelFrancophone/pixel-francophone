(() => {
  "use strict";

  const SUPABASE_URL = "https://gucodzwgpwkpdjggmqlx.supabase.co";
  const SUPABASE_KEY = "sb_publishable_ghnFjAbQiBCD7WHjUJe72Q_xJ7mWRn0";
  const VISITOR_KEY = "pixel_francophone_unique_visitor_v1";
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

  async function rpc(name, id) {
    const response = await fetch(SUPABASE_URL + "/rest/v1/rpc/" + name, {
      method: "POST",
      mode: "cors",
      credentials: "omit",
      cache: "no-store",
      headers: {
        "apikey": SUPABASE_KEY,
        "Authorization": "Bearer " + SUPABASE_KEY,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ p_visitor_id: id })
    });
    if (!response.ok) throw new Error("Visitor counter request failed: " + response.status);
    return response.json();
  }

  function mountCounter() {
    const footer = document.querySelector("footer");
    const mount = (footer && (footer.querySelector(".wrap") || footer)) ||
      document.querySelector("main") || document.body;
    const style = document.createElement("style");
    style.textContent = [
      ".px-unique-counter{box-sizing:border-box;display:flex;align-items:center;justify-content:center;gap:7px 12px;flex-wrap:wrap;width:100%;grid-column:1/-1;flex:1 0 100%;margin:16px 0 4px;padding:12px 14px;border-top:1px solid #e8e0ef;color:#51495b;font:13px/1.5 Inter,Arial,sans-serif;text-align:center}",
      ".px-unique-counter strong{color:#7023b5;font-weight:800}",
      ".px-unique-counter small{color:#655d6c;font-size:11px}",
      ".px-unique-counter button{border:0;background:transparent;color:#7023b5;text-decoration:underline;text-underline-offset:3px;font:700 12px Inter,Arial,sans-serif;cursor:pointer;padding:5px}",
      ".px-unique-counter button:focus-visible{outline:2px solid #922bff;outline-offset:3px;border-radius:4px}",
      ".px-unique-counter[hidden]{display:none}"
    ].join("");
    document.head.appendChild(style);

    const box = document.createElement("div");
    box.className = "px-unique-counter";
    box.setAttribute("role", "status");
    box.setAttribute("aria-live", "polite");
    box.setAttribute("aria-atomic", "true");
    const label = document.createElement("strong");
    label.textContent = "Visiteurs uniques :";
    const value = document.createElement("span");
    value.textContent = "chargement…";
    const detail = document.createElement("small");
    detail.textContent = "13 derniers mois · comptage par navigateur";
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.textContent = "Désactiver sur ce navigateur";
    toggle.disabled = true;
    box.append(label, value, detail, toggle);
    mount.appendChild(box);

    async function update() {
      let optedOut = false;
      try { optedOut = localStorage.getItem(OPTOUT_KEY) === "1"; } catch (_) {}
      if (optedOut) {
        label.textContent = "Comptage désactivé";
        value.textContent = "sur ce navigateur";
        detail.textContent = "Aucune nouvelle visite ne sera comptée ici.";
        toggle.textContent = "Réactiver";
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
        const total = await rpc("register_unique_visitor", id);
        value.textContent = Number(total).toLocaleString("fr-FR");
        detail.textContent = "13 derniers mois · comptage par navigateur";
      } catch (error) {
        value.textContent = "indisponible";
        detail.textContent = "Le compteur sera réessayé lors d’une prochaine visite.";
        console.warn("PIXEL FRANCOPHONE — compteur visiteurs :", error);
      }
    }

    toggle.addEventListener("click", async () => {
      toggle.disabled = true;
      try {
        const optedOut = localStorage.getItem(OPTOUT_KEY) === "1";
        if (optedOut) {
          localStorage.removeItem(OPTOUT_KEY);
          toggle.textContent = "Désactiver sur ce navigateur";
          await update();
        } else {
          const id = localStorage.getItem(VISITOR_KEY);
          if (id) await rpc("unregister_unique_visitor", id);
          localStorage.setItem(OPTOUT_KEY, "1");
          label.textContent = "Comptage désactivé";
          value.textContent = "sur ce navigateur";
          detail.textContent = "Identifiant de comptage supprimé.";
          toggle.textContent = "Réactiver";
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