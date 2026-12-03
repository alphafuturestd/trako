(() => {
  const available = new Set(["uk", "en", "ru"]);
  const browser = (navigator.languages || [navigator.language]).map(tag => tag?.split("-")[0]?.toLowerCase());
  const language = browser.find(code => available.has(code)) || "uk";
  location.replace("./" + language + "/" + location.hash);
})();
