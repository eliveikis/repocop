"""Sessions on RepoCop's pages: on the board's cards and under their repository, on requirement
and repository pages, in the sidebar when they need input, and as they change, read at little
cost."""

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from repocop.config import Settings
from tests.conftest import OWN_START, Inbox, add_requirement, add_skill, record_session, run_git
from tests.test_board import card, columns

HOOK = ".claude/hooks/session-events.sh"
PAGE = "/repositories/1/requirements/bulk-import.md"
WORKING = '<span class="status status-working">Working</span>'
NEEDS_INPUT = '<span class="status status-needs-input">Needs input</span>'
YOUR_TURN = '<span class="status status-your-turn">Your turn</span>'
PATH = "specs/changes/todo/bulk-import.md"


def checkout(settings: Settings) -> Path:
    return settings.repos_root / "sample"


@pytest.fixture
def registered(client: TestClient, settings: Settings, remote_repo: Path) -> Path:
    """Repository `sample` with bulk-import and search to do, and its checkout."""
    client.post("/repositories", data={"remote_url": str(remote_repo), "default_branch": "main"})
    add_requirement(checkout(settings), "bulk-import.md")
    add_requirement(checkout(settings), "search.md")
    return checkout(settings)


def record(repo: Path, *events: dict[str, Any], session: str = "one") -> None:
    record_session(repo, *events, session=session)


def sessions_in(html: str, key: str) -> str:
    """The session list, or a requirement's steps, a page shows under `key`."""
    found = re.search(
        rf'<div class="(?:sessions|steps)" id="[^"]+"[^>]*>\s*<input type="hidden" name="shown" '
        rf'value="{re.escape(key)}">(.*?)</div>',
        html,
        re.DOTALL,
    )
    assert found, f"no session list {key}"
    return found[1]


def steps_in(html: str, key: str) -> list[tuple[str | None, str | None]]:
    """The steps a requirement's history shows under `key`, as they read: each one's workflow,
    None for a session that has started none, and the state its pill shows, if any."""
    found = []
    for row in re.findall(r'<li class="step">(.*?)</li>', sessions_in(html, key), re.DOTALL):
        workflow = re.search(r"<code>([^<]*)</code>", row)
        state = re.search(r'class="status [^"]*">([^<]*)</span>', row)
        found.append((workflow[1] if workflow else None, state[1] if state else None))
    return found


def sidebar(html: str) -> str:
    found = re.search(r'<nav id="sidebar".*?</nav>', html, re.DOTALL)
    assert found
    return found[0]


def put_the_recorder_on_origin(repo: Path, hook_says: str = "") -> None:
    hook = repo / HOOK
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(f"#!/bin/sh\n{hook_says}\n")
    settings = '{"hooks": {"Stop": [{"hooks": [{"command": "' + HOOK + '"}]}]}}\n'
    (repo / ".claude" / "settings.json").write_text(settings)
    run_git("add", ".claude", cwd=repo)
    run_git("commit", "-qm", "Record sessions", cwd=repo)
    run_git("push", "-q", "origin", "main", cwd=repo)


def test_a_card_shows_its_latest_steps_newest_first_and_a_live_session_puts_it_in_progress(
    client: TestClient, registered: Path
) -> None:
    record(registered, {"event": "workflow", "ago": 50, "workflow": "implement", "argument": PATH})
    record(
        registered,
        {"event": "workflow", "ago": 40, "workflow": "review-requirement", "argument": PATH},
        {
            "event": "workflow",
            "ago": 30,
            "workflow": "complete-requirement-review",
            "argument": PATH,
        },
        {"event": "workflow", "ago": 20, "workflow": "review-branch", "argument": PATH},
        {"event": "workflow", "ago": 10, "workflow": "address-review", "argument": PATH},
        {"event": "closed", "ago": 5, "reason": "clear"},
        session="two",
    )
    record(registered, {"event": "closed", "branch": "search", "reason": "exit"}, session="three")
    html = client.get("/repositories/1").text
    assert columns(html)["in-progress"] == ["bulk-import"]
    assert columns(html)["to-do"] == ["search"]  # a closed session isn't work going on
    assert steps_in(card(html, "bulk-import"), "r:1:bulk-import") == [
        ("address-review", None),  # its session has closed: the step stays, with no state
        ("review-branch", None),
        ("complete-requirement-review", None),
        ("implement", "Working"),  # older than the latest three, but a session is still on it
    ]
    assert steps_in(card(html, "search"), "r:1:search") == []  # a closed session ran nothing


def test_a_session_on_no_requirement_shows_under_its_repository(
    client: TestClient, registered: Path
) -> None:
    record(registered, {"event": "turn-finished", "branch": "spike/try-a-thing"})
    record(registered, {"event": "turn-finished", "branch": "agent/bulk-import"}, session="two")
    html = client.get("/").text
    others = sessions_in(html, "o:1")
    assert "Other sessions" in others
    assert "<code>spike/try-a-thing</code>" in others
    assert "agent/bulk-import" not in others  # it shows on bulk-import's card
    assert steps_in(card(html, "bulk-import"), "r:1:bulk-import") == [(None, "Your turn")]


def test_requirement_and_repository_pages_show_their_sessions_escaped(
    client: TestClient, registered: Path
) -> None:
    record(
        registered,
        {
            "event": "waiting",
            "branch": "bulk-import",
            "waiting_for": "permission",
            "tool": "<script>x</script>",
        },
    )
    record(registered, {"event": "working", "branch": "elsewhere"}, session="two")
    page = client.get(PAGE).text
    assert steps_in(page, "p:1:bulk-import") == [(None, "Needs input")]
    assert "elsewhere" not in sessions_in(page, "p:1:bulk-import")
    everyone = sessions_in(client.get("/repositories/1").text, "a:1")
    assert (
        NEEDS_INPUT + ": permission to use <code>&lt;script&gt;x&lt;/script&gt;</code>" in everyone
    )
    assert f'<a href="http://testserver{PAGE}">bulk-import</a>' in everyone
    assert "<code>elsewhere</code>" in everyone
    assert "<script>x</script>" not in everyone


def test_the_sidebar_lists_the_sessions_that_need_input_on_every_page(
    client: TestClient, registered: Path
) -> None:
    record(registered, {"event": "waiting", "branch": "bulk-import", "waiting_for": "answer"})
    record(registered, {"event": "working", "branch": "search"}, session="two")
    for address in ("/", "/repositories/1", PAGE):
        nav = sidebar(client.get(address).text)
        assert "Needs input" in nav, address
        assert f'href="http://testserver{PAGE}"' in nav
        assert "sample · a question" in nav
        assert "search" not in nav


def test_every_page_keeps_its_sessions_current_and_the_refresh_runs_no_git(
    client: TestClient, registered: Path, git_calls: Callable[[], list[list[str]]]
) -> None:
    html = client.get("/").text  # each repository's log folder is known from here on
    poll = re.search(
        r'<div hidden hx-post="([^"]+)" hx-trigger="every 2s [^"]*" hx-swap="none" '
        r"hx-include=\"\[name='shown'\]\"></div>",
        html,
    )
    assert poll, "no refresh"
    record(registered, {"event": "waiting", "branch": "bulk-import", "waiting_for": "answer"})
    record(registered, {"event": "working", "branch": "spike"}, session="two")
    before = len(git_calls())
    implement = {"event": "workflow", "ago": 2, "workflow": "implement", "argument": PATH}
    record(registered, implement, session="three")
    review = {"event": "workflow", "ago": 5, "workflow": "review-branch", "argument": PATH}
    record(registered, review, {"event": "closed", "ago": 4}, session="four")
    keys = ["r:1:bulk-import", "d:1:bulk-import", "p:1:bulk-import", "r:1:search", "o:1", "a:1"]
    fresh = client.post(poll[1], data={"shown": [*keys, "r:999:x", ":1:x", "x"]}).text
    assert len(git_calls()) == before
    for key in keys:
        assert re.search(
            rf'id="[^"]+" hx-swap-oob="true"[^>]*>\s*<input type="hidden" name="shown" '
            rf'value="{key}">',
            fresh,
        ), key
    assert "r:999:x" not in fresh and ":1:x" not in fresh and 'value="x"' not in fresh
    live = [(None, "Needs input"), ("implement", "Working")]
    assert steps_in(fresh, "r:1:bulk-import") == [*live, ("review-branch", None)]
    assert steps_in(fresh, "d:1:bulk-import") == live  # a delivered card: only what goes on
    assert sessions_in(fresh, "r:1:search").strip() == ""
    assert "<code>spike</code>" in sessions_in(fresh, "o:1")
    assert '<div id="nav-sessions" hx-swap-oob="true">' in fresh
    fleet = [f"r:1:change-{number}" for number in range(2000)]  # as many as a big board shows
    lists = client.post(poll[1], data={"shown": fleet})
    assert lists.status_code == 200
    assert 'value="r:1:change-1999"' in lists.text


def test_a_repository_whose_default_branch_lacks_the_recorder_says_so(
    client: TestClient, registered: Path
) -> None:
    lacking = "lacks the hook that records agent sessions"
    assert lacking in client.get("/").text
    assert lacking in client.get("/repositories/1").text
    put_the_recorder_on_origin(registered)
    assert lacking not in client.get("/").text
    assert lacking not in client.get("/repositories/1").text


# ---------------------------------------------------------------- asking a session

REQUESTS = f"{PAGE}/sessions/one/requests"


@pytest.fixture
def skilled(registered: Path) -> Path:
    """The registered checkout with its `implement` and `review-requirement` skills committed,
    which take a requirement, and `address-pr-comments`, which doesn't."""
    for name in ("implement", "review-requirement"):
        add_skill(registered, name)
    add_skill(registered, "address-pr-comments", takes_requirement=False)
    run_git("add", ".claude", cwd=registered)
    run_git("commit", "-qm", "Add skills", cwd=registered)
    return registered


def ask_section(html: str) -> str:
    found = re.search(r'<section id="ask".*?</section>', html, re.DOTALL)
    return found[0] if found else ""


def asking_shows(html: str) -> str:
    """The digest of what the page's section asking sessions shows, as that section holds it."""
    found = re.search(r'<section id="ask"[^>]* data-asking-shows="([^"]+)"', html)
    assert found, "no section asking sessions"
    return found[1]


def listed_asking_shows(html: str) -> str:
    """The same digest, as the requirement page's session list holds it now."""
    found = re.search(r'<div class="steps"[^>]* data-asking-shows="([^"]+)"', html)
    assert found, "no digest in the session list"
    return found[1]


def entry_shows(html: str, session: str) -> str:
    found = re.search(rf'<li class="ask" id="ask-{session}" data-shows="([^"]+)"', html)
    assert found, f"no entry for {session}"
    return found[1]


def test_a_requirements_page_offers_each_live_session_its_committed_workflows_and_nothing_else(
    client: TestClient, skilled: Path, inbox_socket: Inbox
) -> None:
    on_it = {"branch": "bulk-import", "socket": str(inbox_socket.path)}
    record(skilled, {"event": "turn-finished", **on_it})
    record(skilled, {"event": "closed", "reason": "exit", **on_it}, session="two")
    record(skilled, {"event": "turn-finished", "branch": "bulk-import"}, session="three")
    asks = ask_section(client.get(PAGE).text)
    assert f'action="http://testserver{REQUESTS}"' in asks
    assert re.findall(r"<option>([^<]*)</option>", asks) == ["implement", "review-requirement"]
    assert "<textarea" not in asks and 'type="text"' not in asks  # no free text goes with it
    assert "sessions/two/" not in asks  # closed: not live
    assert "doesn&#39;t hand sessions requests yet" in asks  # three's template is older
    assert 'data-copy="/implement specs/changes/todo/bulk-import.md"' in asks


def test_asking_an_idle_session_hands_it_the_request_at_once_and_the_page_says_so(
    client: TestClient, skilled: Path, inbox_socket: Inbox
) -> None:
    record(
        skilled,
        {"event": "turn-finished", "branch": "bulk-import", "socket": str(inbox_socket.path)},
    )
    response = client.post(REQUESTS, data={"workflow": "implement"}, follow_redirects=False)
    assert response.status_code == 303, response.text
    html = client.get(response.headers["location"]).text
    assert '<p class="toast">Asked the session to run implement.</p>' in html
    assert ("implement", "Handed over") in steps_in(html, "p:1:bulk-import")
    [line] = inbox_socket.received()
    assert "run the `implement` skill with the argument" in line["message"]["content"]


def test_asking_a_working_session_leaves_a_request_that_waits_and_can_be_cancelled(
    client: TestClient, skilled: Path, inbox_socket: Inbox
) -> None:
    record(skilled, {"event": "working", "branch": "bulk-import", "socket": str(inbox_socket.path)})
    client.post(REQUESTS, data={"workflow": "review-requirement"})
    html = client.get(PAGE).text
    assert steps_in(html, "p:1:bulk-import")[0] == ("review-requirement", "Asked")
    assert "it gets it when its turn ends" in sessions_in(html, "p:1:bulk-import")
    assert f'action="http://testserver{REQUESTS}/cancel"' in ask_section(html)
    cancelled = client.post(f"{REQUESTS}/cancel")
    assert '<p class="toast">Cancelled the request.</p>' in cancelled.text
    assert "turn ends" not in sessions_in(cancelled.text, "p:1:bulk-import")
    assert inbox_socket.received() == []


def test_a_request_is_refused_for_an_uncommitted_workflow_or_another_requirements_session(
    client: TestClient, skilled: Path, inbox_socket: Inbox
) -> None:
    record(
        skilled,
        {"event": "turn-finished", "branch": "bulk-import", "socket": str(inbox_socket.path)},
    )
    record(skilled, {"event": "turn-finished", "branch": "search"}, session="two")
    refused = client.post(REQUESTS, data={"workflow": "deploy"})
    assert refused.status_code == 400
    assert "isn&#39;t a skill committed" in refused.text
    elsewhere = client.post(f"{PAGE}/sessions/two/requests", data={"workflow": "implement"})
    assert elsewhere.status_code == 404
    assert inbox_socket.received() == []


def test_asking_a_session_is_fetched_again_once_what_it_shows_changes(
    client: TestClient, skilled: Path, inbox_socket: Inbox
) -> None:
    on_it = {"branch": "bulk-import", "socket": str(inbox_socket.path)}
    record(skilled, {"event": "working", "ago": 3, **on_it})
    record(skilled, {"event": "turn-finished", "ago": 5, **on_it}, session="two")
    page = client.get(PAGE).text
    assert listed_asking_shows(page) == asking_shows(page)
    assert WORKING in ask_section(page)
    poll = {"shown": ["p:1:bulk-import"]}
    unchanged = client.post("/navigation/sessions", data=poll).text
    assert listed_asking_shows(unchanged) == asking_shows(page)  # nothing to fetch

    record(skilled, {"event": "turn-finished", "ago": 1, **on_it})
    changed = client.post("/navigation/sessions", data=poll).text
    assert listed_asking_shows(changed) != asking_shows(page)
    fetched = client.get(f"{PAGE}/asks").text
    assert asking_shows(fetched) == listed_asking_shows(changed)
    assert YOUR_TURN in ask_section(fetched)
    assert f'action="http://testserver{PAGE}/sessions/one/requests/send"' not in fetched
    assert entry_shows(fetched, "one") != entry_shows(page, "one")
    assert entry_shows(fetched, "two") == entry_shows(page, "two")  # kept as it is


def test_a_session_whose_turn_ended_and_whose_process_isnt_running_says_so(
    client: TestClient, registered: Path
) -> None:
    if OWN_START is None:
        pytest.skip("a process's end is only told where /proc shows processes")
    ended = {"pid_start": str(int(OWN_START) + 1)}  # its id, reused by another process
    record(registered, {"event": "turn-finished", "branch": "bulk-import", **ended})
    record(registered, {"event": "turn-finished", "branch": "bulk-import"}, session="two")
    assert steps_in(client.get(PAGE).text, "p:1:bulk-import") == [(None, "Your turn")]
    listed = sessions_in(client.get("/repositories/1").text, "a:1")
    assert listed.count(YOUR_TURN) == 2
    assert listed.count(YOUR_TURN + ": asleep or ended") == 1


# ---------------------------------------------------------------- a requirement's history


def history_section(html: str) -> str:
    found = re.search(r'<section id="history".*?</section>', html, re.DOTALL)
    assert found, "no history"
    return found[0]


def test_a_requirements_page_shows_the_workflows_run_on_it_newest_first(
    client: TestClient, registered: Path
) -> None:
    empty = history_section(client.get(PAGE).text)
    assert "once a session starts one on it" in empty
    record(
        registered,
        {"event": "workflow", "ago": 90, "workflow": "review-requirement", "argument": PATH},
        {"event": "closed", "ago": 80},
        session="5f0c2a1e-first",
    )
    record(
        registered,
        {"event": "workflow", "ago": 9, "workflow": "review-branch", "branch": "<b>/bulk-import"},
        {"event": "workflow", "ago": 5, "workflow": "address-review", "branch": "bulk-import"},
        {"event": "workflow", "ago": 1, "workflow": "implement", "branch": "search"},
        session="9a7d3b44-second",
    )
    html = client.get(PAGE).text
    assert steps_in(html, "p:1:bulk-import") == [
        ("address-review", None),  # its session has moved on, to search
        ("review-branch", None),
        ("review-requirement", None),
    ]  # not implement, which ran on search
    history = history_section(html)
    assert "9a7d3b44" not in history and "<code>main</code>" not in history  # no session or branch
    assert "once a session starts one on it" not in history


def test_a_history_says_when_the_default_branchs_hook_doesnt_keep_it_yet(
    client: TestClient, registered: Path
) -> None:
    lasts = "only as long as their session's log"
    assert lasts not in history_section(client.get(PAGE).text)  # no hook there at all
    put_the_recorder_on_origin(registered)
    assert lasts in history_section(client.get(PAGE).text)
    put_the_recorder_on_origin(registered, hook_says='history="$common/repocop/history.jsonl"')
    assert lasts not in history_section(client.get(PAGE).text)


def test_a_requirement_page_and_its_asks_check_the_checkout_once_each_load(
    client: TestClient, skilled: Path, git_calls: Callable[[], list[list[str]]]
) -> None:
    record(skilled, {"event": "turn-finished", "branch": "bulk-import"})
    checks = [["rev-parse", "--show-toplevel"], ["remote", "get-url"]]  # that it's the checkout
    client.get(PAGE)
    assert [call[:2] for call in git_calls() if call[:2] in checks] == checks
    before = len(git_calls())
    assert ask_section(client.get(f"{PAGE}/asks").text)
    fetched = [call[:2] for call in git_calls()[before:]]
    assert [call for call in fetched if call in checks] == checks
    assert len(fetched) == 4  # the check, then the committed skills, listed, then read once
