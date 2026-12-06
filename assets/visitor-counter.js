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
    const footer = document.querySelector("footer");
    const mount = (footer && (footer.querySelector(".wrap") || footer)) ||
      document.querySelector("main") || document.body;
    if (footer) footer.classList.add("px-counter-footer");
    const style = document.createElement("style");
    style.textContent = [
      "footer.px-counter-footer{position:relative;isolation:isolate;margin-top:48px;padding-top:30px;border-top:1px solid #e9e1f1;background:linear-gradient(180deg,#fff 0%,#fbf8ff 100%)}",
      "footer.px-counter-footer:before{content:'';position:absolute;top:-1px;left:50%;width:min(220px,42%);height:3px;transform:translateX(-50%);border-radius:0 0 8px 8px;background:linear-gradient(90deg,#ec00c8,#922bff 58%,#ff7135)}",
      ".px-unique-counter{box-sizing:border-box;position:relative;display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr) auto;align-items:center;gap:8px 20px;width:100%;grid-column:1/-1;flex:1 0 100%;margin:24px 0 6px;padding:20px 24px;border:1px solid #e9def5;border-radius:18px;background:linear-gradient(115deg,#fff 0%,#fbf7ff 58%,#fff8fc 100%);box-shadow:0 10px 28px rgba(55,24,82,.07);color:#51495b;font:13px/1.5 Inter,Arial,sans-serif;text-align:left;overflow:hidden}",
      ".px-unique-counter:before{content:'';position:absolute;inset:0 auto 0 0;width:4px;background:linear-gradient(180deg,#ec00c8,#922bff 58%,#ff7135)}",
      ".px-unique-counter strong{color:#30243c;font-size:14px;font-weight:800;letter-spacing:.01em}",
      ".px-unique-counter span{color:#7023b5;font-size:30px;line-height:1;font-weight:850;font-variant-numeric:tabular-nums;letter-spacing:-.04em}",
      ".px-unique-counter small{color:#655d6c;font-size:11px;line-height:1.5}",
      ".px-unique-counter button{justify-self:end;min-height:38px;border:1px solid #e3d3f2;border-radius:999px;background:#fff;color:#7023b5;text-decoration:none;font:700 11px Inter,Arial,sans-serif;cursor:pointer;padding:0 13px;transition:background .18s ease,border-color .18s ease,transform .18s ease}",
      ".px-unique-counter button:hover{background:#f5ebff;border-color:#cba7ee;transform:translateY(-1px)}",
      ".px-unique-counter button:focus-visible{outline:2px solid #922bff;outline-offset:3px}",
      ".px-unique-counter[hidden]{display:none}",
      "@media(max-width:620px){.px-unique-counter{grid-template-columns:1fr auto;gap:7px 12px;margin:18px 0 4px;padding:17px 17px 17px 20px;border-radius:15px}.px-unique-counter strong{grid-column:1}.px-unique-counter span{grid-column:2;grid-row:1/3;font-size:27px}.px-unique-counter small{grid-column:1}.px-unique-counter button{grid-column:1/-1;justify-self:start;margin-top:5px}}",
      "@media(prefers-reduced-motion:reduce){.px-unique-counter button{transition:none}}"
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
        const total = await counterRequest("register", id);
        value.textContent = Number(total.uniqueVisitors).toLocaleString("fr-FR");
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
          if (id) await counterRequest("unregister", id);
          localStorage.removeItem(VISITOR_KEY);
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