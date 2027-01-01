/* Home: shelf filter and sort, and eBay value updates. */
(function () {
  const grid = document.getElementById("shelfGrid");
  const filter = document.getElementById("shelfFilter");
  const tiles = [...grid.children];
  const sorters = {
    title: (a, b) => a.dataset.title.localeCompare(b.dataset.title),
    count: (a, b) => b.dataset.count - a.dataset.count || a.dataset.title.localeCompare(b.dataset.title),
    recent: (a, b) => b.dataset.recent - a.dataset.recent,
  };
  const plain = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

  filter.addEventListener("input", () => {
    const words = plain(filter.value).split(/\s+/).filter(Boolean);
    tiles.forEach((tile) => { tile.hidden = !words.every((word) => plain(tile.dataset.search).includes(word)); });
    document.getElementById("shelfEmpty").hidden = tiles.some((tile) => !tile.hidden);
  });

  const sortButtons = document.querySelectorAll("[data-shelf-sort]");
  sortButtons.forEach((button) => button.addEventListener("click", () => {
    grid.append(...tiles.sort(sorters[button.dataset.shelfSort]));
    sortButtons.forEach((b) => b.setAttribute("aria-pressed", b === button));
  }));
})();

(function () {
  const $ = (id) => document.getElementById(id);
  const progress = $("priceProgress");
  if (!progress) return;
  const starters = [$("priceLookup"), $("priceRefresh")];
  const cancel = $("priceCancel");
  const confirmBox = $("priceConfirm");
  let cancelled = false;

  async function run(refresh) {
    const wasDisabled = starters.map((b) => b.disabled);
    starters.forEach((b) => { b.disabled = true; });
    cancelled = false;
    cancel.disabled = false;
    cancel.hidden = false;
    progress.textContent = "Searching eBay…";
    let afterId = 0, priced = 0, unmatched = 0;
    try {
      while (true) {
        const response = await fetch("/api/comics/prices/bulk-lookup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ after_id: afterId, limit: 10, refresh }),
        });
        const data = await response.json();
        if (!response.ok || data.stopped) throw new Error(data.error || data.stopped);
        priced += data.priced.length;
        unmatched += data.not_found.length + data.failed.length;
        afterId = data.next_after_id;
        const result = `${priced} priced, ${unmatched} with no usable listing`;
        if (!data.remaining || cancelled) {
          progress.textContent = `${data.remaining ? "Stopped" : "Done"}: ${result}. Reloading…`;
          break;
        }
        progress.textContent = `${result}. ${data.remaining} to go…`;
      }
      setTimeout(() => location.reload(), 1200);
    } catch (error) {
      progress.textContent = `Stopped: ${error.message}`;
      starters.forEach((b, i) => { b.disabled = wasDisabled[i]; });
      cancel.hidden = true;
    }
  }

  cancel.addEventListener("click", () => {
    cancelled = true;
    cancel.disabled = true;
    progress.textContent += " Stopping after this batch.";
  });
  $("priceLookup").addEventListener("click", () => { confirmBox.hidden = true; run(false); });
  $("priceRefresh").addEventListener("click", () => { confirmBox.hidden = false; $("priceConfirmYes").focus(); });
  $("priceConfirmNo").addEventListener("click", () => { confirmBox.hidden = true; $("priceRefresh").focus(); });
  $("priceConfirmYes").addEventListener("click", () => { confirmBox.hidden = true; run(true); });
})();
