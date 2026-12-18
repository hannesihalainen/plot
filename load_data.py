
from pathlib import Path

import rdata
import read_tar_xz


STORE_DIR = Path("store")
RAW_DATA_DIR = Path("raw_data")


def load_data(name, include_solvers, exclude_solvers, force_load_raw=False):
    """Load cached Data, or extract raw data and cache it."""

    print("loading", name)
    STORE_DIR.mkdir(parents=True, exist_ok=True)

    json_file = STORE_DIR / f"{name}.json"
    raw_file = RAW_DATA_DIR / f"{name}.tar.xz"

    # Try loading cached JSON.
    if json_file.exists() and not force_load_raw:
        try:
            print("checking cached json")
            data = rdata.Data()
            data.load_from_file(json_file, include_solvers, exclude_solvers)
            if raw_file.exists():
                if data.commands is None:
                    print("cached json has no solver commands, will load raw data")
                elif raw_file.stat().st_mtime <= data.timestamp:
                    print("loaded from json")
                    return data
                else:
                    print("loaded json, but raw data is newer, will load raw data")
            else:
                print("raw data file does not exist, using cache")
                return data

        except Exception as e:
            print(f"failed to load cached JSON: {e}")
            print("falling back to raw data")

    # Load raw TAR.XZ.
    if not raw_file.exists():
        raise FileNotFoundError(f"Raw data file not found: {raw_file}")

    print("will load raw data from tar.xz")

    data = rdata.Data()
    read_tar_xz.read_tar_xz(data, raw_file, ["*"], [])

    data.set_timestamp(raw_file.stat().st_mtime)
    print("loaded from tar.xz")
    print("will save to .json cache")
    data.save_to_file(json_file)
    print(".json cache stored")
    data.filter_solvers(include_solvers, exclude_solvers)
    return data

