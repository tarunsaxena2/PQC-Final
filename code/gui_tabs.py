"""
gui_tabs.py - Keygen, Hide and Extract tabs on the MOCK facade.

Run on its own:   python code\\gui_tabs.py
build_tabs(parent, notebook=nb) adds the three tabs to an existing notebook
(the merged GUI in pqc_stego_benchmark.py does this). Integration day: change only the facade import.

The run_* functions hold the logic and return (ok, message), so they can be
tested without opening a window:   python code\\gui_tabs.py --selftest
"""
import sys
from pathlib import Path

import facade_mock as facade  # swap for the real facade on integration day


# ---------------------------------------------------------------- logic
def _need(value, what):
    if not str(value).strip():
        return "Please choose the %s." % what
    return None


def _banner(backend):
    return facade.backend_banner(backend)


def run_keygen(level, out_dir, passphrase, confirm, backend="auto"):
    msg = _need(out_dir, "folder for the key files")
    if msg:
        return False, msg
    if passphrase != confirm:
        return False, "The two passphrases are not the same."
    try:
        ek, dk = facade.keygen(int(level), out_dir, passphrase, backend=backend)
    except facade.WeakPassphraseError as err:
        return False, str(err)
    except facade.FacadeError as err:
        return False, str(err)
    except OSError as err:
        return False, "Could not write the key files: %s" % err
    return True, ("Keys created.\nPublic key (give to sender): %s\nPrivate key (keep secret, protected by your passphrase): %s\n%s"
                  % (ek, dk, _banner(backend)))


def run_hide(carrier, file, ek, level, mode, qkd_key_file, out, backend="auto"):
    for value, what in ((carrier, "carrier audio file"), (file, "file to hide"),
                        (ek, "receiver's public key")):
        msg = _need(value, what)
        if msg:
            return False, msg
    try:
        path = facade.hide(carrier, file, ek, int(level), mode,
                           qkd_key_file=(qkd_key_file.strip() or None),
                           out=(out.strip() or None), backend=backend)
    except facade.PayloadTooLargeError as err:
        return False, "The file is too big for this carrier. %s" % err
    except facade.FacadeError as err:
        return False, str(err)
    except OSError as err:
        return False, "File problem: %s" % err
    return True, "Done. Stego file written to:\n%s\n%s" % (path, _banner(backend))


def run_extract(stego, dk, passphrase, qkd_key_file, out, backend="auto"):
    for value, what in ((stego, "stego file"), (dk, "private key file")):
        msg = _need(value, what)
        if msg:
            return False, msg
    if not passphrase:
        return False, "Please type the passphrase of the private key."
    try:
        path = facade.extract(stego, dk, passphrase, qkd_key_file=(qkd_key_file.strip() or None),
                              out=(out.strip() or None), backend=backend)
    except facade.WrongPassphraseError:
        return False, "Wrong passphrase. Nothing was extracted."
    except facade.KeyMismatchError:
        return False, "Wrong key: this private key does not open this stego file. Nothing was extracted."
    except facade.FacadeError as err:
        return False, str(err)
    except OSError as err:
        return False, "File problem: %s" % err
    return True, "Done. Hidden file written to:\n%s\n%s" % (path, _banner(backend))


# ---------------------------------------------------------------- UI
def build_tabs(parent, notebook=None):
    """F-06: the visible tabs are the real v2 tabs. The mock logic above is used only by --selftest."""
    import gui_real

    panel = gui_real.Embedded(parent, notebook)
    return notebook if notebook is not None else panel


def _selftest():
    import tempfile
    PW = "correct horse"
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        carrier = td / "c.wav"
        carrier.write_bytes(b"RIFFfake")
        msg = td / "m.txt"
        msg.write_bytes(b"gui test")
        qkd = td / "q.key"
        qkd.write_bytes(b"simulation")
        ok, m = run_keygen("768", td / "k", "short", "short")
        assert not ok and "at least 8" in m
        ok, m = run_keygen("768", td / "k", PW, "different one")
        assert not ok and "not the same" in m
        ok, _ = run_keygen("768", td / "k", PW, PW)
        assert ok
        ek, dk = td / "k" / "ek_768.bin", td / "k" / "dk_768.bin"
        ok, _ = run_keygen("768", td / "k2", PW, PW)
        dk_other = td / "k2" / "dk_768.bin"

        ok, m = run_hide("", msg, ek, "768", "pqc", "", "")
        assert not ok and "carrier" in m
        ok, _ = run_hide(carrier, msg, ek, "768", "pqc", "", str(td / "s.bin"))
        assert ok
        ok, m = run_extract(td / "s.bin", dk_other, PW, "", "")
        assert not ok and "Wrong key" in m
        ok, m = run_extract(td / "s.bin", dk, "not the passphrase", "", "")
        assert not ok and "Wrong passphrase" in m
        ok, m = run_extract(td / "s.bin", dk, "", "", "")
        assert not ok and "passphrase" in m
        ok, _ = run_extract(td / "s.bin", dk, PW, "", str(td / "out.txt"))
        assert ok and (td / "out.txt").read_bytes() == b"gui test"
        ok, m = run_hide(carrier, msg, ek, "768", "hybrid-qkdsim", "", "")
        assert not ok and "simulated-QKD" in m
        ok, _ = run_hide(carrier, msg, ek, "768", "hybrid-qkdsim", str(qkd), str(td / "s2.bin"))
        assert ok
        big = td / "big.bin"
        big.write_bytes(b"x" * (facade.MOCK_CAPACITY + 1))
        ok, m = run_hide(carrier, big, ek, "768", "pqc", "", "")
        assert not ok and "too big" in m
    print("gui_tabs selftest: PASS")


def main():
    if "--selftest" in sys.argv:
        _selftest()
        return
    import gui_real
    gui_real.App().mainloop()


if __name__ == "__main__":
    main()
