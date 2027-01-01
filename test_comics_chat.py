import json
import threading

import anthropic
import httpx2
import pytest

import app as app_module
import comics_mcp
from comics_chat import Chat
from test_image_api import configure_test_app

NEW = {"title": "Saga", "volume": "2", "writer": "Brian K. Vaughan", "artist": "Fiona Staples"}


def say(text, citations=()):
    return {"type": "text", "text": text, "citations": list(citations)}


def use(name, call_id="t1", **arguments):
    return {"type": "tool_use", "id": call_id, "name": name, "input": arguments}


def sse(blocks, stop):
    """A Claude reply in the API's own streaming format, so the real SDK parses it."""
    events = [{"type": "message_start", "message": {
        "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "content": [],
        "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1000, "output_tokens": 1}}}]
    for i, block in enumerate(blocks):
        if block["type"] == "text":
            start, deltas = {"type": "text", "text": ""}, [{"type": "text_delta", "text": block["text"]}]
            deltas += [{"type": "citations_delta", "citation": c} for c in block["citations"]]
        elif "input" in block:
            start = {**block, "input": {}}
            deltas = [{"type": "input_json_delta", "partial_json": json.dumps(block["input"])}]
        else:
            start, deltas = block, []
        events.append({"type": "content_block_start", "index": i, "content_block": start})
        events += [{"type": "content_block_delta", "index": i, "delta": d} for d in deltas]
        events.append({"type": "content_block_stop", "index": i})
    events.append({"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
                   "usage": {"output_tokens": 100}})
    events.append({"type": "message_stop"})
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)


class FakeClaude:
    def __init__(self):
        self.replies, self.requests = [], []

    def will(self, *blocks, stop=None):
        self.replies.append((blocks, stop or ("tool_use" if any(b["type"] == "tool_use" for b in blocks) else "end_turn")))

    def handle(self, request):
        self.requests.append(json.loads(request.content))
        reply = self.replies.pop(0)
        if isinstance(reply, int):
            return httpx2.Response(reply, json={"type": "error", "error": {"type": "error", "message": "no"}})
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, text=sse(*reply))

    def client(self):
        return anthropic.Anthropic(api_key="test", max_retries=0, base_url="http://claude", http_client=anthropic.DefaultHttpxClient(
            transport=httpx2.MockTransport(self.handle)))


@pytest.fixture
def setup(monkeypatch, tmp_path):
    web, _ = configure_test_app(monkeypatch, tmp_path)
    monkeypatch.setattr(comics_mcp, "client", httpx2.Client(
        transport=httpx2.WSGITransport(app=app_module.app), base_url="http://test"))
    claude = FakeClaude()
    monkeypatch.setattr(app_module, "chat", Chat(claude.client))

    def post(path, **body):
        response = web.post(f"/api/chat/{path}", json=body)
        if response.status_code != 200:
            return response.status_code
        return [e for e in map(json.loads, response.get_data(as_text=True).splitlines()) if e["type"] != "ping"]

    return web, claude, post


def owned():
    return sorted((c.title, c.volume) for c in app_module.comic_service.get_all_comics())


def kinds(events):
    return [e["type"] for e in events]


def test_answers_using_read_tools_without_asking(setup):
    web, claude, post = setup
    claude.will(use("search_comics", query="saga"))
    claude.will(say("You own one."))
    events = post("messages", text="Do I have Saga?")

    assert kinds(events) == ["end_text", "activity", "text", "end_text", "done"]
    result = claude.requests[1]["messages"][-1]["content"][0]
    assert result["tool_use_id"] == "t1" and '"total":1' in result["content"] and not result["is_error"]
    assert events[-1]["cost"] == pytest.approx(0.012)
    assert [t["kind"] for t in web.get("/api/chat").get_json()["transcript"]] == ["user", "assistant"]


def test_change_waits_for_approval_and_runs_what_was_shown(setup):
    _, claude, post = setup
    claude.will(use("add_comics", comics=[NEW]))
    events = post("messages", text="Add Saga 2")
    change = next(e for e in events if e["type"] == "approval")["changes"][0]
    assert change["title"] == "Add 1 comic" and "Saga, volume 2" in change["lines"][0]
    assert owned() == [("Saga", "1")]

    claude.will(say("Added."))
    events = post("decisions", decisions={"t1": True})
    assert "changed" in kinds(events) and owned() == [("Saga", "1"), ("Saga", "2")]
    assert post("decisions", decisions={"t1": True}) == 409  # can't be approved twice


def test_declining_or_moving_on_changes_nothing(setup):
    _, claude, post = setup
    delete = use("delete_comics", comics=[{"id": 1, "title": "Saga", "volume": "1"}])
    claude.will(delete)
    claude.will(say("Fine."))
    post("messages", text="Delete Saga 1")
    assert "changed" not in kinds(post("decisions", decisions={"t1": False}))
    assert "declined" in claude.requests[-1]["messages"][-1]["content"][0]["content"]

    claude.will({**delete, "id": "t2"})
    claude.will(say("OK."))
    post("messages", text="Delete it")
    post("messages", text="Actually, how many do I own?")
    last = claude.requests[-1]["messages"][-1]["content"]
    assert last[0]["is_error"] and last[1]["text"].startswith("Actually")
    assert post("decisions", decisions={"t2": True}) == 409
    assert owned() == [("Saga", "1")]


def test_every_waiting_change_needs_its_own_decision(setup):
    _, claude, post = setup
    claude.will(use("search_comics", "r"), use("add_comics", "a", comics=[NEW]),
                use("edit_comics", "b", edits=[{"id": 1, "value": 9}]))
    changes = post("messages", text="Do both")[-2]["changes"]
    assert changes[1]["lines"] == ["Saga, volume 1: value from not set to £9.00"]
    assert post("decisions", decisions={"a": True}) == 409
    assert post("decisions", decisions={"a": True, "b": "yes"}) == 400

    claude.will(say("Done."))
    post("decisions", decisions={"a": False, "b": True})
    assert owned() == [("Saga", "1")] and app_module.comic_price_service.get(1).amount == 9
    answers = claude.requests[-1]["messages"][-1]["content"]
    assert [(a["tool_use_id"], a["is_error"]) for a in answers] == [("r", False), ("a", True), ("b", False)]


def test_impossible_changes_go_back_to_claude_not_the_user(setup):
    _, claude, post = setup
    claude.will(use("delete_comics", comics=[{"id": 99, "title": "X", "volume": "1"}]), use("add_comics", "t2", comics=[{}]))
    claude.will(say("I can't find that."))
    assert "approval" not in kinds(post("messages", text="Delete X"))
    assert all(r["is_error"] for r in claude.requests[-1]["messages"][-1]["content"])


def test_web_search_shows_query_and_sources(setup):
    _, claude, post = setup
    cite = {"type": "web_search_result_location", "url": "https://example.com/saga", "title": "Saga news",
            "cited_text": "x", "encrypted_index": "x"}
    claude.will({"type": "server_tool_use", "id": "s1", "name": "web_search", "input": {"query": "saga 13"}},
                {"type": "web_search_tool_result", "tool_use_id": "s1", "content": []}, stop="pause_turn")
    claude.will(say("It is out soon.", [cite, cite, {**cite, "url": "javascript:alert(1)"}]))
    events = post("messages", text="Is there a new Saga?")
    assert {"type": "activity", "text": "Searching the web for “saga 13”"} in events
    assert events[-2]["sources"] == [{"url": "https://example.com/saga", "title": "Saga news"}]


@pytest.mark.parametrize("reply, message", [
    (401, "sign-in"), (429, "too many"), (500, "couldn't answer"), (([say("no")], "refusal"), "safety checks")])
def test_problems_are_explained_and_can_be_retried(setup, reply, message):
    _, claude, post = setup
    claude.replies.append(reply)
    assert message in next(e for e in post("messages", text="Hi") if e["type"] == "error")["text"]
    claude.will(say("Hello"))
    post("messages", text="Hi")
    assert len(claude.requests[-1]["messages"]) == 1


def test_cut_off_tool_calls_never_run(setup):
    _, claude, post = setup
    claude.will(use("add_comics", comics=[NEW]), stop="max_tokens")
    events = post("messages", text="Add it")
    assert "approval" not in kinds(events) and "error" in kinds(events) and owned() == [("Saga", "1")]


def test_missing_sign_in_is_explained(setup, monkeypatch, tmp_path):
    _, _, post = setup
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    app_module.chat.make_client = anthropic.Anthropic
    assert "isn't connected" in post("messages", text="Hi")[0]["text"]


def test_stop_interrupts_a_silent_reply_and_keeps_history_valid(setup):
    web, claude, post = setup
    claude.will(use("search_comics"))
    claude.will(say("Too late."))
    answer, thinking, release = claude.handle, threading.Event(), threading.Event()
    abandoned = threading.Event()

    def slow_second_reply(request):
        if len(claude.requests) == 1:
            thinking.set()
            release.wait(5)
            abandoned.set()
            return httpx2.Response(500)
        return answer(request)
    claude.handle = slow_second_reply
    stream = app_module.chat.send("How many?")
    assert thinking.wait(5)
    assert web.get("/api/chat").get_json()["busy"]
    assert post("messages", text="Hello?") == 409

    web.post("/api/chat/stop")
    events = [json.loads(line) for line in "".join(stream).splitlines()]
    assert kinds(events)[-2:] == ["note", "done"]
    release.set()
    assert abandoned.wait(5)
    state = web.get("/api/chat").get_json()
    assert not state["busy"] and [t["kind"] for t in state["transcript"]] == ["user", "note"]

    claude.handle = answer
    claude.replies[:] = []
    claude.will(say("One."))
    assert "text" in kinds(post("messages", text="Carry on"))
    assert claude.requests[-1]["messages"][-2]["content"][0]["type"] == "tool_result"


def test_reply_finishes_without_its_reader_and_can_be_picked_up(setup):
    web, claude, _ = setup
    claude.will(say("Still here."))
    app_module.chat.send("Hi").close()  # the browser went away
    events = [json.loads(line) for line in web.get("/api/chat/events").get_data(as_text=True).splitlines()]
    assert events[0] == {"type": "text", "text": "Still here."} and events[-1]["type"] == "done"


def test_unexpected_failure_frees_the_chat(setup, monkeypatch):
    _, claude, post = setup
    claude.will(use("search_comics"))
    monkeypatch.setattr("comics_chat.run_tool", lambda *_: 1 / 0)
    assert "Something went wrong" in post("messages", text="Hi")[-2]["text"]
    claude.will(say("Back."))
    assert "text" in kinds(post("messages", text="Again"))


def test_history_only_grows_and_new_chat_clears_it(setup):
    web, claude, post = setup
    claude.will(use("search_comics"))
    claude.will(say("One."))
    claude.will(say("Yes."))
    post("messages", text="How many?")
    post("messages", text="Sure?")
    first, second, third = (r["messages"] for r in claude.requests)
    assert second[:len(first)] == first and third[:len(second)] == second
    assert web.delete("/api/chat").get_json()["transcript"] == []


def test_rejects_requests_other_sites_could_send(setup):
    web, _, _ = setup
    assert web.post("/api/chat/messages", data='{"text": "hi"}', content_type="text/plain").status_code == 400
    assert web.post("/api/chat/decisions", data='{"decisions": {}}', content_type="text/plain").status_code == 400
