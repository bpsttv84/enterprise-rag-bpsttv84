from src.search.fusion import reciprocal_rank_fusion


def test_rrf_rewards_high_rank_in_both():
    dense = [("a", 0.9), ("b", 0.8), ("c", 0.7)]
    sparse = [("b", 5.0), ("a", 4.0), ("d", 3.0)]
    fused = reciprocal_rank_fusion(dense, sparse, k=60)
    ids = [cid for cid, _ in fused]
    # a и b высоко в обоих списках → впереди c и d
    assert set(ids[:2]) == {"a", "b"}
    assert "d" in ids and "c" in ids


def test_rrf_merges_unique_ids():
    fused = reciprocal_rank_fusion([("a", 1.0)], [("b", 1.0)], k=60)
    assert {cid for cid, _ in fused} == {"a", "b"}


def test_rrf_empty():
    assert reciprocal_rank_fusion([], []) == []
