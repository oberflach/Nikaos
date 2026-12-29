# Local (Nikaos): how many times each page or video has failed during a search.
import json


def give_up(offset_file, key, tries=3):
    """Count one more failure for `key`; True once it failed `tries` times."""
    if not offset_file:
        return True
    path = offset_file + "_fail"
    try:
        with open(path) as f:
            fails = json.load(f)
    except (OSError, ValueError):
        fails = {}
    fails[key] = fails.get(key, 0) + 1
    with open(path, "w") as f:
        json.dump(fails, f)
    return fails[key] >= tries
