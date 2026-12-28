"""Join the six Area 2 training shards published with the MART repository."""

from pathlib import Path
import pickle


DATA_DIR = Path(__file__).parent / "data" / "ct_new_dma"
OUTPUT = DATA_DIR / "ct_new_dma_train.pkl"


def main() -> None:
    shards = [DATA_DIR / f"train{i}.pkl" for i in range(1, 7)]
    missing = [str(path) for path in shards if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing Area 2 training shards: " + ", ".join(missing))

    records = []
    for path in shards:
        with path.open("rb") as stream:
            part = pickle.load(stream)
        if not isinstance(part, list):
            raise TypeError(f"{path.name} does not contain a list")
        records.extend(part)
        print(f"Loaded {path.name}: {len(part):,} trajectories")

    with OUTPUT.open("wb") as stream:
        pickle.dump(records, stream, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"Wrote {OUTPUT.name}: {len(records):,} trajectories")


if __name__ == "__main__":
    main()
