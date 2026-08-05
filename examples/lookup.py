"""Dynamic lookup by name, glyph, and codepoint."""

from nerdicons import IconNotFoundError, icons


def main() -> None:
    by_name = icons.get("fa-github")
    by_codepoint = icons.from_codepoint("f09b")
    by_glyph = icons.get(str(by_name))

    assert by_name is by_codepoint is by_glyph
    print(f"{by_name.name}: {by_name.glyph} ({by_name.unicode()})")

    try:
        icons.get("not-a-real-icon")
    except IconNotFoundError as error:
        print(error)


if __name__ == "__main__":
    main()
