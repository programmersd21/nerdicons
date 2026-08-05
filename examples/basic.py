"""A tiny introduction to nerdicons.

Run with: python examples/basic.py
"""

from nerdicons import icons
from nerdicons.icons import MANIFEST


def main() -> None:
    github = icons.fa.github
    print(f"GitHub: {github}  ({github.unicode()})")
    print(f"Python reference: icons.{github.namespace}.{github.name}")

    print("\nA few Rust-related matches:")
    for icon in icons.search("rust", limit=3):
        print(f"  {icon}  icons.{icon.namespace}.{icon.name}")

    print(f"\nThere are {len(icons):,} icons in Nerd Fonts {MANIFEST['upstream_version']}")


if __name__ == "__main__":
    main()
