/* Library page: the whole collection is in the page, so search, filters and
   sorting happen here without a round trip. Edits go through the JSON API. */
(function () {
  const data = JSON.parse(document.getElementById("libraryData").textContent);
  const $ = (id) => document.getElementById(id);
  const BATCH = 60;
  const SORTS = ["title", "writer", "artist", "volume", "value", "added"];

  let comics = data.comics;
  let visible = [];
  let rendered = 0;
  let openId = null;
  let menuId = null;
  let menuButton = null;

  const collator = new Intl.Collator("en", { numeric: true, sensitivity: "base" });
  const money = new Intl.NumberFormat("en-GB", { style: "currency", currency: data.currency });

  // ---------- State, mirrored in the address so a view can be bookmarked ----------
  const params = new URLSearchParams(location.search);
  const defaultOrder = (sort) => (sort === "value" || sort === "added" ? "desc" : "asc");
  const state = {
    q: params.get("q") || "",
    series: params.get("series") || "",
    writer: params.get("writer") || "",
    missing: ["cover", "price"].includes(params.get("missing")) ? params.get("missing") : "",
    sort: SORTS.includes(params.get("sort")) ? params.get("sort") : "title",
    view: params.get("view") === "list" ? "list" : "grid",
  };
  state.order = ["asc", "desc"].includes(params.get("order")) ? params.get("order") : defaultOrder(state.sort);

  function saveState() {
    const next = new URLSearchParams();
    for (const key of ["q", "series", "writer", "missing"]) if (state[key]) next.set(key, state[key]);
    if (state.sort !== "title") next.set("sort", state.sort);
    if (state.order !== defaultOrder(state.sort)) next.set("order", state.order);
    if (state.view !== "grid") next.set("view", state.view);
    const query = next.toString();
    history.replaceState(null, "", "/comics" + (query ? "?" + query : ""));
  }

  // ---------- Search, filter and sort ----------
  const fold = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const people = (names) => names.split(",").map((name) => name.trim()).filter(Boolean);

  function index(comic) {
    const numbered = /^\d+$/.test(comic.volume);
    comic.number = fold(comic.volume);
    // A bare volume number only matches exactly, so "1" doesn't also find 10
    comic.text = [comic.title, comic.writer, comic.artist, comic.volume_title, numbered ? "" : comic.volume].map(fold).join("\n");
    return comic;
  }
  comics.forEach(index);

  function matches(comic, terms) {
    return (
      terms.every((term) => term === comic.number || comic.text.includes(term)) &&
      (!state.series || comic.series_slug === state.series) &&
      (!state.writer || people(comic.writer).includes(state.writer)) &&
      (state.missing !== "cover" || !comic.thumbnail_url) &&
      (state.missing !== "price" || comic.amount === null)
    );
  }

  const byShelf = (a, b) => collator.compare(a.title, b.title) || collator.compare(a.volume, b.volume) || a.id - b.id;
  const comparers = {
    title: (a, b) => collator.compare(a.title, b.title),
    writer: (a, b) => collator.compare(a.writer, b.writer),
    artist: (a, b) => collator.compare(a.artist, b.artist),
    volume: (a, b) => collator.compare(a.volume, b.volume),
    value: (a, b) => a.amount - b.amount,
    added: (a, b) => a.id - b.id,
  };

  function sortComics(list) {
    const direction = state.order === "desc" ? -1 : 1;
    return list.sort((a, b) => {
      if (state.sort === "value" && (a.amount === null) !== (b.amount === null)) return a.amount === null ? 1 : -1;
      return direction * comparers[state.sort](a, b) || byShelf(a, b);
    });
  }

  // ---------- Drawing ----------
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function icon(name) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    svg.setAttribute("class", "icon");
    svg.setAttribute("aria-hidden", "true");
    use.setAttribute("href", "#i-" + name);
    svg.append(use);
    return svg;
  }

  function volumeLabel(comic) {
    const volume = /^\d/.test(comic.volume) ? "Vol. " + comic.volume : comic.volume;
    return comic.volume_title ? `${volume}: ${comic.volume_title}` : volume;
  }

  function cover(comic) {
    const box = el("span", "cover");
    const showEmpty = () => {
      box.replaceChildren(document.createTextNode(comic.title));
      box.classList.add("cover-empty");
    };
    if (!comic.thumbnail_url) {
      showEmpty();
      return box;
    }
    const image = el("img");
    image.loading = "lazy";
    image.decoding = "async";
    image.alt = "";
    image.addEventListener("error", showEmpty);
    image.src = comic.thumbnail_url;
    box.append(image);
    return box;
  }

  function tile(comic) {
    const node = el("article", "tile");
    node.dataset.id = comic.id;
    const open = el("button", "tile-open");
    open.type = "button";
    const text = el("span", "tile-text");
    const foot = el("span", "tile-foot");
    foot.append(el("span", "tile-volume", volumeLabel(comic)));
    if (comic.amount !== null) foot.append(el("span", "tile-price", money.format(comic.amount)));
    text.append(el("span", "tile-title", comic.title), foot, el("span", "tile-creators", comic.writer === comic.artist ? comic.writer : `${comic.writer} / ${comic.artist}`));
    open.append(cover(comic), text);
    open.title = `${comic.title}, ${volumeLabel(comic)}`;
    const more = el("button", "icon-btn tile-more");
    more.type = "button";
    more.setAttribute("aria-label", `Options for ${comic.title}, ${volumeLabel(comic)}`);
    more.setAttribute("aria-haspopup", "true");
    more.setAttribute("aria-expanded", "false");
    more.append(icon("more"));
    node.append(open, more);
    return node;
  }

  function renderMore() {
    const batch = visible.slice(rendered, rendered + BATCH);
    if (!batch.length) return;
    rendered += batch.length;
    $("grid").append(...batch.map(tile));
    // Keep filling until the sentinel is off screen
    if (nearEnd()) renderMore();
  }
  const nearEnd = () => rendered < visible.length && $("sentinel").getBoundingClientRect().top < innerHeight + 600;
  addEventListener("scroll", () => nearEnd() && renderMore(), { passive: true });
  addEventListener("resize", () => nearEnd() && renderMore());

  function render() {
    closeMenus();
    const terms = fold(state.q).split(/\s+/).filter(Boolean);
    visible = sortComics(comics.filter((comic) => matches(comic, terms)));
    rendered = 0;
    $("grid").replaceChildren();
    $("grid").classList.toggle("is-list", state.view === "list");

    const filtered = Boolean(state.q.trim() || state.series || state.writer || state.missing);
    const noun = (n) => `${n} comic${n === 1 ? "" : "s"}`;
    $("count").textContent = filtered ? `${visible.length} of ${noun(comics.length)}` : noun(comics.length);
    $("clearFilters").hidden = !filtered;
    $("empty").hidden = visible.length > 0;
    $("emptyText").textContent = comics.length ? "No comics match that search." : "Your collection is empty.";
    $("emptyClear").hidden = !comics.length;
    $("emptyAdd").hidden = comics.length > 0;

    const missing = comics.filter((comic) => !comic.thumbnail_url).length;
    $("bulkBar").hidden = state.missing !== "cover" || !missing;
    if (!$("bulkImageSearch").disabled) $("bulkStatus").textContent = `${noun(missing)} without a cover`;

    for (const [id, key] of [["filterSeries", "series"], ["filterWriter", "writer"], ["filterMissing", "missing"]]) {
      $(id).value = state[key];
      $(id).classList.toggle("is-set", Boolean(state[key]));
    }
    $("sortBy").value = state.sort;
    $("sortOrder").dataset.order = state.order;
    $("sortOrder").setAttribute("aria-label", state.order === "asc" ? "Ascending; switch to descending" : "Descending; switch to ascending");
    document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === state.view)));
    saveState();
    renderMore();
  }

  function fillFilters() {
    const series = new Map();
    const writers = new Set();
    for (const comic of comics) {
      if (!series.has(comic.series_slug)) series.set(comic.series_slug, comic.title);
      people(comic.writer).forEach((name) => writers.add(name));
    }
    const fill = (select, options) => {
      select.length = 1;
      for (const [value, label] of options.sort((a, b) => collator.compare(a[1], b[1]))) select.add(new Option(label, value));
    };
    fill($("filterSeries"), [...series]);
    fill($("filterWriter"), [...writers].map((name) => [name, name]));
    if (!series.has(state.series)) state.series = "";
    if (!writers.has(state.writer)) state.writer = "";
  }

  // ---------- Server calls ----------
  async function api(path, method, body) {
    const options = { method };
    if (body) Object.assign(options, { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    let response;
    try {
      response = await fetch("/api/comics" + path, options);
    } catch {
      throw new Error("Couldn't reach the app. Check that it's still running.");
    }
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.error || "That didn't work. Try again.");
    return payload;
  }

  const find = (id) => comics.find((comic) => comic.id === id);

  // Refresh one tile in place so the scroll position and order hold still
  function refresh(comic) {
    index(comic);
    const old = document.querySelector(`.tile[data-id="${comic.id}"]`);
    if (old) old.replaceWith(tile(comic));
    if (openId === comic.id) showComic(comic);
  }

  const applyImage = (comic, image) =>
    Object.assign(comic, {
      thumbnail_url: image.thumbnail_url || "",
      provider_item_url: image.provider_item_url || "",
      attribution_label: image.attribution_label || "",
    });
  const applyPrice = (comic, price) =>
    Object.assign(comic, { amount: price.amount ?? null, price_source: price.source || "", sample_size: price.sample_size || 0 });

  let toastTimer;
  function toast(message) {
    // A modal panel covers the page, so its own status line speaks instead
    if ($("panel").open) return setStatus(message);
    $("toast").textContent = message;
    $("toast").hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => ($("toast").hidden = true), 4000);
  }

  function setStatus(message, isError) {
    $("panelStatus").textContent = message || "";
    $("panelStatus").classList.toggle("is-error", Boolean(isError));
  }

  // Runs an action for a comic, reporting progress only if that comic is still on show
  async function run(comic, working, action) {
    const report = (message, isError) => {
      if ($("panel").open && openId !== comic.id) return;
      $("panel").open ? setStatus(message, isError) : toast(message);
    };
    report(working);
    try {
      report(await action());
    } catch (error) {
      report(error.message, true);
    }
  }

  const findImage = (comic) =>
    run(comic, "Looking for a cover…", async () => {
      const image = await api(`/${comic.id}/image/candidates`, "POST");
      if (!image.thumbnail_url) return "No matching cover found.";
      refresh(applyImage(comic, image));
      return "Cover updated.";
    });

  // ---------- Detail panel ----------
  function showComic(comic) {
    $("panelCover").replaceChildren(cover(comic));
    $("panelTitle").textContent = comic.title;
    $("panelVolume").textContent = volumeLabel(comic);
    $("panelWriter").textContent = comic.writer;
    $("panelArtist").textContent = comic.artist;
    $("panelSeries").href = "/series/" + encodeURIComponent(comic.series_slug);
    const value = $("panelValue");
    value.textContent = comic.amount === null ? "Not set" : money.format(comic.amount) + " ";
    if (comic.amount !== null) {
      const n = comic.sample_size;
      value.append(el("small", "", comic.price_source === "manual" ? "set by you" : `from ${n} eBay listing${n === 1 ? "" : "s"}`));
    }
    const source = $("panelSource");
    source.textContent = comic.thumbnail_url ? "Your own image" : "No cover yet";
    if (comic.attribution_label) {
      source.textContent = "From ";
      if (/^https?:/.test(comic.provider_item_url)) {
        const link = el("a", "", comic.attribution_label);
        Object.assign(link, { href: comic.provider_item_url, target: "_blank", rel: "noopener" });
        source.append(link);
      } else source.append(comic.attribution_label);
    }
    document.querySelector('[data-panel="remove-image"]').hidden = !comic.thumbnail_url;
    const at = visible.indexOf(comic);
    $("panelPrev").disabled = at <= 0;
    $("panelNext").disabled = at < 0 || at >= visible.length - 1;
  }

  function setManual(shown) {
    $("manualForm").hidden = !shown;
    document.querySelector('[data-panel="manual"]').setAttribute("aria-expanded", String(shown));
  }
  function setConfirm(shown) {
    $("confirmDelete").hidden = !shown;
    document.querySelector('[data-panel="delete"]').hidden = shown;
  }
  function setEditing(comic, editing) {
    $("panelView").hidden = editing;
    $("editForm").hidden = !editing;
    if (!editing) return;
    const form = $("editForm");
    for (const name of ["title", "volume", "volume_title", "writer", "artist"]) form.elements[name].value = comic[name];
    form.elements.amount.value = comic.amount ?? "";
    form.elements.title.focus();
  }

  function openPanel(comic, mode) {
    openId = comic.id;
    setStatus("");
    setManual(false);
    setConfirm(mode === "delete");
    $("manualForm").reset();
    showComic(comic);
    if (!$("panel").open) $("panel").showModal();
    $("panel").scrollTop = 0;
    setEditing(comic, mode === "edit");
    if (mode === "delete") document.querySelector('[data-panel="cancel-delete"]').focus();
    else if (mode !== "edit") $("panelTitle").focus();
  }

  function step(offset) {
    const next = visible[visible.indexOf(find(openId)) + offset];
    if (next) openPanel(next);
  }

  $("panelPrev").addEventListener("click", () => step(-1));
  $("panelNext").addEventListener("click", () => step(1));
  $("panelClose").addEventListener("click", () => $("panel").close());
  $("panel").addEventListener("click", (event) => event.target === $("panel") && $("panel").close());
  $("panel").addEventListener("keydown", (event) => {
    if (event.target.matches("input") || !$("editForm").hidden) return;
    if (event.key === "ArrowLeft") step(-1);
    if (event.key === "ArrowRight") step(1);
  });
  $("panel").addEventListener("close", () => {
    const button = document.querySelector(`.tile[data-id="${openId}"] .tile-open`);
    openId = null;
    if (button) button.focus({ preventScroll: true });
  });

  $("panelWriter").addEventListener("click", () => {
    const writer = people(find(openId).writer)[0];
    $("panel").close();
    clearFilters();
    state.writer = writer;
    render();
    scrollTo(0, 0);
  });

  $("panelView").addEventListener("click", (event) => {
    const button = event.target.closest("[data-panel]");
    if (!button) return;
    const comic = find(openId);
    const actions = {
      edit: () => setEditing(comic, true),
      find: () => findImage(comic),
      manual: () => {
        setManual($("manualForm").hidden);
        if (!$("manualForm").hidden) $("manualForm").elements.image_url.focus();
      },
      "remove-image": () =>
        run(comic, "Removing cover…", async () => {
          refresh(applyImage(comic, await api(`/${comic.id}/image`, "DELETE")));
          return "Cover removed.";
        }),
      price: () =>
        run(comic, "Checking eBay…", async () => {
          const price = await api(`/${comic.id}/price/lookup`, "POST");
          if (price.amount === null) return "No matching eBay listings found.";
          refresh(applyPrice(comic, price));
          return price.source === "manual" ? "Kept the value you set." : "Value updated.";
        }),
      delete: () => {
        setConfirm(true);
        document.querySelector('[data-panel="cancel-delete"]').focus();
      },
      "cancel-delete": () => setConfirm(false),
      "confirm-delete": () =>
        run(comic, "Deleting…", async () => {
          await api(`/${comic.id}`, "DELETE");
          comics = comics.filter((other) => other !== comic);
          $("panel").close();
          fillFilters();
          rerender();
          return `${comic.title}, ${volumeLabel(comic)} deleted.`;
        }),
    };
    actions[button.dataset.panel]();
  });

  $("manualForm").addEventListener("submit", (event) => {
    event.preventDefault();
    const comic = find(openId);
    const image_url = event.target.elements.image_url.value.trim();
    run(comic, "Saving cover…", async () => {
      refresh(applyImage(comic, await api(`/${comic.id}/image/manual`, "POST", { image_url })));
      event.target.reset();
      setManual(false);
      return "Cover saved.";
    });
  });

  $("cancelEdit").addEventListener("click", () => {
    setStatus("");
    setEditing(find(openId), false);
  });
  $("editForm").addEventListener("submit", (event) => {
    event.preventDefault();
    const comic = find(openId);
    const values = Object.fromEntries(new FormData(event.target));
    const amount = values.amount.trim();
    delete values.amount;
    run(comic, "Saving…", async () => {
      Object.assign(comic, await api(`/${comic.id}`, "PUT", values));
      // Only touch the value if it changed, so an eBay estimate isn't marked as manual
      if (amount !== String(comic.amount ?? "")) {
        applyPrice(comic, amount ? await api(`/${comic.id}/price`, "PUT", { amount }) : (await api(`/${comic.id}/price`, "DELETE"), {}));
      }
      index(comic);
      fillFilters();
      rerender();
      if (openId === comic.id) {
        showComic(comic);
        setEditing(comic, false);
        $("panelTitle").focus();
      }
      return "Changes saved.";
    });
  });

  // Redraw after an edit without losing your place
  function rerender() {
    const top = scrollY;
    const shown = rendered;
    render();
    while (rendered < Math.min(shown, visible.length)) renderMore();
    scrollTo(0, top);
  }

  // The chat changed the collection: fetch it again and redraw in place
  document.addEventListener("comics:changed", async (event) => {
    event.preventDefault();
    try {
      comics = await api("", "GET");
      comics.forEach(index);
    } catch {
      return toast("Reload the page to see the latest changes.");
    }
    fillFilters();
    rerender();
    const comic = openId === null ? null : find(openId);
    if (comic) showComic(comic);
    else if ($("panel").open) $("panel").close();
  });

  // ---------- Menus ----------
  function closeMenus() {
    $("tileMenu").hidden = true;
    if (menuButton) menuButton.setAttribute("aria-expanded", "false");
    menuButton = null;
  }

  function openTileMenu(button, comic) {
    closeMenus();
    menuId = comic.id;
    menuButton = button;
    button.setAttribute("aria-expanded", "true");
    const menu = $("tileMenu");
    menu.hidden = false;
    const at = button.getBoundingClientRect();
    const below = at.bottom + 6 + menu.offsetHeight < innerHeight;
    menu.style.left = `${Math.max(8, at.right - menu.offsetWidth) + scrollX}px`;
    menu.style.top = `${(below ? at.bottom + 6 : at.top - menu.offsetHeight - 6) + scrollY}px`;
    menu.querySelector("button").focus();
  }

  $("grid").addEventListener("click", (event) => {
    const node = event.target.closest(".tile");
    if (!node) return;
    const comic = find(Number(node.dataset.id));
    const more = event.target.closest(".tile-more");
    if (more) more === menuButton ? closeMenus() : openTileMenu(more, comic);
    else if (event.target.closest(".tile-open")) openPanel(comic);
  });

  $("tileMenu").addEventListener("click", (event) => {
    const action = event.target.dataset.action;
    if (!action) return;
    const comic = find(menuId);
    closeMenus();
    action === "find" ? findImage(comic) : openPanel(comic, action);
  });

  document.addEventListener("click", (event) => {
    if (!event.target.closest(".menu, .tile-more")) closeMenus();
  });

  document.addEventListener("keydown", (event) => {
    if (menuButton) {
      const items = [...$("tileMenu").querySelectorAll("button")];
      if (event.key === "Escape") {
        const button = menuButton;
        closeMenus();
        button.focus();
      } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        const move = event.key === "ArrowDown" ? 1 : -1;
        items[(items.indexOf(document.activeElement) + move + items.length) % items.length].focus();
      }
    }
  });

  // ---------- Toolbar ----------
  function clearFilters() {
    Object.assign(state, { q: "", series: "", writer: "", missing: "" });
    $("librarySearch").value = "";
  }

  $("librarySearch").value = state.q;
  $("librarySearch").addEventListener("input", (event) => {
    state.q = event.target.value;
    render();
    scrollTo(0, 0);
  });
  document.querySelector(".searchbox").addEventListener("submit", (event) => {
    event.preventDefault();
    $("librarySearch").blur();
  });
  for (const [id, key] of [["filterSeries", "series"], ["filterWriter", "writer"], ["filterMissing", "missing"]]) {
    $(id).addEventListener("change", (event) => {
      state[key] = event.target.value;
      render();
    });
  }
  $("sortBy").addEventListener("change", (event) => {
    state.sort = event.target.value;
    state.order = defaultOrder(state.sort);
    render();
  });
  $("sortOrder").addEventListener("click", () => {
    state.order = state.order === "asc" ? "desc" : "asc";
    render();
  });
  document.querySelectorAll("[data-view]").forEach((button) =>
    button.addEventListener("click", () => {
      state.view = button.dataset.view;
      render();
    }),
  );
  for (const id of ["clearFilters", "emptyClear"]) {
    $(id).addEventListener("click", () => {
      clearFilters();
      render();
      $("librarySearch").focus();
    });
  }

  $("bulkImageSearch").addEventListener("click", async (event) => {
    event.target.disabled = true;
    $("bulkStatus").textContent = "Looking for covers. This can take a minute…";
    try {
      const { summary } = await api("/images/bulk-search", "POST", { skip_existing: true });
      $("bulkStatus").textContent = `Found ${summary.selected}, no match for ${summary.no_image}, ${summary.failed} failed.`;
      if (summary.selected) setTimeout(() => location.reload(), 1500);
    } catch (error) {
      $("bulkStatus").textContent = error.message;
    }
    event.target.disabled = false;
  });

  const linked = find(Number(params.get("comic")));
  fillFilters();
  render();
  // Links from other pages, such as /comics?comic=12, open straight to that comic
  if (linked) openPanel(linked, params.get("edit") ? "edit" : undefined);
})();
