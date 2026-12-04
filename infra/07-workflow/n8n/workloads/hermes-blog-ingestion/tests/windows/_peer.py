"""Peer process for cross-process lock / create-once tests."""

import os
import sys
import time

sys.path.insert(0, os.environ["RR_BUNDLE"])
from research_report import private_records as pr


def main(argv):
    command, path = argv[1], argv[2]
    store = pr.PrivateRecords(path)
    try:
        if command == "lock":
            key, timeout = argv[3], float(argv[4])
            try:
                with store.lock(key, timeout=timeout):
                    print("ACQUIRED", flush=True)
            except pr.RecordError as error:
                print(
                    "BUSY" if str(error) == "lock_busy" else f"ERR:{error}", flush=True
                )
        elif command == "hold":
            with store.lock(argv[3]):
                print("READY", flush=True)
                time.sleep(120)
        elif command == "create":
            name, raw = argv[3], argv[4].encode()
            try:
                print("CREATED" if store.create(name, raw) else "REPLAY", flush=True)
            except pr.RecordError as error:
                print(f"ERR:{error}", flush=True)
    finally:
        store.close()


if __name__ == "__main__":
    main(sys.argv)
