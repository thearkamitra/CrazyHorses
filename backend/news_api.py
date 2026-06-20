import os
import httpx
import datetime
from typing import List, Optional, Dict
from logger import get_logger

logger = get_logger("news_api")

NEWSAPI_URL = "https://newsapi.org/v2/everything"


def fetch_latest_headlines(since_datetime: Optional[datetime.datetime] = None, page_size: int = 20) -> List[Dict]:
    """Fetch recent headlines from EventRegistry (preferred) or NewsAPI as fallback.

    Returns a list of articles with keys: title, url, source, publishedAt, description
    """
    api_key = os.environ.get("NEWSAPI_KEY")
    custom_url = os.environ.get("NEWSAI_API_URL")

    query = ["markets", "finance", "economy", "corporate", "regulatory"]

    # Prefer EventRegistry if configured — POST to /article/getArticles (newsapi.ai)
    if custom_url and "eventregistry" in custom_url:
        url = custom_url.rstrip('/') + '/article/getArticles'
        body = {
            'apiKey': api_key,
            'keyword': query,
            'keywordOper': 'or',
            'lang': 'eng',
            'articlesCount': page_size,
            'articlesSortBy': 'date',
            'resultType': 'articles',
            'dataType': ['news'],
            'includeArticleSentiment': True,
        }
        if since_datetime:
            body['dateStart'] = since_datetime.date().isoformat()

        try:
            resp = httpx.post(url, json=body, timeout=20.0)
            resp.raise_for_status()
            data = resp.json()

            if data.get('error'):
                raise RuntimeError(f"EventRegistry error: {data.get('error')}")

            articles_node = data.get('articles') or {}
            articles = []
            if isinstance(articles_node, dict):
                articles = articles_node.get('results', [])
            elif isinstance(articles_node, list):
                articles = articles_node

            results = []
            for i, a in enumerate(articles):
                title = a.get('title') or ''
                url_field = a.get('url') or a.get('sourceUrl') or None
                source = None
                if isinstance(a.get('source'), dict):
                    source = a.get('source').get('title')
                else:
                    source = a.get('source') or a.get('sourceTitle')
                publishedAt = a.get('dateTimePub') or a.get('dateTime') or a.get('date')
                description = (a.get('body') or '')[:1000]

                results.append({
                    'title': title,
                    'url': url_field,
                    'source': source,
                    'publishedAt': publishedAt,
                    'description': description,
                    'id': str(a.get('uri') or f'news-{i}')
                })

            return results
        except Exception as e:
            logger.error(f"Failed to fetch EventRegistry headlines: {e}")

    # Fallback to NewsAPI.org style endpoint
    if not api_key:
        logger.info("NEWSAPI_KEY not configured — skipping NewsAPI fetch.")
        return []

    params = {
        "q": " OR ".join(query) if isinstance(query, list) else query,
        "pageSize": page_size,
        "sortBy": "publishedAt",
        "language": "en",
        "apiKey": api_key
    }

    if since_datetime:
        try:
            params["from"] = since_datetime.replace(microsecond=0).isoformat()
        except Exception:
            params["from"] = since_datetime.isoformat()

    try:
        resp = httpx.get(NEWSAPI_URL, params=params, timeout=20.0)
        resp.raise_for_status()
        data = resp.json()
        articles = data.get("articles", [])
        results = []
        for a in articles:
            results.append({
                "title": a.get("title", ""),
                "url": a.get("url"),
                "source": (a.get("source") or {}).get("name"),
                "publishedAt": a.get("publishedAt"),
                "description": a.get("description")
            })
        return results
    except Exception as e:
        logger.error(f"Failed to fetch NewsAPI headlines: {e}")
        return []
