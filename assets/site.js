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

if (typeof module !== "undefined") {
  module.exports = { parseVideoLink, emailDraft, isVideoFromPlatform };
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
    const supportedHosts = JSON.parse(form.dataset.hosts);
    const fields = [...form.querySelectorAll("input, select")];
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
      const hosts = Object.hasOwn(supportedHosts, platform.value) ? supportedHosts[platform.value] : null;
      const invalid = fields.filter(input => {
        if (input === platform) return !hosts;
        if (input.id === "video") return !video || (hosts != null && !isVideoFromPlatform(video, hosts));
        return false;
      });
      fields.forEach(input => showError(input, invalid.includes(input)));
      if (invalid.length) {
        for (const input of invalid) {
          form.dispatchEvent(new CustomEvent("trako:validation-error", { detail: input.id }));
        }
        status.textContent = "";
        invalid[0].focus();
        return;
      }
      const values = fields.filter(input => input.required || input.value.trim()).map(input => [
        input.labels[0].textContent,
        input === platform ? platform.selectedOptions[0].textContent :
          input.id === "video" ? video : input.value.trim(),
      ]);
      status.textContent = form.dataset.draft;
      form.dispatchEvent(new Event("trako:email-attempt"));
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
