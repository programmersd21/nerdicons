# Generator cache

The canonical cached snapshot for this checkout is [`../../assets/glyphnames.json`](../../assets/glyphnames.json).
It is Nerd Fonts 3.5.0. In a release repository, place the cache at
`generator/data/glyphnames.json` (ignored by default); its SHA-256 is recorded in the generated manifest.
`python generator/generate.py --refresh --source generator/data/glyphnames.json` fetches only the pinned release tag.
