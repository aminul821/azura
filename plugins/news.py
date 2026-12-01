import aiohttp
import feedparser
import time
from telethon import events
from config import NEWS_API_KEY
from deep_translator import GoogleTranslator

NEWS_API = "https://newsapi.org/v2/everything"
TOP_HEADLINES = "https://newsapi.org/v2/top-headlines"

CACHE = {}
USER_SELECTION_CACHE = {}
CACHE_TIME = 300
MAX_CHAR = 599

RSS_FEEDS = [
    "http://feeds.bbci.co.uk/news/rss.xml",
    "https://rss.cnn.com/rss/edition.rss",
    "https://feeds.reuters.com/reuters/topNews",
    "https://feeds.skynews.com/feeds/rss/home.xml"
]


# ===============================
# FETCH FROM API
# ===============================

async def fetch_from_api(topic=None):
    try:
        params = {
            "language": "en",
            "pageSize": 15,
            "apiKey": NEWS_API_KEY
        }

        if topic:
            url = NEWS_API
            params["q"] = topic
            params["sortBy"] = "publishedAt"
        else:
            url = TOP_HEADLINES

        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=10) as response:
                if response.status != 200:
                    return []
                data = await response.json()

        return data.get("articles", [])
    except:
        return []


# ===============================
# FETCH FROM RSS
# ===============================

def fetch_from_rss(topic=None):
    articles = []

    for feed_url in RSS_FEEDS:
        feed = feedparser.parse(feed_url)

        for entry in feed.entries[:5]:
            title = entry.get("title", "")
            link = entry.get("link", "")

            if not title or not link:
                continue

            if topic and topic.lower() not in title.lower():
                continue

            articles.append({
                "title": title,
                "description": "",
                "url": link
            })

            if len(articles) >= 15:
                return articles

    return articles


# ===============================
# MAIN FETCH LIST FUNCTION
# ===============================

async def get_news_list(topic=None):

    articles = await fetch_from_api(topic)

    if not articles:
        articles = fetch_from_rss(topic)

    if not articles:
        return []

    clean_articles = []
    seen = set()

    for art in articles:
        title = art.get("title", "").strip()
        if not title or title in seen:
            continue

        seen.add(title)

        clean_articles.append({
            "title": title,
            "description": art.get("description", ""),
            "url": art.get("url")
        })

        if len(clean_articles) >= 15:
            break

    return clean_articles


# ===============================
# COMMAND HANDLER
# ===============================

def setup(client):

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.news(?:\s+(.*))?$"))
    async def news_handler(event):

        args = event.pattern_match.group(1)

        # 🔥 If user selects number
        if args and args.isdigit():
            index = int(args) - 1
            user_id = event.sender_id

            if user_id not in USER_SELECTION_CACHE:
                await event.reply("No recent news list found. Use `.news` first.")
                return

            articles = USER_SELECTION_CACHE[user_id]

            if index < 0 or index >= len(articles):
                await event.reply("Invalid selection number.")
                return

            article = articles[index]

            summary = article["title"] + ". "
            if article["description"]:
                summary += article["description"]

            final = f"📰 {article['title']}\n\n{summary}\n\n🔗 {article['url']}"

            # 599 strict limit
            if len(final) > MAX_CHAR:
                final = final[:MAX_CHAR - 3] + "..."

            await event.reply(final)
            return

        # 🔥 Otherwise show list
        topic = args if args else None

        msg = await event.reply("📰 Fetching news list...")

        articles = await get_news_list(topic)

        if not articles:
            await msg.edit("No news found.")
            return

        USER_SELECTION_CACHE[event.sender_id] = articles

        text = "📰 Select a news by number:\n\n"

        for i, art in enumerate(articles, start=1):
            text += f"{i}. {art['title']}\n"

        text += "\nReply with `.news number` (example: `.news 3`)"

        await msg.edit(text)
