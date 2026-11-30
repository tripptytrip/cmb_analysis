import os
import pathlib
import time

import cmb_analysis  # noqa: F401
import numpy as np

from cmb_analysis import blocks, rng

SCALE = {"by": 3.0}          # set before the processes start: a fork sees it


def work(seeds):
    """A stand-in for a block of skies: sums that depend on the order within the block, and say who did them."""
    total = 0.0
    for seed in seeds:
        total = total + SCALE["by"] * rng.stream(seed, "sky").standard_normal(1000)
    return list(seeds), total, os.getpid()


def joined(workers, size=7):
    parts = list(blocks.in_blocks(work, list(range(1, 61)), size, workers))
    total = 0.0
    for _, part, _ in parts:
        total = total + part
    return [s for seeds, _, _ in parts for s in seeds], total, {pid for _, _, pid in parts}


def test_blocks_come_back_in_order_whoever_does_them():
    order_1, total_1, who_1 = joined(1)
    order_3, total_3, who_3 = joined(3)
    assert order_1 == order_3 == list(range(1, 61))
    assert total_1.tobytes() == total_3.tobytes()                    # the same bits from one process and from three
    assert who_1 == {os.getpid()} and os.getpid() not in who_3      # with three, other processes did the work


def test_the_block_size_is_part_of_the_answer_and_the_number_of_processes_is_not():
    _, sevens, _ = joined(2, size=7)
    _, again, _ = joined(4, size=7)
    assert sevens.tobytes() == again.tobytes()
    _, tens, _ = joined(2, size=10)
    assert np.allclose(sevens, tens, rtol=1e-12, atol=1e-9)            # another block size adds in another order


def dies(seeds):
    """A block whose process is killed, as one killed for lack of memory would be."""
    if 13 in seeds:
        os.kill(os.getpid(), 9)
    return list(seeds)


def test_a_process_that_dies_stops_the_work_instead_of_leaving_it_waiting():
    import concurrent.futures.process
    import pytest
    with pytest.raises(concurrent.futures.process.BrokenProcessPool):
        list(blocks.in_blocks(dies, list(range(1, 31)), 5, 3))


def leaves_a_file(block):
    path = pathlib.Path(os.environ["CMB_TEST_BLOCKS"]) / str(block[0])
    path.write_text("left behind")
    return path


def test_what_finished_blocks_leave_behind_stays_bounded(tmp_path, monkeypatch):
    # Stage 4b's run leaves each block's sums of squares in a file (about 1.2 GB) for the caller to join; a slow
    # caller must not let the processes run on ahead and fill the disk.
    monkeypatch.setenv("CMB_TEST_BLOCKS", str(tmp_path))
    most = 0
    for path in blocks.in_blocks(leaves_a_file, list(range(40)), 1, workers=2):
        most = max(most, len(list(tmp_path.iterdir())))
        time.sleep(0.02)
        path.unlink()
    assert most <= 4
