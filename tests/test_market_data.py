import unittest

from stock_agent.market_data import (
    MarketDataError,
    _discover_google_dataset_ids,
    _extract_google_finance_articles,
)


SAMPLE_GOOGLE_FINANCE_HTML = """
<html>
  <body>
    <script>
      AF_initDataCallback({key: 'ds:0', data:[["ignore"]]});
      AF_initDataCallback({key: 'ds:12', data:[
        ["https://example.com/a", "Title A", "Reuters", null, 1730000000, "Summary A"],
        ["https://example.com/b", "Title B", "CNBC", null, 1730001000, "Summary B"]
      ]});
      AF_initDataCallback({key: 'ds:13', data:[
        ["https://example.com/b", "Title B", "CNBC", null, 1730001000, "Summary B"],
        ["https://example.com/c", "Title C", "WSJ", null, 1730002000, "Summary C"]
      ]});
    </script>
  </body>
</html>
"""


class MarketDataParserTests(unittest.TestCase):
    def test_discovers_dataset_ids_with_preferred_first(self):
        dataset_ids = _discover_google_dataset_ids(SAMPLE_GOOGLE_FINANCE_HTML, preferred="18")
        self.assertEqual(dataset_ids, ["18", "0", "12", "13"])

    def test_extract_articles_scans_all_datasets_and_dedupes(self):
        articles = _extract_google_finance_articles(SAMPLE_GOOGLE_FINANCE_HTML, dataset_id="18")

        self.assertEqual(
            [article["url"] for article in articles],
            [
                "https://example.com/a",
                "https://example.com/b",
                "https://example.com/c",
            ],
        )
        self.assertEqual(articles[0]["source"], "Reuters")
        self.assertEqual(articles[-1]["source"], "WSJ")

    def test_extract_articles_raises_without_any_article_payload(self):
        html = """AF_initDataCallback({key: 'ds:0', data:[["ignore"]]});"""
        with self.assertRaises(MarketDataError):
            _extract_google_finance_articles(html, dataset_id="18")


if __name__ == "__main__":
    unittest.main()
