from filter_model import filter_articles, split_by_confidence

raw_articles = scrape_news()  # your existing return: list of dicts with 'title'/'text'
clean_articles = filter_articles(raw_articles, threshold=0.7)
keep, uncertain, discard = split_by_confidence(raw_articles, low=0.4, high=0.8)

