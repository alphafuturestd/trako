import { campaignParams } from "./attribution.js";

const id = document.querySelector('meta[name="trako-ga4"]')?.content;
const settings = document.querySelector("#analytics-settings");
const panel = document.querySelector("#analytics-consent");
if (/^G-[A-Z0-9]+$/.test(id ?? "") && settings && panel) setup();

function setup() {
  const language = document.documentElement.lang === "ro" ? "ro-RO" : document.documentElement.lang;
  const key = "trako-analytics-consent-v1";
  const disabled = "ga-disable-" + id;
  const canonical = new URL(document.querySelector('link[rel="canonical"]').href);
  const attribution = campaignParams(new URL(location.href));
  const measuredPage = new URL(canonical);
  measuredPage.search = attribution.toString();
  const referrer = document.referrer ? new URL(document.referrer) : null;
  const placements = new Set(["header", "hero", "main_content", "footer"]);
  const sections = new Set(["how", "promotion", "faq", "main", "entry"]);
  const socials = new Set(["tiktok", "youtube", "instagram", "facebook"]);
  const questionIds = new Set(["video_requirements", "platforms", "views", "video_removal", "reward", "play_review"]);
  const once = new Set();
  const observers = new Map();
  let initialized = false;
  let consent = readConsent();
  window[disabled] = true;

  function readConsent() {
    try { return localStorage.getItem(key); } catch { return null; }
  }

  function command() { window.dataLayer.push(arguments); }

  function enable() {
    window[disabled] = false;
    if (initialized) {
      command("consent", "update", { analytics_storage: "granted" });
      return;
    }
    initialized = true;
    window.dataLayer = window.dataLayer || [];
    const advertising = { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied" };
    command("consent", "default", { ...advertising, analytics_storage: "granted" });
    command("js", new Date());
    command("config", id, {
      ...advertising,
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      page_location: measuredPage.href,
      page_referrer: referrer && ["https:", "http:"].includes(referrer.protocol) ? referrer.origin + "/" : "",
      ignore_referrer: referrer?.origin === location.origin,
      language,
    });
    const script = document.createElement("script");
    script.async = true;
    script.referrerPolicy = "strict-origin";
    script.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(id);
    document.head.append(script);
  }

  // Only these call sites construct events. Values come from fixed UI identifiers.
  function event(name, params = {}) {
    if (consent !== "accepted" || !initialized) return false;
    command("event", name, { language, ...params, send_to: id });
    return true;
  }

  function recordOnce(name) {
    if (!once.has(name) && event(name)) once.add(name);
  }

  function trackVisible() {
    if (consent !== "accepted") return;
    for (const [selector, name] of [
      ["#promotion", "promo_section_view"],
      ["#campaign-rules, [data-campaign-rules]", "campaign_rules_view"],
      ["#faq", "faq_section_view"],
    ]) {
      if (once.has(name) || observers.has(name)) continue;
      const element = document.querySelector(selector);
      if (!element) continue;
      if (!("IntersectionObserver" in window)) continue;
      const watcher = new IntersectionObserver(entries => {
        if (entries.some(entry => entry.isIntersecting) && consent === "accepted") {
          recordOnce(name);
          watcher.disconnect();
          observers.delete(name);
        }
      });
      observers.set(name, watcher);
      watcher.observe(element);
    }
  }

  function stopObservers() {
    for (const watcher of observers.values()) watcher.disconnect();
    observers.clear();
  }

  function clearCookies() {
    for (const cookie of document.cookie.split(";")) {
      const name = cookie.split("=")[0].trim();
      if (!/^_ga(?:_[A-Z0-9]+)?$/i.test(name)) continue;
      document.cookie = name + "=; Max-Age=0; Path=/";
      document.cookie = name + "=; Max-Age=0; Path=/; Domain=" + location.hostname;
    }
  }

  function choose(value) {
    consent = value;
    try { localStorage.setItem(key, value); } catch { /* Choice still applies on this page. */ }
    panel.hidden = true;
    settings.focus({ preventScroll: true });
    if (value === "accepted") {
      enable();
      trackVisible();
    } else {
      window[disabled] = true;
      if (initialized) command("consent", "update", { analytics_storage: "denied" });
      stopObservers();
      clearCookies();
    }
  }

  panel.querySelector("[data-analytics-accept]").addEventListener("click", () => choose("accepted"));
  panel.querySelector("[data-analytics-decline]").addEventListener("click", () => choose("declined"));
  settings.hidden = false;
  settings.addEventListener("click", () => {
    event("cookie_settings_open");
    panel.hidden = false;
    panel.querySelector("[data-analytics-decline]").focus();
  });
  window.addEventListener("storage", change => {
    if (change.key !== key || change.newValue === consent) return;
    if (change.newValue === "accepted") {
      consent = "accepted";
      panel.hidden = true;
      enable();
      trackVisible();
    } else {
      consent = change.newValue;
      window[disabled] = true;
      if (initialized) command("consent", "update", { analytics_storage: "denied" });
      stopObservers();
      panel.hidden = consent !== null;
    }
  });
  panel.hidden = consent === "accepted" || consent === "declined";
  if (consent === "accepted") {
    enable();
    trackVisible();
  }

  document.addEventListener("click", click => {
    const control = click.target.closest("a, button, summary");
    if (!control) return;
    const placement = control.closest("header") ? "header" : control.closest("footer") ? "footer" :
      control.closest(".hero") ? "hero" : "main_content";
    const fixedPlacement = control.dataset.analyticsPlacement;
    const where = placements.has(fixedPlacement) ? fixedPlacement : placement;
    if (control.matches("a[data-language]")) {
      const target = control.hreflang === "ro" ? "ro-RO" : control.hreflang;
      if (target !== language) event("language_switch", { from_language: language, to_language: target });
    } else if (control.dataset.analyticsEvent === "social_link_click" && socials.has(control.dataset.analyticsId)) {
      event("social_link_click", { platform: control.dataset.analyticsId, placement: where });
    } else if (control.matches('a[href^="https://play.google.com/store/apps/details?id=com.truckwatch"]')) {
      event("download_app_click", { placement: where });
    } else if (control.matches('.hero a[href="#promotion"], #promotion a[href="#entry"]')) {
      event("promo_cta_click", { placement: where });
    } else if (control.matches('a[href="privacy.html"], a[data-analytics-id="app_privacy"]')) {
      event("privacy_policy_click", { placement: where });
    } else if (control.matches('a[href^="mailto:"]')) {
      event("contact_developer_click", { placement: where });
    } else if (control.matches('.primary-nav a, .footer-links a, .brand, .skip, .legal > a[href="./"], #copy-email, .languages > summary, #promotion a[href="terms.html"]')) {
      const href = control.getAttribute("href");
      const anchor = href?.split("#")[1];
      if (control.matches(".primary-nav a, .footer-links a, .brand, .skip, .legal > a[href='./']")) {
        const element_id = sections.has(anchor) ? anchor : href === "terms.html" ? "campaign_terms" : "home";
        event("navigation_click", { element_id, placement: where });
      } else {
        const element_id = control.id === "copy-email" ? "copy_contact" :
          control.matches("summary") ? "language_menu" : "campaign_terms";
        event("ui_interaction", { element_id, element_type: control.localName, placement: where });
      }
    }

    if (control.matches("a") && attribution.size) {
      const destination = new URL(control.href);
      if (destination.origin === location.origin && destination.pathname !== location.pathname) {
        for (const [name, value] of attribution) {
          if (!destination.searchParams.has(name)) destination.searchParams.set(name, value);
        }
        control.href = destination.href;
      }
    }
  });

  for (const details of document.querySelectorAll("#faq details[data-analytics-id]")) {
    details.addEventListener("toggle", () => {
      const questionId = details.dataset.analyticsId;
      if (details.open && questionIds.has(questionId)) event("campaign_faq_open", { question_id: questionId });
    });
  }
  const form = document.querySelector("#entry-form");
  if (form) {
    for (const type of ["focusin", "pointerdown", "change"]) {
      form.addEventListener(type, () => recordOnce("campaign_application_start"));
    }
    form.addEventListener("trako:validation-error", ({ detail }) => {
      if (detail === "platform" || detail === "video") event("campaign_application_validation_error", { field_id: detail });
    });
    form.addEventListener("trako:email-attempt", () => event("campaign_application_email_click"));
  }
}
