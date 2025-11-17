
# NewsPoster9000

> 🌑 Dark Mode Edition  
> Automated crypto news digests for Telegram  
> Clean signal, no noise

---

## 🖤 Overview

NewsPoster9000 is an automated crypto news engine that collects fresh headlines from top crypto media outlets, filters and compresses them, sends the batch to an LLM, and publishes a clean Russian digest directly to your Telegram channel.

It is designed for speed, clarity and style.  
It keeps only what matters and removes everything else.

---

## 🚀 Features

- RSS aggregation from major crypto sources  
- SQLite storage with deduplication  
- Time based news filtering  
- LLM powered summarization in Russian  
- Automatic anchor generation for inline links  
- Telegram posting with HTML formatting  
- Fully automated workflow  
- Zero sensitive data in repository  

---

## 🧩 Technology Stack

- Python 3.10+  
- feedparser  
- sqlite3  
- python-dotenv  
- requests  
- OpenAI API or compatible endpoint  
- Telegram Bot API  

---

## 📁 Project Structure

```
project/
├── data/
│   └── rss_items.sqlite3
├── rss_fetcher/
│   ├── config.py
│   ├── feeds.py
│   ├── fetch_rss.py
│   ├── filtering.py
│   ├── db.py
│   ├── gpt_batch.py
│   ├── llm_client.py
│   ├── telegram_client.py
│   └── run_digest.py
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## 🔧 Installation

```bash
git clone https://github.com/TechnoKotan/NewsPoster9000
cd NewsPoster9000
pip install -r requirements.txt
```

---

## 🔑 Environment Setup

```bash
cp .env.example .env
```

Edit `.env`:

```
OPENAI_API_KEY=your_openai_api_key_here
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=-100xxxxxxxxxx
```

---

## ⚙️ How It Works

1. RSS feeds are fetched and stored in SQLite  
2. Recent articles are selected  
3. LLM generates a structured digest in Russian  
4. Inline anchors are injected as HTML links  
5. Digest is posted to a Telegram channel  

---

## ▶️ Manual Run

```bash
python3 -m rss_fetcher.run_digest
```

---

## ⏱ Automation

```cron
0 */8 * * * cd /path/to/NewsPoster9000 && venv/bin/python -m rss_fetcher.run_digest
```

---

## 📈 Roadmap

- Weekly analytics  
- Breaking news mode  
- Market charts  
- Sentiment analysis  
- Multi language support  
- Long form explainers  

---

## 🤝 Contributing

Pull requests are welcome.  
For major changes open an issue first.

---

## 📄 License

MIT License  

> 🖤 Built for clarity in a noisy world.
