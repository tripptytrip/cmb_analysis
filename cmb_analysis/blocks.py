"""Work shared among processes without changing the answer (docs/determinism.md, rule 1).

A long list of items (seeds, places) is cut into consecutive blocks of a fixed size. Each block is worked through
by one process, in order, and the blocks' results come back in block order. Whoever joins them does so in that
order. So the result is the same, to the last bit, however many processes share the work: the number of processes
decides only who does which block.
"""
import multiprocessing


def in_blocks(function, items, size, workers=1):
    """Give `function(block)` for each consecutive block of `size` items, in block order.

    `function` must be defined at the top of a module, since a worker process finds it by name. The processes are
    forks of this one, so they see everything it has built so far without being sent it."""
    blocks = [items[i:i + size] for i in range(0, len(items), size)]
    if workers <= 1 or len(blocks) <= 1:
        for block in blocks:
            yield function(block)
        return
    with multiprocessing.get_context("fork").Pool(min(workers, len(blocks))) as pool:
        yield from pool.imap(function, blocks, chunksize=1)
