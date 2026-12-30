from __future__ import annotations

import json
import re
import unittest
from dataclasses import dataclass
from types import SimpleNamespace
from unittest.mock import PropertyMock, patch

import jsoncfg
import mwparserfromhell

from bsiconsbot.cli import replacer


@dataclass(frozen=True)
class OfflineIcon:
    name: str

    def title(self) -> str:
        return self.name


class TemplateReplacementTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bot = object.__new__(replacer.BSiconsReplacer)
        self.bot.opt = SimpleNamespace(
            bsicons_map={
                OfflineIcon("OLD"): OfflineIcon("NEW"),
                OfflineIcon("A"): OfflineIcon("B"),
            },
        )
        site = SimpleNamespace(namespaces=SimpleNamespace(TEMPLATE=10))
        self.page = SimpleNamespace(site=site, replacements=set())
        self.config = SimpleNamespace(
            bs_templates={},
            file_regex=re.compile(r"(?!x)x"),
            summary_prefix="Replace",
            railway_track_templates=set(),
            routemap_templates=set(),
            quote_template="bsq",
            quote_templates={"BSicon quote", "bsq", "BS-q"},
            overlay_templates={"BS-o", "bso"},
        )
        for attr, value in (
            ("site_config", self.config),
            ("current_page", self.page),
        ):
            self.enterContext(
                patch.object(
                    replacer.BSiconsReplacer,
                    attr,
                    new_callable=PropertyMock,
                    return_value=value,
                )
            )
        self.enterContext(
            patch.object(
                replacer,
                "Page",
                side_effect=lambda site, title, ns: title.strip(),
            )
        )
        self.enterContext(
            patch.object(
                replacer,
                "BSiconPage",
                side_effect=lambda site, *, name: OfflineIcon(name),
            )
        )

    def rewrite(self, source: str) -> str:
        code = mwparserfromhell.parse(source)
        self.bot.replace_template_files(code)
        return str(code)

    def test_quote_keeps_old_display_name(self) -> None:
        expected = "{{bsq|NEW|alt=OLD}}"
        self.assertEqual(self.rewrite("{{BSicon quote|OLD}}"), expected)
        self.assertEqual(self.rewrite(expected), expected)
        self.assertEqual(len(self.page.replacements), 1)

    def test_existing_quote_label_and_other_fields_are_not_icons(self) -> None:
        self.assertEqual(
            self.rewrite("{{BS-q|1=OLD|2=A|alt=A|link=OLD}}"),
            "{{bsq|1=NEW|2=A|alt=A|link=OLD}}",
        )
        for source in ("{{bsq|other|alt=OLD}}", "{{BS-q|alt=OLD}}"):
            self.assertEqual(self.rewrite(source), source)

    def test_overlay_only_rewrites_numbered_icons(self) -> None:
        self.assertEqual(
            self.rewrite("{{bso|OLD|2=A|link=OLD|3=unknown}}"),
            "{{bso|NEW|2=B|link=OLD|3=unknown}}",
        )
        self.assertEqual(len(self.page.replacements), 2)

    def test_overlay_with_txt_is_untouched_even_if_empty(self) -> None:
        for value in ("", "OLD"):
            source = "{{BS-o|OLD|2=A|txt=" + value + "}}"
            self.assertEqual(self.rewrite(source), source)
        self.assertFalse(self.page.replacements)

    def test_unconfigured_templates_are_untouched(self) -> None:
        source = "{{unrelated|OLD|alt=A}}"
        self.assertEqual(self.rewrite(source), source)
        self.assertFalse(self.page.replacements)

    def test_page_pipeline_proposes_expected_edit_without_saving(self) -> None:
        self.page.text = "{{BSicon quote|OLD}} and {{BS-o|A|txt=old}}"
        with (
            patch.object(
                replacer.BSiconsReplacer,
                "site_disabled",
                new_callable=PropertyMock,
                return_value=False,
            ),
            patch.object(self.bot, "put_current") as save,
        ):
            self.bot.treat_page()
        self.assertEqual(
            save.call_args.args[0],
            "{{bsq|NEW|alt=OLD}} and {{BS-o|A|txt=old}}",
        )

    def test_comments_are_not_rewritten(self) -> None:
        self.assertEqual(
            self.rewrite("{{bsq|OLD<!-- OLD -->}}"),
            "{{bsq|NEW<!-- OLD -->|alt=OLD}}",
        )

    def test_other_bs_templates_keep_their_prefix_rule(self) -> None:
        self.config.bs_templates = {"O": {"legacy"}}
        self.bot.opt.bsicons_map[OfflineIcon("OLD")] = OfflineIcon("OTHER")
        self.assertEqual(self.rewrite("{{legacy|LD|A}}"), "{{legacy|THER|B}}")
        self.bot.opt.bsicons_map[OfflineIcon("OLD")] = OfflineIcon("NEW")
        self.assertEqual(self.rewrite("{{legacy|LD}}"), "{{legacy|LD}}")


class ConfigurationTests(unittest.TestCase):
    def test_configured_and_unconfigured_templates(self) -> None:
        site = SimpleNamespace(namespaces=SimpleNamespace(FILE=["File"]))
        with (
            patch(
                "bsiconsbot.options_classes.Page",
                side_effect=lambda site, name, ns: name,
            ),
            patch(
                "bsiconsbot.options_classes.get_redirects",
                side_effect=lambda pages: pages,
            ),
        ):
            for source, expected_quote, expected_overlays in (
                ({"BS_templates": ["BS"]}, set(), set()),
                (
                    {"quote_template": "bsq", "overlay_templates": ["BS-o"]},
                    {"bsq"},
                    {"BS-o"},
                ),
            ):
                local = replacer.process_local_config(
                    jsoncfg.loads_config(json.dumps(source))
                )
                config = replacer.process_site_config(
                    jsoncfg.loads_config(json.dumps(local)), site
                )
                self.assertEqual(config.quote_templates, expected_quote)
                self.assertEqual(config.overlay_templates, expected_overlays)
