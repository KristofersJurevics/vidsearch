"""Property tests for the temporal merge independently of the encoders."""

from itertools import combinations

from hypothesis import example, given
from hypothesis import strategies as st

from vidsearch.core import merge_hits

_video_times = st.tuples(
    st.sampled_from(("a.mp4", "b.mp4", "c.mp4")),
    st.integers(min_value=0, max_value=30).map(lambda tick: tick / 4),
)
_hit = st.tuples(_video_times, st.integers(min_value=0, max_value=5))
_hits = st.lists(_hit, max_size=25)
_windows = st.integers(min_value=0, max_value=16).map(lambda tick: tick / 4)


@given(rows=_hits, window=_windows)
@example(rows=[(("a.mp4", 1.0), 0), (("a.mp4", 1.5), 1), (("b.mp4", 1.5), 0)], window=0.5)
def test_merging_keeps_only_input_hits_and_separates_nearby_hits(rows, window):
    hits = [(score, {"video": video, "t": time}) for (video, time), score in rows]
    merged = merge_hits(hits, window=window)

    assert len(merged) <= len(hits)
    assert all(hit in hits for hit in merged)
    for (_, first), (_, second) in combinations(merged, 2):
        if first["video"] == second["video"]:
            assert abs(first["t"] - second["t"]) > window

    for score, meta in hits:
        if (score, meta) not in merged:
            assert any(
                kept_score >= score
                and kept["video"] == meta["video"]
                and abs(kept["t"] - meta["t"]) <= window
                for kept_score, kept in merged
            )


@given(rows=st.lists(_hit, unique_by=lambda row: row[0], max_size=25))
def test_zero_window_preserves_distinct_hits_in_ranked_order(rows):
    hits = [(score, {"video": video, "t": time}) for (video, time), score in rows]

    assert merge_hits(hits, window=0) == sorted(hits, key=lambda hit: hit[0], reverse=True)


@given(times=st.lists(_video_times, max_size=25), window=_windows)
@example(times=[("a.mp4", 0.0), ("a.mp4", 0.5), ("b.mp4", 0.5), ("a.mp4", 2.0)], window=0.5)
@example(times=[("a.mp4", 0.5), ("a.mp4", 0.5), ("b.mp4", 0.5)], window=0.0)
def test_tied_hits_keep_their_relative_order_and_first_duplicate(times, window):
    hits = [(1, {"video": video, "t": time, "row": row}) for row, (video, time) in enumerate(times)]
    merged = merge_hits(hits, window=window)
    rows = [meta["row"] for _, meta in merged]

    assert rows == sorted(set(rows))
    for row, (video, time) in enumerate(times):
        if row not in rows:
            assert any(
                earlier < row and times[earlier][0] == video and abs(times[earlier][1] - time) <= window
                for earlier in rows
            )
