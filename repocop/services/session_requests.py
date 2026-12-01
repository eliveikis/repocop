"""Requests to sessions: ask one of a requirement's live sessions to run one of the repository's
committed workflows on it, through the request file, delivered record and socket message that
"Session requests" in `specs/sessions.md` states.

For a session that is working, or needs input, a request is written to the repository's inbox
whole, so no reader sees part of it, and taken from it only by renaming it, so it is handed over
once. A session that has completed its turn is sent it at once on its inbox socket, within
SEND_TIMEOUT_S. A socket is taken from the session's log only when it is a socket of this user's,
named `<pid>.sock` after the session's own process, in a folder no one else can write. A request
file is read only as a regular file, never through a link and without waiting on a pipe, at most
REQUEST_BYTES of it. A digest of what asking a session shows changes whenever that does, so it
can be compared rather than everything read again.
"""

from __future__ import annotations

import hashlib
import json
import os
import socket
import uuid
from collections.abc import Iterable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from stat import S_ISDIR, S_ISREG, S_ISSOCK
from typing import Any

from repocop.config import Settings
from repocop.errors import RepoCopError
from repocop.services import sessions, tasks
from repocop.services.repositories import Repository
from repocop.services.sessions import Session, State

INBOX = PurePosixPath("repocop", "inbox")  # in the repository's git common folder
NOT_STARTED_AFTER = timedelta(minutes=3)  # how long a delivered workflow may take to start
SEND_TIMEOUT_S = 2.0  # how long handing a request to a session's socket may take
REQUEST_BYTES = 4096  # the most of a request file that is read
GONE = "No request waits for it any more: it was handed over, or is gone."


class RequestError(RepoCopError):
    """A request can't be sent, cancelled or handed over as asked."""


class NotSent(RequestError):
    """Nothing reached the session, so a request held for it can be kept."""


@dataclass(frozen=True)
class Request:
    id: str
    workflow: str
    requirement: str  # its path, relative to the checkout
    at: datetime  # when it was asked for, or, once delivered, when it was delivered


@dataclass(frozen=True)
class Standing:
    """Where a session's request stands: the one waiting for it, and the one last delivered."""

    waiting: Request | None
    delivered: Request | None
    started: bool  # the session started the delivered workflow after it was delivered
    late: bool  # delivered a while ago, but its workflow hasn't started


def instruction(workflow: str, requirement: str) -> str:
    """What the session is told: to run the workflow's skill on the requirement."""
    return (
        f"The developer asks, from RepoCop: run the `{workflow}` skill with the argument "
        f"`{requirement}`."
    )


def unreachable(session: Session) -> str | None:
    """Why the session can't be sent a request, or None when it can."""
    if session.state is State.CLOSED:
        return "It has closed."
    if session.state is State.STOPPED:
        return "Its process ended mid-turn. Resume it, then run the line in it."
    if session.socket is None:
        return (
            "Its repository's template doesn't hand sessions requests yet: a template sync "
            "brings it, for sessions started on a branch that has it."
        )
    if session.state is State.COMPLETED and session.running is False:
        return (
            "Its process isn't running: agent view has put it to sleep, or it ended. Run the line "
            "in it, which wakes it."
        )
    return None


def asking_shows(session: Session, standing: Standing) -> str:
    """A digest of what asking `session` shows: its state, branch and workflow, why it can't be
    reached, and the request waiting for it. It changes whenever one of them does."""
    told = (
        session.id,
        session.state,
        session.branch or "",
        session.workflow or "",
        unreachable(session) or "",
        standing.waiting.id if standing.waiting else "",
    )
    return _digest(told)


def asking_all_shows(found: Iterable[Session], standings: Mapping[str, Standing]) -> str:
    """A digest of what asking each of the live sessions of `found` shows, in their order, with
    the standing of their requests by session."""
    return _digest(asking_shows(each, standings[each.id]) for each in found if each.live)


def standing(
    repository: Repository, settings: Settings, session: Session, *, now: datetime | None = None
) -> Standing:
    """Where the session's request stands, read from its inbox."""
    folder = _inbox(repository, settings)
    if folder is None:
        return Standing(None, None, False, False)
    waiting = _read(folder / f"{session.id}.json")
    delivered = _read(folder / f"{session.id}.delivered.json")
    started = (
        delivered is not None
        and session.workflow == delivered.workflow
        and session.workflow_at is not None
        and session.workflow_at >= delivered.at
    )
    waited = (now or _now()) - delivered.at if delivered else timedelta(0)
    return Standing(waiting, delivered, started, not started and waited > NOT_STARTED_AFTER)


def send(
    repository: Repository,
    settings: Settings,
    session: Session,
    workflow: str,
    requirement: str,
) -> Request:
    """Ask the session to run `workflow` on the requirement at `requirement`: at once, through
    its socket, when it has completed its turn, else when its turn ends. Refused when it can't
    be reached, when the workflow isn't a skill committed in the repository, when the path can't
    be told to it as it is, and when another request waits for it already."""
    if reason := unreachable(session):
        raise RequestError(reason)
    _check(repository, settings, workflow, requirement)
    folder = _inbox(repository, settings, make=True)
    if folder is None:
        raise RequestError(f"{repository.name}'s checkout isn't there")
    request = Request(str(uuid.uuid4()), workflow, requirement, _now())
    if session.state is State.COMPLETED:
        _hand_over(folder, session, request)
        return request
    waiting = folder / f"{session.id}.json"
    _write(waiting, request, exclusive=True)
    # It may have finished its turn since it was read, and its hook may have looked already, or
    # taken the request itself.
    now = sessions.get(repository, settings, session.id)
    if now is not None and now.state is State.COMPLETED and unreachable(now) is None:
        _take_and_hand_over(repository, settings, folder, now, requirement)
    return request


def send_waiting(
    repository: Repository, settings: Settings, session: Session, requirement: str
) -> Request:
    """Hand the request waiting for the session over now, through its socket: for a session
    whose turn ended before its hook could see the request. Like any request, it must name a
    committed workflow, and the requirement at `requirement`; one that doesn't is dropped."""
    if reason := unreachable(session):
        raise RequestError(reason)
    if session.state is not State.COMPLETED:
        raise RequestError("It's still working: it gets the request when its turn ends.")
    folder = _inbox(repository, settings)
    if folder is None:
        raise RequestError(f"{repository.name}'s checkout isn't there")
    sent = _take_and_hand_over(repository, settings, folder, session, requirement)
    if sent is None:
        raise RequestError(GONE)
    return sent


def cancel(repository: Repository, settings: Settings, session: Session) -> None:
    """Withdraw the request waiting for the session. Refused once it has been taken."""
    folder = _inbox(repository, settings)
    waiting = folder / f"{session.id}.json" if folder else None
    withdrawn = waiting.with_name(f"{session.id}.withdrawn.{uuid.uuid4()}") if waiting else None
    try:
        if waiting is None or withdrawn is None:
            raise FileNotFoundError
        waiting.rename(withdrawn)
    except FileNotFoundError:
        raise RequestError(GONE) from None
    withdrawn.unlink(missing_ok=True)


def _inbox(repository: Repository, settings: Settings, *, make: bool = False) -> Path | None:
    """The repository's inbox folder, inside its git common folder, or None. With `make`, each
    folder on the way is made, but only once the one before it is known to be a real folder in
    the git folder, so nothing is ever made anywhere else."""
    common = sessions.common_dir(repository, settings)
    if common is None:
        return None
    folder = common
    for part in INBOX.parts:
        folder = folder / part
        if make:
            with suppress(FileExistsError):  # made meanwhile, or something else is there
                folder.mkdir()
        if (
            folder.is_symlink()
            or not folder.is_dir()
            or folder.resolve().parent != (folder.parent.resolve())
        ):
            return None
    return folder if folder.resolve().is_relative_to(common) else None


def _check(repository: Repository, settings: Settings, workflow: str, requirement: str) -> None:
    """Refuse a skill the repository hasn't committed, or that doesn't take a requirement, and a
    requirement path that would change what the request says (a backtick, a backslash, a line
    break, an absolute path)."""
    skills = tasks.skills(settings, repository)
    if workflow not in skills.committed:
        raise RequestError(f"{workflow!r} isn't a skill committed in {repository.name}")
    if workflow not in skills.workflows:
        raise RequestError(f"{workflow!r} doesn't take a requirement, so it can't be run on one")
    if any(mark in requirement for mark in ("`", "\\", "\n", "\r")) or requirement.startswith("/"):
        raise RequestError(f"{requirement} can't be named in a request as it is")


def _take_and_hand_over(
    repository: Repository, settings: Settings, folder: Path, session: Session, requirement: str
) -> Request | None:
    """Take the request waiting for the session, once, check it again, as anyone could have
    written it, and hand it over through its socket. A request that fails the check is
    dropped; one that never reached the session waits again. None when none waits any more."""
    waiting = folder / f"{session.id}.json"
    taking = folder / f"{session.id}.taking.{uuid.uuid4()}"
    try:
        waiting.rename(taking)
    except FileNotFoundError:
        return None
    request = _read(taking)
    try:
        if request is None:
            raise RequestError("The request waiting for it can't be read")
        if request.requirement != requirement:
            raise RequestError(f"The request waiting for it isn't for {requirement}")
        _check(repository, settings, request.workflow, request.requirement)
        _hand_over(folder, session, request)
    except NotSent:
        _put_back(taking, waiting)
        raise
    except RequestError as exc:
        taking.unlink(missing_ok=True)
        raise RequestError(f"{exc}, so it was dropped.") from None
    taking.unlink(missing_ok=True)
    return request


def _put_back(taking: Path, waiting: Path) -> None:
    """Let a taken request wait again, unless another has come to wait meanwhile."""
    try:
        waiting.hardlink_to(taking)
    except FileExistsError:
        pass
    finally:
        taking.unlink(missing_ok=True)


def _hand_over(folder: Path, session: Session, request: Request) -> None:
    """Send the request through the session's socket, and record it delivered."""
    path = _socket(session)
    message = {
        "type": "user",
        "session_id": session.id,
        "priority": "later",  # after the current turn, if one has started meanwhile
        "from": "RepoCop",
        "uuid": request.id,
        "message": {"role": "user", "content": instruction(request.workflow, request.requirement)},
    }
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    with connection:
        try:
            connection.settimeout(SEND_TIMEOUT_S)
            connection.connect(str(path))
        except OSError as exc:
            raise NotSent(f"The session couldn't be reached: {exc.strerror or exc}") from None
        try:
            connection.sendall((json.dumps(message) + "\n").encode())
            connection.shutdown(socket.SHUT_WR)
        except OSError as exc:
            raise RequestError(
                f"Sending it to the session failed partway, so it may have arrived: "
                f"{exc.strerror or exc}"
            ) from None
    delivered = Request(request.id, request.workflow, request.requirement, _now())
    _write(folder / f"{session.id}.delivered.json", delivered, exclusive=False)


def _socket(session: Session) -> Path:
    """The session's socket, refused unless it is a socket of this user's, named after the
    session's own process, in a folder no one else can write."""
    refused = NotSent("Its socket can't be trusted, so nothing was sent to it.")
    if session.socket is None or session.pid is None:
        raise refused
    path = Path(session.socket)
    if not path.is_absolute() or path.name != f"{session.pid}.sock":
        raise refused
    try:
        found, folder = os.lstat(path), os.lstat(path.parent)
    except OSError:
        raise NotSent("Its socket is gone: the session has ended or moved.") from None
    mine = os.getuid()
    if not S_ISSOCK(found.st_mode) or found.st_uid != mine:
        raise refused
    if not S_ISDIR(folder.st_mode) or folder.st_uid != mine or folder.st_mode & 0o022:
        raise refused
    return path


def _write(path: Path, request: Request, *, exclusive: bool) -> None:
    """Write the request at `path` whole, so no reader sees part of it. With `exclusive`,
    refused while one is there."""
    fields = {
        "v": 1,
        "id": request.id,
        "workflow": request.workflow,
        "requirement": request.requirement,
        "at": request.at.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
    }
    draft = path.with_name(f"{path.name}.{uuid.uuid4()}.draft")
    draft.write_text(json.dumps(fields, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        if exclusive:
            path.hardlink_to(draft)
        else:
            draft.replace(path)
    except FileExistsError:
        raise RequestError(
            "A request already waits for it. Cancel that one first, or let it be delivered."
        ) from None
    finally:
        draft.unlink(missing_ok=True)


def _read(path: Path) -> Request | None:
    """The request in the file at `path`, or None when there is none that can be read. Only a
    regular file, never through a link, and without waiting on a pipe: any local process can
    write here."""
    try:
        flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
    except OSError:
        return None
    with os.fdopen(descriptor, "rb") as file:
        if not S_ISREG(os.fstat(file.fileno()).st_mode):
            return None
        data = file.read(REQUEST_BYTES)
    try:
        fields: Any = json.loads(data.decode("utf-8", "replace"))
        at = datetime.fromisoformat(str(fields["at"]))
    except (ValueError, RecursionError, TypeError, KeyError):
        return None
    texts = [fields.get(key) for key in ("id", "workflow", "requirement")]
    if not all(isinstance(text, str) and text for text in texts) or at.tzinfo is None:
        return None
    return Request(texts[0], texts[1], texts[2], at)


def _digest(parts: Iterable[str]) -> str:
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()[:16]


def _now() -> datetime:
    return datetime.now(UTC)
