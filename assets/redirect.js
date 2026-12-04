import { campaignParams } from "./attribution.js";

(() => {
  const entries = new Map(
    Array.from(document.querySelectorAll("[data-entry-language]"), link => [
      link.hreflang.toLowerCase(), new URL(link.href)
    ])
  );
  const requested = new URLSearchParams(location.search).get("lang");
  const preferred = [requested, ...(navigator.languages || []), navigator.language];
  for (const tag of [...preferred, "uk"]) {
    if (!tag) continue;
    const code = tag.toLowerCase();
    const destination = entries.get(code) || entries.get(code.split("-")[0]);
    if (!destination) continue;
    destination.search = campaignParams(new URL(location.href)).toString();
    destination.hash = location.hash;
    location.replace(destination.href);
    return;
  }
})();
