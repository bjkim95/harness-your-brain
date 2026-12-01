import unittest

from hyb import lines as L


class PrefixLines(unittest.TestCase):
    def keys(self, prompt, **kw):
        return [k for k, _, _, _ in L.parse_prompt(prompt, **kw)[0]]

    def test_every_language_and_shortcut_maps_to_the_same_key(self):
        # The same judgement typed in any language must be stored under one key,
        # or the report would split one person's predictions into several piles.
        for line in ("p: x", "Prediction: x", "예측: x", "预测：x", "預測: x", "予測：x"):
            self.assertEqual(self.keys(line), ["predict"], line)
        for line in ("m: x", "My understanding: x", "IIUC: x", "내이해: x", "我的理解: x", "私の理解: x"):
            self.assertEqual(self.keys(line), ["understanding"], line)
        for line in ("o: x", "Otherwise: x", "아니면: x", "否则：x", "外れたら：x"):
            self.assertEqual(self.keys(line), ["otherwise"], line)

    def test_spacing_case_and_fullwidth_colon_do_not_matter(self):
        self.assertEqual(self.keys("내 이해: x"), ["understanding"])
        self.assertEqual(self.keys("PREDICTION: x"), ["predict"])
        self.assertEqual(self.keys("미확인： x"), ["unchecked"])

    def test_only_the_block_at_the_top_counts(self):
        # A pasted YAML line like `p: 0.5` further down must not be stored as a prediction.
        found, request = L.parse_prompt("p: 수렴할 것\n\no: 아니면 되돌림\n학습 돌려줘\np: 0.5")
        self.assertEqual([k for k, _, _, _ in found], ["predict", "otherwise"])
        self.assertIn("p: 0.5", request)

    def test_unit_reference_after_colon(self):
        (key, _, body, ref), = L.parse_prompt("u: #a3f2 seed 하나만 봄")[0]
        self.assertEqual((key, body, ref), ("unchecked", "seed 하나만 봄", "a3f2"))

    def test_shortcuts_can_be_turned_off(self):
        self.assertEqual(self.keys("p: x", short_aliases=False), [])
        self.assertEqual(self.keys("예측: x", short_aliases=False), ["predict"])

    def test_not_prefix_lines(self):
        # `Hypothesis:` is deliberately not an alias: it is a research claim, not a guess.
        for prompt in ("Hypothesis: x", "가설: x", "/hyb:report", "http://example.com", "Note: x"):
            self.assertEqual(self.keys(prompt), [], prompt)


class Relayed(unittest.TestCase):
    def test_wrapped_messages_are_relayed(self):
        self.assertTrue(L.is_relayed('<cross-session-message from="x">\np: y\n</cross-session-message>'))
        self.assertTrue(L.is_relayed("<teammate-message>p: y"))
        self.assertTrue(L.is_relayed("[hyb unit 3] p: y"))

    def test_typed_prompts_are_not(self):
        for prompt in ("p: y", "a < b 인지 봐줘", "  예측: y"):
            self.assertFalse(L.is_relayed(prompt), prompt)


if __name__ == "__main__":
    unittest.main()
