"""T16: BB84-sim agrees without an eavesdropper; QBER rises with one; sifting, QBER sampling,
Cascade-style reconciliation, verification tag, privacy amplification, retries."""
import numpy as np
import pytest

pytest.importorskip("numpy")
from key_layer.bb84_sim import bb84_exchange, bb84_session  # noqa: E402


def rng(seed=1):
    return np.random.default_rng(seed)


def test_no_eve_agreement():
    for seed in range(5):
        st = bb84_session(2048, 0.02, rng(seed))
        assert st["ok"] and st["key"] == st["key_bob"] and len(st["key"]) == 16
        assert st["qber_est"] < 0.08


def test_eve_raises_qber_and_aborts():
    for seed in range(5):
        st = bb84_session(2048, 0.02, rng(seed), eve=True)
        assert st["qber_est"] > 0.15 and st["aborted"] and st["key"] is None


def test_sifting_keeps_about_half():
    st = bb84_session(4096, 0.02, rng(7))
    assert 0.4 * 4096 < st["sifted"] < 0.6 * 4096


def test_qber_sampling_size_and_estimate():
    st = bb84_session(4096, 0.05, rng(8))
    assert st["sample"] == int(st["sifted"] * 0.25)
    assert abs(st["qber_est"] - 0.05) < 0.04


def test_reconciliation_corrects_errors():
    st = bb84_session(4096, 0.05, rng(9))
    assert st["leaked"] > 32 and st["tag_ok"] and st["key"] == st["key_bob"]
    # with no reconciliation passes the errors stay, so the verification tag must fail
    bad = bb84_session(4096, 0.05, rng(9), passes=0)
    assert not bad["tag_ok"] and not bad["ok"] and bad["key"] is None


def test_privacy_amplification_removes_leaked_bits():
    st = bb84_session(2048, 0.02, rng(11))
    rest = st["sifted"] - st["sample"]
    assert st["final_bits"] == rest - st["leaked"] - 64 and st["final_bits"] >= 128


def test_retries_succeed_after_an_abort():
    hits = [s for s in range(300)
            if (lambda r: r[0] is not None and r[1]["sessions"] > 1)(bb84_exchange(2048, 0.10, rng(s)))]
    assert hits, "expected at least one seed where the first session aborts and a retry works"


def test_retries_give_up_with_eve():
    key, st = bb84_exchange(2048, 0.02, rng(3), max_sessions=3, eve=True)
    assert key is None and st["sessions"] == 3 and st["qubits"] == 3 * 2048


def test_matches_benchmark_script_without_eve():
    """Same rng seed gives the same key as the team benchmark script (bc3e08...)."""
    st = bb84_session(2048, 0.02, np.random.default_rng(42))
    assert st["key"].hex() == "bc3e08166e3e09c083bfe406c344cb5b"
