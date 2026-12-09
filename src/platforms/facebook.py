#!/usr/bin/env python3
#encoding=utf-8
"""platforms/facebook.py -- Facebook login helper (2 functions)."""

import json
import time

from zendriver import cdp

import util
from nodriver_common import CONST_NATIVE_INPUT_SETTER_JS, sleep_with_pause_check

__all__ = [
    "nodriver_facebook_login",
    "nodriver_facebook_main",
]

# Stage 2: the main loop calls nodriver_facebook_main on every pass while the browser
# sits on the Facebook login page. Failed logins can lock the account, so only a few
# attempts are made; after that the login is left to the user.
CONST_FACEBOOK_MAX_ATTEMPTS = 2
CONST_FACEBOOK_RETRY_GAP_SECONDS = 10
# A pass that could not submit (inputs not rendered yet) does not use up an
# attempt; it is only throttled so the form is not probed on every pass.
CONST_FACEBOOK_FILL_RETRY_SECONDS = 1
CONST_FACEBOOK_RESET_SECONDS = 600

_state = {
    "attempts": 0,
    "last_attempt_time": 0.0,
    "last_fill_time": 0.0,
    "notice_shown": "",
}


def _notice_once(key, message):
    if _state["notice_shown"] == key:
        return
    _state["notice_shown"] = key
    util.create_process_debug_logger().warn(message)


async def nodriver_facebook_login(tab, facebook_account, facebook_password, config_dict=None):
    """Fill the Facebook login form once and submit it. Returns True when submitted."""
    debug = util.create_debug_logger(config_dict)
    if not tab:
        return False
    try:
        # Set both fields with the shared native setter, which replaces any text
        # already in them; typing would append to a pre-filled email.
        result = await tab.evaluate(f'''
            (function() {{
                {CONST_NATIVE_INPUT_SETTER_JS}
                const account = document.querySelector("#email");
                const password = document.querySelector("#pass");
                if (!account || !password) return "missing";
                const accountOk = setNativeInputValue(account, {json.dumps(facebook_account)});
                const passwordOk = setNativeInputValue(password, {json.dumps(facebook_password)});
                if (!accountOk || !passwordOk) return "fill_failed";
                password.focus();
                return "filled";
            }})()
        ''')
    except Exception:
        debug.exception("[FACEBOOK LOGIN] filling the login form failed:")
        return False

    if result == "missing":
        debug.log("[FACEBOOK LOGIN] account or password input not found")
        return False
    if result != "filled":
        debug.log("[FACEBOOK LOGIN] the login form could not be filled, not submitting")
        return False

    try:
        await tab.send(cdp.input_.dispatch_key_event("keyDown", code="Enter", key="Enter", text="\r", windows_virtual_key_code=13))
        await tab.send(cdp.input_.dispatch_key_event("keyUp", code="Enter", key="Enter", text="\r", windows_virtual_key_code=13))
    except Exception:
        debug.exception("[FACEBOOK LOGIN] pressing Enter failed:")
        return False
    if config_dict is not None:
        await sleep_with_pause_check(tab, 2, config_dict)
    return True


async def nodriver_facebook_main(tab, config_dict):
    facebook_account = config_dict["accounts"]["facebook_account"].strip()
    facebook_password = config_dict["accounts"]["facebook_password"].strip()
    if len(facebook_account) <= 4:
        return
    if not facebook_password:
        _notice_once("no_password",
                     "[FACEBOOK LOGIN] Facebook password is empty; please log in to Facebook by hand.")
        return

    now = time.time()
    if now - _state["last_attempt_time"] > CONST_FACEBOOK_RESET_SECONDS:
        # A new visit to the login page long after the last one starts a fresh count.
        _state["attempts"] = 0
        _state["notice_shown"] = ""
    if _state["attempts"] >= CONST_FACEBOOK_MAX_ATTEMPTS:
        _notice_once("gave_up",
                     f"[FACEBOOK LOGIN] Facebook login did not succeed after {CONST_FACEBOOK_MAX_ATTEMPTS} tries; "
                     "please log in by hand.")
        return
    if _state["attempts"] > 0 and now - _state["last_attempt_time"] < CONST_FACEBOOK_RETRY_GAP_SECONDS:
        return
    if now - _state["last_fill_time"] < CONST_FACEBOOK_FILL_RETRY_SECONDS:
        return

    _state["last_fill_time"] = now
    # Only a submitted form counts as an attempt.
    if await nodriver_facebook_login(tab, facebook_account, facebook_password, config_dict):
        _state["attempts"] += 1
        _state["last_attempt_time"] = time.time()
