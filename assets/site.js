"use strict";

function parseVideoLink(value) {
  try {
    const url = new URL(value);
    const hostname = url.hostname.toLowerCase().replace(/\.$/, "");
    const nonPublic = /(^|\.)(localhost|local|internal|test|invalid|example)$/.test(hostname);
    const bareIp = /^\d+(\.\d+){3}$/.test(hostname) || hostname.startsWith("[");
    if (!["https:", "http:"].includes(url.protocol) || url.username || url.password ||
        !hostname.includes(".") || nonPublic || bareIp) return null;
    return url.href;
  } catch {
    return null;
  }
}

function emailDraft(email, subject, items) {
  const body = items.map(([label, value]) => label + ": " + value).join("\r\n");
  return "mailto:" + email + "?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
}

function isVideoFromPlatform(video, hosts) {
  if (!video || !hosts) return false;
  const hostname = new URL(video).hostname.toLowerCase().replace(/\.$/, "");
  return hosts.some(host => hostname === host || hostname.endsWith("." + host));
}

function isPublicationDateValid(value, today, campaign) {
  function dayNumber(isoDate) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) return NaN;
    const millis = Date.parse(isoDate);
    if (!Number.isFinite(millis) || new Date(millis).toISOString().slice(0, 10) !== isoDate) return NaN;
    return millis / 86_400_000;
  }
  const day = dayNumber(value);
  const elapsed = dayNumber(today) - day;
  return elapsed >= 0 && elapsed <= campaign.submissionDays &&
    (!campaign.starts || day >= dayNumber(campaign.starts)) &&
    (!campaign.ends || day <= dayNumber(campaign.ends));
}

if (typeof module !== "undefined") {
  module.exports = { parseVideoLink, emailDraft, isVideoFromPlatform, isPublicationDateValid };
}

if (typeof document !== "undefined") {
  for (const link of document.querySelectorAll("[data-language]")) {
    link.addEventListener("click", () => {
      const destination = new URL(link.href);
      destination.hash = location.hash;
      link.href = destination.href;
    });
  }

  const form = document.querySelector("#entry-form");
  if (form) {
    form.noValidate = true;
    const campaign = JSON.parse(form.dataset.campaign);
    const fields = [...form.querySelectorAll("input:not([type=checkbox]), select, textarea")];
    const status = document.querySelector("#form-status");
    form.querySelector("button[type=submit]").disabled = false;
    function showError(input, invalid) {
      const error = document.getElementById(input.id + "-error");
      if (error) error.textContent = invalid ? input.dataset.error : "";
      if (invalid) input.setAttribute("aria-invalid", "true");
      else input.removeAttribute("aria-invalid");
    }

    for (const input of fields) input.addEventListener("input", () => showError(input, false));
    form.addEventListener("submit", event => {
      event.preventDefault();
      const video = parseVideoLink(form.elements.video.value.trim());
      const platform = form.elements.platform;
      const hosts = Object.hasOwn(campaign.hosts, platform.value) ? campaign.hosts[platform.value] : null;
      const now = new Date();
      const today = [now.getFullYear(), now.getMonth() + 1, now.getDate()]
        .map(number => String(number).padStart(2, "0")).join("-");
      const invalid = fields.filter(input => {
        const value = input.value.trim();
        switch (input.id) {
          case "platform": return !hosts;
          case "video": return !video || (hosts != null && !isVideoFromPlatform(video, hosts));
          case "published": return !isPublicationDateValid(value, today, campaign);
          case "views": return !/^\d+$/.test(value) || !Number.isSafeInteger(Number(value)) ||
              Number(value) < campaign.minimumViews;
          default: return input.required && !value;
        }
      });
      fields.forEach(input => showError(input, invalid.includes(input)));
      if (invalid.length) {
        status.textContent = "";
        invalid[0].focus();
        return;
      }
      const values = fields.map(input => [
        input.labels[0].textContent,
        input === platform ? platform.selectedOptions[0].textContent :
          input.id === "video" ? video : input.value.trim(),
      ]);
      values.push([form.dataset.consentLabel,
        form.elements.repost_consent.checked ? form.dataset.consentYes : form.dataset.consentNo]);
      status.textContent = form.dataset.draft;
      location.href = emailDraft(form.dataset.email, form.dataset.subject, values);
    });

    document.querySelector("#copy-email").addEventListener("click", async () => {
      const output = document.querySelector("#copy-status");
      try {
        await navigator.clipboard.writeText(form.dataset.email);
        output.textContent = form.dataset.copied;
      } catch {
        const address = document.querySelector(".copy-row .email");
        const range = document.createRange();
        range.selectNodeContents(address);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        output.textContent = form.dataset.copyFailed;
      }
    });
  }

  if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const reveal = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.remove("reveal-pending");
          reveal.unobserve(entry.target);
        }
      }
    }, { rootMargin: "80px" });
    for (const section of document.querySelectorAll(".section")) {
      if (section.getBoundingClientRect().top <= innerHeight + 80) continue;
      section.classList.add("reveal-ready", "reveal-pending");
      section.addEventListener("focusin", () => section.classList.remove("reveal-pending"), { once: true });
      reveal.observe(section);
    }
  }
}
