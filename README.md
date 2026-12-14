# APB Patch Fix

**Fixes:** `ERROR: Patch server is currently offline` in the APB Reloaded launcher.

The game servers are fine. GamersFirst's patch CDN (one BunnyCDN edge) is serving a
broken cached error for the launcher's version file, so the launcher refuses to enable PLAY.
This fix answers that one broken request from your own PC and passes everything else through normally.

---

## One command

```powershell
irm https://raw.githubusercontent.com/eaxiumnet/apb-patch-fix/main/fix.ps1 | iex
```

**Or the classic way:** download the repo zip, double-click `FIX.bat`, click **Yes**.

| Step | What happens |
|------|--------------|
| 1 | Admin prompt (Windows asks once) |
| 2 | One hosts line added, tiny local mirror starts |
| 3 | APB launcher opens, patches, press **PLAY** |
| 4 | Press **Enter** in the fix window - everything cleaned up |

**Undo anytime:** `CLEANUP.bat`

> Needs free [Python 3](https://www.python.org/downloads/) - tick *"Add python.exe to PATH"*.

---

## Not a virus - check for yourself (2 minutes)

| Check | How |
|-------|-----|
| **Read the code** | 5 small files, fully commented - [`fix.py`](fix.py) . [`apb_proxy.py`](apb_proxy.py) |
| **What it touches** | One hosts line (`# APB_PATCH_MIRROR`, removable in 1 click) + a localhost server on port 80 |
| **What it sends** | Patch-file requests to the **official** BunnyCDN host only. Nothing else, ever |
| **Game files** | Untouched - the launcher still CRC/signature-verifies every file itself |
| **Proof** | Every request is logged to `proxy.log` - open it and see exactly what happened |
| **Run it offline** | Block the proxy's network access and it still shows you working; nothing phones home |

---

## FAQ

**Will this get me banned?** It's a local file-serving workaround for a broken CDN. It doesn't modify the game, inject anything, or touch anti-cheat/login traffic. The launcher's own file verification still runs in full.

**How long do I need it?** Until GamersFirst's CDN stops serving the cached error. `CLEANUP.bat` restores everything.

**Does it stay updated?** Yes - the mirror auto-fetches the newest official manifest on each run.

**Steam version?** Works with the Steam install. The fix script looks for APB in the usual Steam folder; if yours is elsewhere, it just tells you to start APB from Steam yourself.

---

*Unofficial community workaround. APB Reloaded is a trademark of Little Orbit / GamersFirst.*
