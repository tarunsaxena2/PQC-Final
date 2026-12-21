"""One safe way to import liboqs-python for the key layer.

liboqs-python builds the liboqs C library on its first import when it cannot find it. If the build tools are missing
(no CMake, no Visual Studio C++ Build Tools) that import can end in SystemExit or FileNotFoundError, and SystemExit is
not an Exception: an `except Exception` does not catch it, so pytest used to stop with "no tests ran".

load_oqs() turns every such failure into ImportError, and remembers the result for the rest of the process, so the
(slow) build attempt is made once, not once per probe.
"""
_STATE = {}

HINT = ("liboqs could not be loaded. On Windows it needs Git, CMake and the Visual Studio C++ Build Tools, "
        "and the first import has to run from an 'x64 Native Tools Command Prompt' so liboqs can be built")


def load_oqs():
    """-> the oqs module. Raises ImportError (never SystemExit) when it cannot be imported."""
    if "mod" in _STATE:
        return _STATE["mod"]
    if "err" in _STATE:
        raise ImportError(_STATE["err"])
    try:
        import oqs  # type: ignore
    except (Exception, SystemExit) as exc:
        _STATE["err"] = "%s: %s" % (exc.__class__.__name__, HINT)
        raise ImportError(_STATE["err"]) from None
    _STATE["mod"] = oqs
    return oqs


def reset():
    """Forget the remembered result (tests)."""
    _STATE.clear()
