"""Steam Workshop upload through the Steamworks API, the same calls RimWorld makes when you
choose "Update on Steam Workshop" in its Mods menu.

It talks to the Steam client that is already running and logged in on this machine, using the
Steamworks library that ships with RimWorld, so it needs no password and no extra download. Used
by `release.py upload`; see RELEASE.md.
"""

import ctypes
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from ctypes import POINTER, byref, c_bool, c_char_p, c_int, c_int32, c_uint32, c_uint64, c_void_p
from pathlib import Path

RIMWORLD_APP_ID = 294100

IS_WINDOWS = os.name == "nt"
IS_MAC = sys.platform == "darwin"
LIB_NAME = "steam_api64.dll" if IS_WINDOWS else ("libsteam_api.dylib" if IS_MAC else "libsteam_api.so")

# EResult values worth a readable message (steam_api_common / steamclientpublic.h).
ERESULTS = {
    1: "OK", 2: "generic failure", 3: "no connection to Steam", 8: "invalid parameter",
    9: "file not found", 10: "busy", 15: "access denied (are you logged in as the item's owner?)",
    16: "timeout", 25: "limit exceeded (Workshop storage quota?)", 33: "content folder or preview problem",
    44: "Steam service unavailable", 84: "rate limited",
}
ITEM_UPDATE_STATUS = {0: "", 1: "preparing config", 2: "preparing content", 3: "uploading content",
                      4: "uploading preview", 5: "committing"}
K_SUBMIT_ITEM_UPDATE_RESULT = 3400 + 4  # k_iSteamUGCCallbacks + 4


class SteamError(Exception):
    pass


class _StringArray(ctypes.Structure):  # SteamParamStringArray_t
    _fields_ = [("strings", POINTER(c_char_p)), ("count", c_int32)]


class _SubmitResult(ctypes.Structure):  # SubmitItemUpdateResult_t
    _pack_ = 8 if IS_WINDOWS else 4  # Steam packs callback structs to 8 on Windows, 4 elsewhere
    _fields_ = [("result", c_int32), ("needs_legal_agreement", c_bool), ("file_id", c_uint64)]


def find_library(game_dir):
    """The Steamworks library in a RimWorld install."""
    game_dir = Path(game_dir)
    candidates = [game_dir / LIB_NAME]
    for app in sorted(game_dir.glob("*.app")):
        for sub in ("Contents/Frameworks", "Contents/MacOS", "Contents/Plugins", "Contents/Resources",
                    "Contents/Plugins/steam_api.bundle/Contents/MacOS"):  # Unity's usual place
            candidates.append(app / sub / LIB_NAME)
    for data in sorted(game_dir.glob("*_Data")):
        candidates += [data / "Plugins" / LIB_NAME, data / "Plugins" / "x86_64" / LIB_NAME]
    for c in candidates:
        if c.is_file():
            return c
    # Last resort: a shallow search that skips the big content folders.
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d not in ("Data", "Mods") and root.count(os.sep) - str(game_dir).count(os.sep) < 7]
        if LIB_NAME in files:
            return Path(root) / LIB_NAME
    raise SteamError(f"{LIB_NAME} not found in {game_dir}")


def published_file_details(file_id):
    """Public details of a Workshop item (creator, title, tags), from Steam's web API. No key needed."""
    data = urllib.parse.urlencode({"itemcount": 1, "publishedfileids[0]": str(file_id)}).encode()
    req = urllib.request.Request(
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/", data=data,
        headers={"User-Agent": "rimworld-mod-release-tool"})
    with urllib.request.urlopen(req, timeout=20) as r:
        details = json.load(r)["response"]["publishedfiledetails"][0]
    if details.get("result") != 1:
        raise SteamError(f"Workshop item {file_id} not found (result {details.get('result')})")
    return details


class Steam:
    """A Steamworks session as RimWorld (app 294100), through the running Steam client."""

    def __init__(self, lib_path, app_id=RIMWORLD_APP_ID):
        self.app_id = app_id
        os.environ["SteamAppId"] = str(app_id)  # instead of a steam_appid.txt next to the program
        os.environ["SteamGameId"] = str(app_id)
        lib_path = Path(lib_path)
        if IS_WINDOWS and hasattr(os, "add_dll_directory"):
            self._dll_dir = os.add_dll_directory(str(lib_path.parent))
        self.lib = ctypes.CDLL(str(lib_path))
        L = self.lib
        if hasattr(L, "SteamAPI_IsSteamRunning"):
            L.SteamAPI_IsSteamRunning.restype = c_bool
            if not L.SteamAPI_IsSteamRunning():
                raise SteamError("Steam is not running. Start Steam and log in as the mod's owner.")
        if hasattr(L, "SteamAPI_InitFlat"):
            err = ctypes.create_string_buffer(1024)
            L.SteamAPI_InitFlat.restype = c_int
            L.SteamAPI_InitFlat.argtypes = [c_void_p]
            rc = L.SteamAPI_InitFlat(err)
            if rc != 0:
                raise SteamError(f"Steam API init failed ({rc}): {err.value.decode('utf-8', 'replace')}")
        else:
            L.SteamAPI_Init.restype = c_bool
            if not L.SteamAPI_Init():
                raise SteamError("Steam API init failed. Is Steam running and logged in, and does the account own RimWorld?")
        self._initialised = True
        try:
            self._bind()
        except Exception:
            self.close()
            raise

    def _bind(self):
        L = self.lib
        self.ugc = self._interface("SteamUGC")
        self.utils = self._interface("SteamUtils")
        self.user = self._interface("SteamUser")

        def sig(name, restype, *argtypes):
            f = getattr(L, name, None)
            if f is None:
                raise SteamError(f"{name} is missing from the Steam library")
            f.restype, f.argtypes = restype, list(argtypes)
            return f

        self._logged_on = sig("SteamAPI_ISteamUser_BLoggedOn", c_bool, c_void_p)
        self._steam_id = sig("SteamAPI_ISteamUser_GetSteamID", c_uint64, c_void_p)
        self._start = sig("SteamAPI_ISteamUGC_StartItemUpdate", c_uint64, c_void_p, c_uint32, c_uint64)
        self._title = sig("SteamAPI_ISteamUGC_SetItemTitle", c_bool, c_void_p, c_uint64, c_char_p)
        self._description = sig("SteamAPI_ISteamUGC_SetItemDescription", c_bool, c_void_p, c_uint64, c_char_p)
        self._content = sig("SteamAPI_ISteamUGC_SetItemContent", c_bool, c_void_p, c_uint64, c_char_p)
        self._preview = sig("SteamAPI_ISteamUGC_SetItemPreview", c_bool, c_void_p, c_uint64, c_char_p)
        # Newer SDKs add a bAllowAdminTags argument; passing it to an older library is harmless.
        self._tags = sig("SteamAPI_ISteamUGC_SetItemTags", c_bool, c_void_p, c_uint64, POINTER(_StringArray), c_bool)
        self._submit = sig("SteamAPI_ISteamUGC_SubmitItemUpdate", c_uint64, c_void_p, c_uint64, c_char_p)
        self._progress = sig("SteamAPI_ISteamUGC_GetItemUpdateProgress", c_int, c_void_p, c_uint64,
                             POINTER(c_uint64), POINTER(c_uint64))
        self._call_done = sig("SteamAPI_ISteamUtils_IsAPICallCompleted", c_bool, c_void_p, c_uint64, POINTER(c_bool))
        self._call_result = sig("SteamAPI_ISteamUtils_GetAPICallResult", c_bool, c_void_p, c_uint64, c_void_p,
                                c_int, c_int, POINTER(c_bool))
        self._run_callbacks = sig("SteamAPI_RunCallbacks", None)

    def _interface(self, name):
        # The accessor carries the interface version (e.g. SteamAPI_SteamUGC_v021), which differs
        # between library builds; take the newest this library has.
        for v in range(40, 0, -1):
            f = getattr(self.lib, f"SteamAPI_{name}_v{v:03d}", None)
            if f is not None:
                f.restype = c_void_p
                ptr = f()
                if not ptr:
                    raise SteamError(f"Steam returned no {name} interface")
                return ptr
        raise SteamError(f"no {name} interface in the Steam library")

    def close(self):
        if getattr(self, "_initialised", False):
            self.lib.SteamAPI_Shutdown()
            self._initialised = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @property
    def logged_on(self):
        return bool(self._logged_on(self.user))

    @property
    def steam_id(self):
        return int(self._steam_id(self.user))

    def update_item(self, file_id, *, title, content_dir, preview, tags, change_note,
                    description=None, progress=print, timeout=1800):
        """Upload a new version of an existing Workshop item. Returns (EResult, needs_legal_agreement)."""
        h = self._start(self.ugc, self.app_id, c_uint64(file_id))
        if not h or h == 0xFFFFFFFFFFFFFFFF:
            raise SteamError("StartItemUpdate failed")

        def check(ok, what):
            if not ok:
                raise SteamError(f"Steam rejected the {what}")

        check(self._title(self.ugc, h, title.encode("utf-8")), "title")
        if description is not None:
            check(self._description(self.ugc, h, description.encode("utf-8")), "description")
        encoded = [t.encode("utf-8") for t in tags]
        arr = (c_char_p * len(encoded))(*encoded)
        check(self._tags(self.ugc, h, byref(_StringArray(arr, len(encoded))), False), "tags")
        check(self._content(self.ugc, h, str(Path(content_dir).resolve()).encode("utf-8")), "content folder")
        check(self._preview(self.ugc, h, str(Path(preview).resolve()).encode("utf-8")), "preview image")

        call = self._submit(self.ugc, h, change_note.encode("utf-8"))
        if not call:
            raise SteamError("SubmitItemUpdate failed")
        failed = c_bool(False)
        last = None
        done_bytes, total_bytes = c_uint64(0), c_uint64(0)
        started = time.time()
        try:
            while True:
                self._run_callbacks()
                if self._call_done(self.utils, c_uint64(call), byref(failed)):
                    break
                if time.time() - started > timeout:
                    raise SteamError(f"no answer from Steam after {timeout} s. The upload may or may not "
                                     "have gone through: check the Workshop page.")
                status = self._progress(self.ugc, h, byref(done_bytes), byref(total_bytes))
                line = ITEM_UPDATE_STATUS.get(status, str(status))
                if total_bytes.value:
                    line += f" {done_bytes.value * 100 // total_bytes.value}%"
                if line and line != last:
                    progress(f"  {line}")
                    last = line
                time.sleep(0.5)
        except KeyboardInterrupt:
            raise SteamError("interrupted while Steam was uploading. The upload may be partial or may "
                             "still complete: check the Workshop page before trying again.")
        res = _SubmitResult()
        ok = self._call_result(self.utils, c_uint64(call), byref(res), ctypes.sizeof(res),
                               K_SUBMIT_ITEM_UPDATE_RESULT, byref(failed))
        if not ok or failed.value:
            raise SteamError("Steam did not return a result for the upload")
        return res.result, bool(res.needs_legal_agreement)


def describe_result(code):
    return ERESULTS.get(code, f"EResult {code}")
