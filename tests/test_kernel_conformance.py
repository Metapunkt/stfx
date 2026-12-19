"""Appendix E conformance tests for stfx_core (XNOR-Kronecker with Ìbejì pairing)."""
import itertools
import numpy as np
import pytest

import stfx_core
from stfx_core import (
    CDCPState, IFA_ODU, Seed, address_to_index, bits_to_pm1, cell_at, cell_at_address,
    complementarity_report, expand_seed_matrix, index_to_address, pm1_to_bits,
    row_at, row_at_address, seed_complement_closed,
)
from stfx_core.kernel import boolean_tensor_product

FAMILIES = ["primary", "transitional", "rhythmic", "alternating"]
EXTRA = {
    "asym4": [[1, 0, 0, 0], [0, 1, 1, 0], [1, 1, 0, 1], [0, 0, 1, 1]],
    "s2": [[1, 0], [1, 1]],
    "s3": [[0, 1, 1], [1, 0, 0], [1, 1, 0]],
}
SEEDS = {f: IFA_ODU.seed(f).as_list() for f in FAMILIES}
SEEDS.update(EXTRA)
IDS = list(SEEDS)


def kron_pow(m, k):
    out = m
    for _ in range(k - 1):
        out = np.kron(out, m)
    return out


@pytest.mark.parametrize("name", IDS)
@pytest.mark.parametrize("depth", [0, 1, 2])
def test_exhaustive_lookup(name, depth):
    S = SEEDS[name]
    s = len(S)
    F = expand_seed_matrix(S, depth)
    Fp = expand_seed_matrix(S, depth, pm1=True)
    for i in range(F.shape[0]):
        ra = index_to_address(i, depth, s)
        assert np.array_equal(row_at(S, i, depth), F[i])
        assert np.array_equal(row_at_address(S, ra), F[i])
        assert np.array_equal(row_at(S, i, depth, pm1=True), Fp[i])
        for j in range(F.shape[1]):
            assert cell_at(S, i, j, depth) == F[i, j]
            assert cell_at(S, i, j, depth, pm1=True) == Fp[i, j]
            assert cell_at_address(S, ra, index_to_address(j, depth, s)) == F[i, j]


@pytest.mark.parametrize("name", IDS)
def test_sampled_depth3(name):
    S = SEEDS[name]
    F = expand_seed_matrix(S, 3)
    rng = np.random.default_rng(0)
    n = F.shape[0]
    for i, j in rng.integers(0, n, size=(300, 2)):
        assert cell_at(S, int(i), int(j), 3) == F[i, j]
    for i in rng.integers(0, n, size=30):
        assert np.array_equal(row_at(S, int(i), 3), F[i])


@pytest.mark.parametrize("fam", FAMILIES)
def test_depth5_without_materialising(fam, monkeypatch):
    S = SEEDS[fam]
    import stfx_core.kernel as K
    ref3 = K.expand_seed_matrix(S, 3)
    def boom(*a, **k):
        raise AssertionError("field materialised")
    monkeypatch.setattr(K, "expand_seed_matrix", boom)
    monkeypatch.setattr(K, "boolean_tensor_product", boom)
    n = 4 ** 6
    row = row_at(S, n - 1, 5)
    assert row.shape == (n,)
    # Self-similarity: depth-5 cell = product of depth-3 cell and depth-1 cell in +-1.
    for i, j in [(0, 0), (n - 1, n - 1), (1234, 3210), (4000, 17)]:
        hi_i, lo_i = divmod(i, 16)
        hi_j, lo_j = divmod(j, 16)
        expect = (2 * ref3[hi_i, hi_j] - 1) * cell_at(S, lo_i, lo_j, 1, pm1=True)
        assert cell_at(S, i, j, 5, pm1=True) == expect
        assert row[j] == cell_at(S, n - 1, j, 5)


@pytest.mark.parametrize("name", IDS)
@pytest.mark.parametrize("depth", [0, 1, 2, 3])
def test_xnor_kronecker_is_kron_in_pm1(name, depth):
    S = SEEDS[name]
    assert np.array_equal(bits_to_pm1(expand_seed_matrix(S, depth)),
                          kron_pow(bits_to_pm1(np.array(S)), depth + 1))


def test_operand_orientation():
    A = np.array(EXTRA["asym4"])
    B = np.array([[1, 0, 1, 1], [0, 0, 1, 0], [1, 1, 1, 0], [0, 1, 0, 0]])
    assert np.array_equal(bits_to_pm1(boolean_tensor_product(A, B)),
                          np.kron(bits_to_pm1(A), bits_to_pm1(B)))


@pytest.mark.parametrize("name", IDS)
@pytest.mark.parametrize("k", [1, 2, 3, 4])
def test_sign_law(name, k):
    Sp = bits_to_pm1(np.array(SEEDS[name]))
    assert np.array_equal(kron_pow(-Sp, k), ((-1) ** k) * kron_pow(Sp, k))


@pytest.mark.parametrize("name", IDS)
@pytest.mark.parametrize("depth", [0, 1, 2])
def test_ibeji_iff_complement_closed(name, depth):
    S = SEEDS[name]
    rep = complementarity_report(expand_seed_matrix(S, depth))
    assert rep["complementarity_verified"] is seed_complement_closed(S)


@pytest.mark.parametrize("fam,unique,pairs,verified", [
    ("primary", 32, 16, True), ("transitional", 146, 65, False),
    ("rhythmic", 256, 0, False), ("alternating", 146, 65, False)])
def test_known_answers_depth3(fam, unique, pairs, verified):
    st = CDCPState(seed=IFA_ODU.seed(fam), depth=3)
    s = st.stats()
    assert (s["unique_rows"], s["complementary_pairs"], s["complementarity_verified"]) == (unique, pairs, verified)
    assert seed_complement_closed(st.seed.as_list()) is verified


def test_address_roundtrip_and_errors():
    for base, depth in [(2, 3), (3, 2), (4, 0), (4, 3)]:
        for i in range(base ** (depth + 1)):
            a = index_to_address(i, depth, base)
            assert len(a) == depth + 1 and address_to_index(a, base) == i
    assert index_to_address(27, 2) == (1, 2, 3)
    assert index_to_address(4 ** 6 - 1, 5) == (3,) * 6
    for args in [(0, -1), (0, 1, 1), (-1, 1), (16, 1)]:
        with pytest.raises(ValueError):
            index_to_address(*args)
    for args in [((),), ((4,),), ((-1,),), ((0,), 1)]:
        with pytest.raises(ValueError):
            address_to_index(*args)
    S = SEEDS["primary"]
    with pytest.raises(ValueError):
        cell_at_address(S, (0, 1), (0,))
    with pytest.raises(ValueError):
        cell_at_address(S, (), ())
    with pytest.raises(ValueError):
        cell_at(S, 16, 0, 1)
    with pytest.raises(ValueError):
        cell_at([[0, 2], [1, 1]], 0, 0, 0)


def test_pm1_roundtrip_and_errors():
    b = np.array([[0, 1], [1, 0]])
    p = bits_to_pm1(b)
    assert np.array_equal(p, [[-1, 1], [1, -1]]) and p.dtype.kind == "i"
    assert np.array_equal(pm1_to_bits(p), b) and pm1_to_bits(p).dtype.kind == "i"
    with pytest.raises(ValueError):
        pm1_to_bits(np.array([0, 1]))
    with pytest.raises(ValueError):
        bits_to_pm1(np.array([2]))


@pytest.mark.parametrize("fam", FAMILIES)
def test_cdcp_state(fam):
    st = CDCPState(seed=IFA_ODU.seed(fam), depth=2)
    F = st.field()
    assert np.array_equal(st.field_pm1(), bits_to_pm1(F))
    for i in range(F.shape[0]):
        assert np.array_equal(st.row_at(i), F[i])
        assert np.array_equal(st.row_at(i, pm1=True), 2 * F[i] - 1)
        assert all(st.cell_at(i, j) == F[i, j] for j in range(0, F.shape[1], 7))
        row, rec = st.collapse(i)
        assert np.array_equal(row, F[i]) and rec.index == i
        t = st.twin_index(i)
        if t is not None:
            assert np.array_equal(F[t], 1 - F[i])
    th = st.verify_theorems()
    assert th["theorem3_scaling"] is True
    assert th["theorem2_holds"] is th["seed_complement_closed"]


def test_legacy_default_unchanged():
    S = SEEDS["transitional"]
    assert set(np.unique(expand_seed_matrix(S, 2)).tolist()) <= {0, 1}
    assert stfx_core.__version__ == "0.1.0"
