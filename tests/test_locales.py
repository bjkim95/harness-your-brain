import re
import unittest

from hyb import lines as L


def shape(obj):
    """Nested keys plus the {placeholders} of every message."""
    if isinstance(obj, dict):
        return {k: shape(v) for k, v in obj.items() if k not in ("lang", "review")}
    if isinstance(obj, str):
        return sorted(set(re.findall(r"\{(\w+)\}", obj)))
    if isinstance(obj, list):
        return "list"
    return type(obj).__name__


class Locales(unittest.TestCase):
    def test_every_locale_has_the_same_keys_and_placeholders(self):
        # A missing key or placeholder in one language would only show up as a
        # crash for users of that language, so it must fail here instead.
        base = shape(L.locale("en"))
        for lang in L.LANGS:
            self.assertEqual(shape(L.locale(lang)), base, lang)

    def test_every_record_key_has_a_prefix_in_every_language(self):
        for lang in L.LANGS:
            self.assertEqual(sorted(L.locale(lang)["prefixes"]), sorted(L.KEYS), lang)

    def test_no_alias_is_claimed_by_two_keys(self):
        # Record lines (p o i u s) and procedure lines (c) share one namespace.
        seen = {}
        shortcuts = set(L.SHORTCUTS) | set(L.PROCEDURE_SHORTCUTS)
        for lang in L.LANGS:
            loc = L.locale(lang)
            for group in ("prefixes", "procedures"):
                for key, aliases in loc[group].items():
                    for alias in aliases:
                        norm = re.sub(r"\s+", "", alias).casefold()
                        self.assertIn(seen.setdefault(norm, key), (key,), alias)
                        self.assertNotIn(norm, shortcuts, alias)

    def test_every_procedure_has_a_name_in_every_language(self):
        for lang in L.LANGS:
            self.assertEqual(sorted(L.locale(lang)["procedures"]), sorted(L.PROCEDURES), lang)


if __name__ == "__main__":
    unittest.main()
