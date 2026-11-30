"""Work shared among processes without changing the answer (docs/determinism.md, rule 1).

A long list of items (seeds, places) is cut into consecutive blocks of a fixed size. Each block is worked through
by one process, in order, and the blocks' results come back in block order. Whoever joins them does so in that
order. So the result is the same, to the last bit, however many processes share the work: the number of processes
decides only who does which block.

If a process dies (killed for lack of memory, say), the work stops at once with an error. (Up to stage 4b's first
start of its registered run the processes were a `multiprocessing.Pool`, which replaces a killed process and then
waits for its lost block forever.) At most twice as many blocks as processes are in flight at once, so that what
finished blocks leave behind for the caller (results in memory, files on the disk) stays bounded.
"""
import collections
import concurrent.futures
import multiprocessing


def in_blocks(function, items, size, workers=1):
    """Give `function(block)` for each consecutive block of `size` items, in block order.

    `function` must be defined at the top of a module, since a worker process finds it by name. The processes are
    forks of this one, so they see everything it has built so far without being sent it. A process that dies raises
    `concurrent.futures.process.BrokenProcessPool` here."""
    blocks = [items[i:i + size] for i in range(0, len(items), size)]
    if workers <= 1 or len(blocks) <= 1:
        for block in blocks:
            yield function(block)
        return
    count = min(workers, len(blocks))
    with concurrent.futures.ProcessPoolExecutor(count, mp_context=multiprocessing.get_context("fork")) as pool:
        flying = collections.deque()
        try:
            for block in blocks:
                if len(flying) == 2 * count:    # the oldest is given back before another block is sent
                    yield flying.popleft().result()
                flying.append(pool.submit(function, block))
            while flying:
                yield flying.popleft().result()
        finally:
            for future in flying:               # on an error, blocks not yet started are not started
                future.cancel()
