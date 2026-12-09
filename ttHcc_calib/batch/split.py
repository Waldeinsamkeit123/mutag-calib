"""Split a PocketCoffea fileset into independent, single-dataset batch jobs."""


def lfn(pfn):
    """Extract the CMS logical file name from a site-specific access path."""
    return pfn[pfn.index("/store/"):]


def split_filesets(filesets, n_jobs, file_info=None):
    """Allocate slots by dataset events, then balance whole files within their dataset."""
    nfiles = {name: len(entry["files"]) for name, entry in filesets.items()}
    if not len(filesets) <= n_jobs <= sum(nfiles.values()):
        raise ValueError("Job count must lie between the number of datasets and the number of files")

    events = {name: int(entry["metadata"]["nevents"]) for name, entry in filesets.items()}
    slots = dict.fromkeys(filesets, 1)
    for _ in range(n_jobs - len(filesets)):
        available = (name for name in filesets if slots[name] < nfiles[name])
        largest = max(available, key=lambda name: events[name] / slots[name])
        slots[largest] += 1

    jobs = []
    for name, entry in filesets.items():
        count = slots[name]
        if file_info is None:
            pieces = [entry["files"][offset::count] for offset in range(count)]
        else:
            pieces = [[] for _ in range(count)]
            loads = [0] * count
            # Assign largest files first so a single large file cannot dominate the last job.
            sizes = {pfn: file_info[lfn(pfn)]["events"] for pfn in entry["files"]}
            for pfn in sorted(entry["files"], key=sizes.get, reverse=True):
                dest = min(range(count), key=loads.__getitem__)
                pieces[dest].append(pfn)
                loads[dest] += sizes[pfn]
        for files in pieces:
            jobs.append({name: {**entry, "files": files}})
    return jobs
