"""ndguard Guard (phase P2): canary client + policy + switch + startup verifier in one object. Standard library only.

    g = Guard(url, canary_request, switch, startup_log=lambda: open(log_path).read())
    event = g.before_block()      # call before every block of core.BLOCK calls; returns the event dict

before_block(): the canary pair -> core.Policy; on "switch": refuse if the build has no fix, restart with core.FIX_ENV, wait until healthy,
send WARMUP canary calls (sent, not used: the first calls after a start differ for reasons that are not the race), check the startup log shows
the fix on, then the pair again. Event keys: block, canary_equal, switched, canary_after_equal (as the M9-S162 events file).
"""
from __future__ import annotations

from typing import Callable, Optional

from . import core, verify
from .client import chat_call, wait_healthy

WARMUP = 2            # registered (M9-S162): two warm-up calls of the canary prompt after every server start


class NoFixInBuild(RuntimeError):
    """The canary pair differs, but this server build has no fix to switch on."""


class SwitchFailed(RuntimeError):
    """The restart did not give a healthy server with the fix on."""


class Guard:
    def __init__(self, url: str, canary_request: dict, switch, startup_log: Optional[Callable[[], str]] = None,
                 policy: Optional[core.Policy] = None, call_fn: Callable = chat_call, health_fn: Callable = wait_healthy,
                 date_string: Optional[str] = None, healthy_timeout_s: float = 300.0):
        self.url, self.req, self.switch, self.startup_log = url, canary_request, switch, startup_log
        self.policy = policy or core.Policy()
        self._call, self._health, self.date_string, self.healthy_timeout_s = call_fn, health_fn, date_string, healthy_timeout_s

    def _one(self) -> dict:
        return self._call(self.url, self.req, date_string=self.date_string) if self.date_string else self._call(self.url, self.req)

    def pair(self) -> tuple[dict, dict]:
        return self._one(), self._one()

    def before_block(self) -> dict:
        a, b = self.pair()
        act = self.policy.check(a, b)
        ev = {"block": self.policy.log[-1]["block"], "canary_equal": act == "go", "switched": False, "canary_after_equal": None}
        if act != "switch":
            return ev
        if self.startup_log is not None and not verify.check_startup(self.startup_log())["build_has_fix"]:
            raise NoFixInBuild("canary pair differs, and the server's startup log has no 'nd hmxcap' line: this build cannot switch the fix on")
        self.switch.restart(core.FIX_ENV)
        if not self._health(self.url, self.healthy_timeout_s):
            raise SwitchFailed("server not healthy after the restart")
        for _ in range(WARMUP):
            self._one()
        if self.startup_log is not None:
            v = verify.check_startup(self.startup_log(), want_fix=True)
            if not v["ok"]:
                raise SwitchFailed("; ".join(v["reasons"]))
        a2, b2 = self.pair()
        ev["switched"] = True
        ev["canary_after_equal"] = self.policy.after_switch(a2, b2)
        return ev
