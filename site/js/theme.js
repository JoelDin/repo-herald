// Runs before the page is painted, so the saved theme never flashes.
try {
  const theme = localStorage.getItem("herald:theme");
  if (theme) document.documentElement.dataset.theme = theme;
} catch {
  // Storage can be blocked: follow the system theme.
}
