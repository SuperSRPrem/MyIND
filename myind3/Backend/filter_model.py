import os, joblib
MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
tfidf = joblib.load(os.path.join(MODEL_DIR, "tfidf.joblib"))
clf = joblib.load(os.path.join(MODEL_DIR, "filter_clf.joblib"))

def _get_text(item):
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        return (item.get("text") or "") + " " + (item.get("title") or "")
    return ""

def filter_articles(articles, threshold=0.5):
    texts = [_get_text(a) for a in articles]
    X_vec = tfidf.transform(texts)
    probs = clf.predict_proba(X_vec)[:,1]
    out = []
    for art, p in zip(articles, probs):
        if p >= threshold:
            art_copy = dict(art) if isinstance(art, dict) else {"text": art}
            art_copy["_relevance_score"] = float(p)
            out.append(art_copy)
    return out

def split_by_confidence(articles, low=0.4, high=0.8):
    texts = [_get_text(a) for a in articles]
    X_vec = tfidf.transform(texts)
    probs = clf.predict_proba(X_vec)[:,1]
    keep, uncertain, discard = [], [], []
    for art, p in zip(articles, probs):
        art_copy = dict(art) if isinstance(art, dict) else {"text": art}
        art_copy["_relevance_score"] = float(p)
        if p >= high:
            keep.append(art_copy)
        elif p <= low:
            discard.append(art_copy)
        else:
            uncertain.append(art_copy)
    return keep, uncertain, discard

