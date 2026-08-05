"""Download Nerd Fonts glyphnames.json into assets/."""

from __future__ import annotations

from pathlib import Path
from urllib.request import urlopen

URL = "https://raw.githubusercontent.com/ryanoasis/nerd-fonts/refs/heads/master/glyphnames.json"
TARGET = Path("assets/glyphnames.json")


def main() -> int:
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(URL) as response:
        TARGET.write_bytes(response.read())
    print(f"Wrote {TARGET} from {URL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
