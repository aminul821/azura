import requests
from bs4 import BeautifulSoup

def search_web(query):

    urls = [
        f"https://www.google.com/search?q={query}",
        f"https://duckduckgo.com/html/?q={query}"
    ]

    results = []

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    for url in urls:
        try:
            r = requests.get(url, headers=headers, timeout=5)
            soup = BeautifulSoup(r.text, "html.parser")

            for p in soup.find_all("p"):
                text = p.get_text()
                if len(text) > 50:
                    results.append(text)

                if len(results) >= 5:
                    return results

        except:
            continue

    return results
