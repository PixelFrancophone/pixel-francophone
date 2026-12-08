(() => {
  "use strict";
  const MEASUREMENT_ID = "G-7ME4RXK8B1";
  const CONSENT_KEY = "pixel_ga4_consent_v1";
  const COUNTER_OPTOUT_KEY = "pixel_aggregate_counter_optout_v1";
  let choice = null;
  try { choice = localStorage.getItem(CONSENT_KEY); } catch (_) {}

  function updateGoogleConsent(granted) {
    if (typeof window.gtag !== "function") return;
    window.gtag("consent", "update", {
      analytics_storage: granted ? "granted" : "denied",
      ad_storage: "denied",
      ad_user_data: "denied",
      ad_personalization: "denied"
    });
  }

  function clearAnalyticsCookies() {
    const names = document.cookie.split(";")
      .map(cookie => cookie.split("=")[0].trim())
      .filter(name => /^_ga(?:_|$)/.test(name) || name === "_gid");
    const paths = ["/", "/pixel-francophone/"];
    names.forEach(name => {
      paths.forEach(path => {
        document.cookie = name + "=; Max-Age=0; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=" + path + "; SameSite=Lax";
        document.cookie = name + "=; Max-Age=0; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=" + path + "; domain=" + location.hostname + "; SameSite=Lax";
      });
    });
  }

  function loadAnalytics() {
    if (window.__pixelGa4Loaded) {
      updateGoogleConsent(true);
      if (!window.__pixelGa4Configured && typeof window.gtag === "function") {
        window.gtag("config", MEASUREMENT_ID);
        window.__pixelGa4Configured = true;
      }
      return;
    }
    window.__pixelGa4Loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function(){ window.dataLayer.push(arguments); };
    window.gtag("consent", "default", {
      analytics_storage: "denied", ad_storage: "denied",
      ad_user_data: "denied", ad_personalization: "denied"
    });
    const script = document.createElement("script");
    script.async = true;
    script.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(MEASUREMENT_ID);
    script.onload = () => {
      window.gtag("js", new Date());
      if (choice === "accepted") {
        updateGoogleConsent(true);
        if (!window.__pixelGa4Configured) {
          window.gtag("config", MEASUREMENT_ID);
          window.__pixelGa4Configured = true;
        }
      }
    };
    document.head.appendChild(script);
  }

  function saveConsent(value) {
    choice = value;
    try { localStorage.setItem(CONSENT_KEY, value); } catch (_) {}
    if (value === "accepted") {
      loadAnalytics();
    } else {
      updateGoogleConsent(false);
      clearAnalyticsCookies();
    }
    window.dispatchEvent(new CustomEvent("pixel:analytics-consent", { detail: { choice: value } }));
    render();
  }

  function render() {
    const previous = document.getElementById("pixel-privacy-controls");
    if (previous) previous.remove();
    const wrap = document.createElement("section");
    wrap.id = "pixel-privacy-controls";
    wrap.setAttribute("aria-label", "Préférences de mesure d’audience");
    const style = document.createElement("style");
    style.textContent = [
      "#pixel-privacy-controls{position:fixed;left:16px;bottom:16px;z-index:10001;font:13px/1.5 Inter,Arial,sans-serif;color:#21182c}",
      "#pixel-privacy-controls *{box-sizing:border-box}",
      "#pixel-privacy-controls .px-privacy-manage{border:1px solid #e5d9ef;border-radius:999px;background:#fff;color:#7023b5;padding:9px 13px;font:700 12px Inter,Arial,sans-serif;box-shadow:0 3px 14px #21142f18;cursor:pointer}",
      "#pixel-privacy-controls .px-privacy-panel{width:min(440px,calc(100vw - 32px));margin-bottom:10px;padding:18px;border:1px solid #e8def0;border-radius:16px;background:#fff;box-shadow:0 12px 40px #21142f25}",
      "#pixel-privacy-controls h2{margin:0 0 7px;font:700 20px Rajdhani,Arial,sans-serif;color:#21182c}",
      "#pixel-privacy-controls p{margin:0 0 12px;color:#62596b}",
      "#pixel-privacy-controls a{display:inline-flex;align-items:center;min-height:44px;padding:4px 0;color:#7023b5;text-decoration:underline;text-underline-offset:2px}",
      "#pixel-privacy-controls .px-privacy-actions{display:flex;gap:8px;flex-wrap:wrap}",
      "#pixel-privacy-controls .px-privacy-actions button{border:1px solid #ded2e9;border-radius:9px;padding:10px 12px;background:#fff;color:#34283f;font:700 12px Inter,Arial,sans-serif;cursor:pointer}",
      "#pixel-privacy-controls .px-privacy-actions .px-accept{border-color:#7023b5;background:#7023b5;color:#fff}",
      "#pixel-privacy-controls button:focus-visible{outline:3px solid #b985ff;outline-offset:3px}",
      "@media(max-width:560px){#pixel-privacy-controls{left:10px;bottom:10px}#pixel-privacy-controls .px-privacy-panel{width:calc(100vw - 20px)}}"
    ].join("");
    wrap.appendChild(style);
    const manage = document.createElement("button");
    manage.type = "button";
    manage.className = "px-privacy-manage";
    manage.textContent = "Confidentialité";
    manage.setAttribute("aria-expanded", choice === null ? "true" : "false");
    wrap.appendChild(manage);
    let panel = null;
    function showPanel() {
      if (panel) return;
      panel = document.createElement("div");
      panel.className = "px-privacy-panel";
      const heading = document.createElement("h2");
      heading.textContent = "Mesure d’audience";
      const paragraph = document.createElement("p");
      paragraph.textContent = "Avec votre accord, Google Analytics mesure la fréquentation et les pages consultées. Il reste désactivé tant que vous n’avez pas accepté.";
      const counterInfo = document.createElement("p");
      counterInfo.textContent = "Séparément, un compteur interne ajoute un total quotidien lorsqu’un onglet reste visible au moins une seconde. Il ne crée aucun identifiant de visiteur ni historique individuel et fonctionne même si vous refusez Google Analytics. Vous pouvez vous y opposer ci-dessous.";
      const counterOptOut = document.createElement("button");
      counterOptOut.type = "button";
      counterOptOut.className = "px-counter-optout";
      let counterDisabled = false;
      try { counterDisabled = localStorage.getItem(COUNTER_OPTOUT_KEY) === "1"; } catch (_) {}
      counterOptOut.textContent = counterDisabled ? "Réactiver le compteur anonyme" : "M’opposer au compteur anonyme";
      counterOptOut.style.cssText = "display:block;margin:0 0 12px;border:1px solid #ded2e9;border-radius:9px;padding:10px 12px;background:#fff;color:#34283f;font:700 12px Inter,Arial,sans-serif;cursor:pointer;";
      counterOptOut.addEventListener("click", () => {
        let disabled = false;
        try {
          disabled = localStorage.getItem(COUNTER_OPTOUT_KEY) !== "1";
          if (disabled) localStorage.setItem(COUNTER_OPTOUT_KEY, "1");
          else localStorage.removeItem(COUNTER_OPTOUT_KEY);
        } catch (_) {}
        counterOptOut.textContent = disabled ? "Réactiver le compteur anonyme" : "M’opposer au compteur anonyme";
        window.dispatchEvent(new CustomEvent("pixel:aggregate-counter-preference", { detail: { optedOut: disabled } }));
      });
      const policy = document.createElement("a");
      policy.href = "/pixel-francophone/mentions-legales.html#mesure-audience-google";
      policy.textContent = "En savoir plus sur les données utilisées";
      const actions = document.createElement("div");
      actions.className = "px-privacy-actions";
      const refuse = document.createElement("button");
      refuse.type = "button";
      refuse.textContent = "Tout refuser";
      refuse.addEventListener("click", () => saveConsent("rejected"));
      const accept = document.createElement("button");
      accept.type = "button";
      accept.className = "px-accept";
      accept.textContent = "Accepter";
      accept.addEventListener("click", () => saveConsent("accepted"));
      actions.append(refuse, accept);
      panel.append(heading, paragraph, counterInfo, counterOptOut, policy, actions);
      wrap.insertBefore(panel, manage);
      manage.setAttribute("aria-expanded", "true");
    }
    manage.addEventListener("click", () => {
      if (panel) {
        panel.remove();
        panel = null;
        manage.setAttribute("aria-expanded", "false");
      } else showPanel();
    });
    document.body.appendChild(wrap);
    if (choice === "accepted") loadAnalytics();
    if (choice !== "accepted" && choice !== "rejected") showPanel();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", render, { once: true });
  } else render();
})();