[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/jjmc89-bot/bsiconsbot/main.svg)](https://results.pre-commit.ci/latest/github/jjmc89-bot/bsiconsbot/main) [![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

# BSicons bot

This utility is used to manage [BSicons](https://commons.wikimedia.org/wiki/BSicon) on [Wikimedia](https://www.wikimedia.org/) projects.

* `bsicons-reporter`
* `bsicons-replacer`

For wikis using BSicon quote and overlay templates, the replacer's local
JSON configuration can include these optional keys:

```json
{"quote_template": "bsq", "overlay_templates": ["BS-o"]}
```

Use the wiki's preferred quote template name; redirects to either template
are recognized. When a quoted icon is renamed, its original label is kept
unless an explicit `alt` was already supplied. In overlays, only numbered
icon parameters are updated, and an explicit `txt` disables the rewrite.
