import unittest

from scripts.build import generate
from scripts.rules import clash_rules, read_categories, text_rules


class RuleTests(unittest.TestCase):
    def test_clash_only_domains(self):
        rules = clash_rules("""# NAME: Netflix
DOMAIN-SUFFIX,Netflix.com
DOMAIN,netflix.com
DOMAIN,edge.example.org.
DOMAIN-KEYWORD,netflix
DOMAIN-REGEX,.*netflix
IP-CIDR,192.0.2.0/24,no-resolve
PROCESS-NAME,Netflix
DOMAIN-SUFFIX,*.bad.example
DOMAIN,192.0.2.1
""")
        self.assertEqual(rules, {"netflix.com", "-.edge.example.org"})

    def test_attributes_and_plain_lists(self):
        lines = ["cn", "domain:openai.com", "full:api.example.org:@!cn",
                 "domain:ad.example.org:@telemetry,@ads", "full:a.cn:@cn",
                 "regexp:.*", "keyword:openai", "bad..name", "2001:db8::1"]
        self.assertEqual(text_rules(lines, exclude_cn=True), {"cn", "openai.com", "-.api.example.org"})
        self.assertIn("-.a.cn", text_rules(lines))

    def test_incomplete_upstream(self):
        with self.assertRaisesRegex(ValueError, "Missing categories"):
            read_categories(b"lists: []", {"openai"})
        with self.assertRaisesRegex(ValueError, "Incomplete category"):
            read_categories(b"lists: [{name: openai, length: 1, rules: []}]", {"openai"})

    def test_separate_services_and_aggregates(self):
        mapping = {"ai": {"claude": ["A", "B"]}, "media": {"netflix": ["C"]}}
        data = {"A": {"-.claude.ai"}, "B": {"claude.ai"}, "C": {"netflix.com"},
                "category-ai-!cn": {"other.ai"}, "china": {"cn"}, "global": {"example.com"}}
        files = generate(mapping, data)
        self.assertEqual(files["ai/claude"], {"claude.ai"})
        self.assertEqual(files["ai"], {"claude.ai", "other.ai"})
        self.assertEqual(files["media"], {"netflix.com"})
        self.assertEqual(files["media/netflix"], {"netflix.com"})
