import requests
from bs4 import BeautifulSoup

# =========================
# SEARCH WEB
# =========================
def web_search(query):

    try:

        url = f"https://duckduckgo.com/html/?q={query}"

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        r = requests.get(
            url,
            headers=headers,
            timeout=10
        )

        soup = BeautifulSoup(r.text, "html.parser")

        results = []

        for a in soup.select(".result__snippet")[:5]:

            text = a.get_text(strip=True)

            if text:
                results.append(text)

        return "\n".join(results[:5])

    except Exception as e:

        print("[SEARCH ERROR]", e)

        return None
