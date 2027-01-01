/* Chat panel, on every page. The server holds the conversation; this draws it. */
(function () {
  const $ = (id) => document.getElementById(id);
  const panel = $("chat"), log = $("chatLog"), scroller = $("chatLogScroll"), form = $("chatForm"), input = $("chatInput");
  let busy = false; // while a reply is being written
  let waiting = [], decisions = {}, loaded = false, changed = false;

  const remember = (key, value) => { try { value ? sessionStorage.setItem(key, value) : sessionStorage.removeItem(key); } catch {} };
  const recall = (key) => { try { return sessionStorage.getItem(key) || ""; } catch { return ""; } };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  // ---------- Formatting: paragraphs, bold, lists and links, always built as text ----------
  function link(text, url) {
    const inApp = /^\/(comics|series|search)(?=[/?#]|$)/.test(url);
    if (!inApp && !/^https?:\/\//.test(url)) return document.createTextNode(text);
    const a = el("a", "", text);
    a.href = url;
    if (!inApp) Object.assign(a, { target: "_blank", rel: "noopener noreferrer", title: url });
    return a;
  }

  function inline(node, text) {
    const pattern = /\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)|(?<![\w*])\*([^\s*][^*]*)\*(?!\w)/g;
    let at = 0, match;
    while ((match = pattern.exec(text))) {
      node.append(text.slice(at, match.index));
      if (match[1]) inline(node.appendChild(el("strong")), match[1]);
      else if (match[4]) inline(node.appendChild(el("em")), match[4]);
      else node.append(link(match[2], match[3]));
      at = pattern.lastIndex;
    }
    node.append(text.slice(at));
    return node;
  }

  function format(node, text) {
    node.replaceChildren();
    let list = null, paragraph = null;
    for (const line of text.split("\n")) {
      const item = line.match(/^\s*(?:[-*•]|(\d+)[.)])\s+(.*)/);
      if (item) {
        const tag = item[1] ? "OL" : "UL";
        if (!list || list.tagName !== tag) {
          list = node.appendChild(el(tag));
          if (item[1]) list.start = Number(item[1]);
        }
        list.append(inline(el("li"), item[2]));
        paragraph = null;
      } else if (!line.trim()) {
        paragraph = null;
      } else {
        if (paragraph) paragraph.append(el("br"));
        else paragraph = node.appendChild(el("p"));
        inline(paragraph, line.replace(/^#+\s*/, ""));
        list = null;
      }
    }
  }

  // ---------- Entries ----------
  // Follow new text only while the reader is already at the bottom
  function keepUp(draw) {
    const following = scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight < 60;
    const result = draw();
    if (following) scroller.scrollTop = scroller.scrollHeight;
    return result;
  }
  const add = (node) => keepUp(() => { $("chatEmpty").hidden = true; log.append(node); return node; });

  function addSources(reply, sources) {
    if (!sources || !sources.length) return;
    const box = el("details", "chat-sources");
    box.append(el("summary", "", `${sources.length} source${sources.length === 1 ? "" : "s"}`));
    const list = box.appendChild(el("ul"));
    for (const source of sources) list.appendChild(el("li")).append(link(source.title, source.url));
    keepUp(() => reply.append(box));
  }

  function addReply(text, sources) {
    const reply = add(el("div", "chat-reply"));
    const body = reply.appendChild(el("div"));
    if (text) format(body, text);
    addSources(reply, sources);
    return { reply, body };
  }

  function changeCard(change) {
    const card = el("section", "chat-change");
    card.append(el("h3", "", change.title));
    const list = card.appendChild(el("ul"));
    for (const line of change.lines) list.append(el("li", "", line));
    return card;
  }

  function settle(card, approved) {
    card.querySelector(".row")?.remove();
    card.append(el("p", "hint", approved ? "Approved" : "Not approved"));
  }

  function askApproval(changes) {
    waiting = changes;
    decisions = {};
    for (const change of changes) {
      const card = changeCard(change);
      const row = card.appendChild(el("div", "row"));
      const yes = el("button", `button ${change.danger ? "button-danger" : "button-primary"}`, change.action);
      const no = el("button", "button", "Cancel");
      const decide = (approved) => {
        if (busy) return;
        decisions[change.id] = approved;
        settle(card, approved);
        if (Object.keys(decisions).length === waiting.length) {
          const body = { decisions };
          waiting = [];
          stream("decisions", body);
        }
      };
      yes.type = no.type = "button";
      yes.addEventListener("click", () => decide(true));
      no.addEventListener("click", () => decide(false));
      row.append(yes, no);
      card.dataset.waiting = "";
      add(card);
    }
  }

  function showCost(cost) {
    $("chatCost").textContent = !cost ? "" : cost < 0.01 ? "This chat: under $0.01" : `This chat: about $${cost.toFixed(2)}`;
  }

  // ---------- Talking to the server ----------
  function setBusy(text) {
    $("chatActivity").hidden = !text;
    $("chatActivity").textContent = text || "";
    $("chatSend").hidden = busy;
    $("chatStop").hidden = !busy;
    $("chatNew").disabled = busy;
  }

  async function stream(path, body) {
    busy = true;
    let current = null, text = "";
    setBusy("Thinking…");
    const handle = (event) => {
      if (event.type === "text") {
        if (!current) { current = addReply(); text = ""; }
        text += event.text;
        keepUp(() => format(current.body, text));
        setBusy("Writing…");
      } else if (event.type === "end_text") {
        if (current) addSources(current.reply, event.sources);
        current = null;
        setBusy("Thinking…");
      } else if (event.type === "activity") setBusy(event.text + "…");
      else if (event.type === "approval") askApproval(event.changes);
      else if (event.type === "changed") changed = true;
      else if (event.type === "note") add(el("p", "hint", event.text));
      else if (event.type === "error") add(el("p", "chat-error", event.text));
      else if (event.type === "done") showCost(event.cost);
    };
    try {
      const response = await fetch(`/api/chat/${path}`, body && {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
      if (!response.ok) throw new Error((await response.json()).error);
      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "", finished = false;
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        const lines = (buffer + value).split("\n");
        buffer = lines.pop();
        for (const line of lines) {
          const event = JSON.parse(line);
          finished = finished || event.type === "done";
          handle(event);
        }
      }
      if (!finished) throw new Error("The reply stopped early. Check what changed before trying again.");
    } catch (error) {
      add(el("p", "chat-error", error instanceof TypeError ? "Lost the connection to the app. Is it still running?" : error.message));
      // An approved change may have been saved before the connection went
      if (path === "decisions") changed = true;
    }
    busy = false;
    setBusy("");
    if (changed) showChanges();
  }

  function showChanges() {
    changed = false;
    const handled = !document.dispatchEvent(new CustomEvent("comics:changed", { cancelable: true }));
    const redrawable = location.pathname === "/" || location.pathname.startsWith("/series/");
    if (!handled && redrawable) location.reload();
  }

  function send(text) {
    if (busy || !text.trim()) return;
    for (const card of log.querySelectorAll("[data-waiting]")) if (card.querySelector(".row")) settle(card, false);
    waiting = [];
    add(el("p", "chat-user", text.trim()));
    scroller.scrollTop = scroller.scrollHeight;
    stream("messages", { text: text.trim() });
  }

  function draw(state) {
    log.replaceChildren();
    $("chatEmpty").hidden = state.transcript.length > 0;
    for (const entry of state.transcript) {
      if (entry.kind === "user") add(el("p", "chat-user", entry.text));
      else if (entry.kind === "assistant") addReply(entry.text, entry.sources);
      else if (entry.kind === "note") add(el("p", "hint", entry.text));
      else if (entry.kind === "error") add(el("p", "chat-error", entry.text));
      else {
        const card = changeCard(entry);
        settle(card, entry.approved);
        add(card);
      }
    }
    waiting = [];
    if (state.waiting.length) askApproval(state.waiting);
    showCost(state.cost);
    if (state.busy) stream("events");
    scroller.scrollTop = scroller.scrollHeight;
  }

  async function load(method) {
    try {
      const response = await fetch("/api/chat", { method });
      const state = await response.json();
      if (!response.ok) throw new Error(state.error);
      draw(state);
      loaded = true;
    } catch (error) {
      add(el("p", "chat-error", error instanceof TypeError ? "Couldn't reach the app. Is it still running?" : error.message));
    }
  }

  // ---------- Panel ----------
  function setOpen(open, focus) {
    panel.hidden = !open;
    document.body.classList.toggle("chat-open", open);
    $("chatToggle").setAttribute("aria-expanded", String(open));
    remember("chatOpen", open && "1");
    if (open && !loaded) load("GET");
    if (focus) (open ? input : $("chatToggle")).focus();
  }

  function fit() {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight + 2, 160) + "px";
  }

  $("chatToggle").addEventListener("click", () => setOpen(panel.hidden, true));
  $("chatClose").addEventListener("click", () => setOpen(false, true));
  $("chatNew").addEventListener("click", () => load("DELETE").then(() => input.focus()));
  $("chatStop").addEventListener("click", () => {
    setBusy("Stopping…");
    fetch("/api/chat/stop", { method: "POST" }).catch(() => {});
  });
  $("chatEmpty").addEventListener("click", (event) => event.target.matches("button") && send(event.target.textContent));
  panel.addEventListener("keydown", (event) => event.key === "Escape" && setOpen(false, true));
  input.addEventListener("input", () => { fit(); remember("chatDraft", input.value); });
  input.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
    event.preventDefault();
    form.requestSubmit();
  });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (busy || !input.value.trim()) return;
    const text = input.value;
    input.value = "";
    remember("chatDraft", "");
    fit();
    send(text);
  });

  input.value = recall("chatDraft");
  if (recall("chatOpen")) setOpen(true, false);
  fit();
})();
