"""Fixture-specific localization mutations. Leaves the fixture files unchanged."""

from pathlib import Path
import plistlib
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RESOURCES = ROOT / "Sources/FixtureResources/Resources/en.lproj"
STRINGS = (RESOURCES / "Localizable.strings").read_text()
PLURALS = plistlib.loads((RESOURCES / "Localizable.stringsdict").read_bytes())
COPY = (ROOT / "Sources/FixtureResources/Copy.swift").read_text()
APP = (ROOT / "App/ShelfApp.swift").read_text()

USER_TEXT = {
    "title": ("shelf.title", "Reading shelf"),
    "error": ("shelf.error.service", "The shelf is unavailable."),
    "accessibility": ("shelf.accessibility.name", "Reader name"),
    "hint": ("shelf.accessibility.hint", "Names the owner of the shelf."),
    "value": ("shelf.accessibility.value", "No reader selected"),
    "announcement": ("shelf.accessibility.unloaded", "Shelf loading stopped."),
    "placeholder": ("shelf.placeholder", "Enter a reader name"),
}


def violations(strings=STRINGS, copy=COPY, app=APP, plurals=PLURALS):
    keys = set(re.findall(r'^"([^"]+)"\s*=', strings, re.MULTILINE))
    problems = []
    for surface, (key, text) in USER_TEXT.items():
        if key not in keys:
            problems.append(f"missing base entry: {surface}")
        if f'"{text}"' in copy + app:
            problems.append(f"inline text: {surface}")
    if "Bundle.module.localizedString(" not in copy:
        problems.append("incorrect owning bundle")
    if "value: nil" not in copy:
        problems.append("inline default")
    required_lookups = (
        "ShelfFailure.serviceUnavailable.message",
        "Copy.fieldName.text",
        "argument: Copy.unloaded.text",
    )
    if any(lookup not in app for lookup in required_lookups):
        problems.append("bypassed resource lookup")
    template = plurals["shelf.summary"]
    if template["NSStringLocalizedFormatKey"] != "%1$@ has %2$#@items@.":
        problems.append("unexpected template argument signature")
    if template["items"]["NSStringFormatValueTypeKey"] != "lld":
        problems.append("unexpected plural argument type")
    return problems


class LocalizationMutations(unittest.TestCase):
    def test_clean_fixture(self):
        self.assertEqual(violations(), [])

    def test_each_authored_surface_rejects_missing_base_key(self):
        for surface, (key, _) in USER_TEXT.items():
            with self.subTest(surface=surface):
                self.assertIn(f"missing base entry: {surface}", violations(strings=STRINGS.replace(key, key + ".mutation")))

    def test_each_authored_surface_rejects_literal_or_base_copy_inline(self):
        for surface, (_, text) in USER_TEXT.items():
            with self.subTest(surface=surface):
                self.assertIn(f"inline text: {surface}", violations(app=APP + f'\nlet wrong = "{text}"'))
                self.assertIn("inline default", violations(copy=COPY.replace("value: nil", f'value: "{text}"')))

    def test_wrong_bundle_raw_error_and_identifier_as_label(self):
        self.assertIn("incorrect owning bundle", violations(copy=COPY.replace("Bundle.module", "Bundle.main")))
        for before, after in [
            ("ShelfFailure.serviceUnavailable.message", "ShelfFailure.serviceUnavailable.rawValue"),
            ("Copy.fieldName.text", '"shelf.reader"'),
            ("argument: Copy.unloaded.text", 'argument: "shelf.error"'),
        ]:
            with self.subTest(after=after):
                self.assertIn("bypassed resource lookup", violations(app=APP.replace(before, after)))

    def test_template_argument_mutations(self):
        for text in ("%2$@ has %1$#@items@.", "%1$@ has {count}.", "%1$@ has "):
            with self.subTest(text=text):
                entry = {**PLURALS["shelf.summary"], "NSStringLocalizedFormatKey": text}
                self.assertIn("unexpected template argument signature", violations(plurals={"shelf.summary": entry}))
        entry = {**PLURALS["shelf.summary"], "items": {
            **PLURALS["shelf.summary"]["items"], "NSStringFormatValueTypeKey": "@",
        }}
        self.assertIn("unexpected plural argument type", violations(plurals={"shelf.summary": entry}))


if __name__ == "__main__":
    unittest.main()
