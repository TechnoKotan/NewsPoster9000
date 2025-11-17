<p align="center">
  <img src="https://github.com/yourname/tito_autoposter/assets/logo.png" alt="Tito Autoposter" width="140">
</p>

<h1 align="center">Tito Autoposter</h1>

<p align="center">
  Automated crypto news digests for Telegram  
  <br>
  Clean signal, no noise  
</p>

---

## ✨ Overview

Tito Autoposter is an automatic crypto news engine that collects fresh headlines from top media outlets, filters and compresses them, asks an LLM to create a polished Russian digest, transforms key phrases into inline links, and publishes everything directly into your Telegram channel.

It is built for speed, clarity and style.  
It keeps only what matters and removes the rest.

---

## 🚀 Features

- RSS aggregation from major crypto sources  
- SQLite storage with deduplication  
- Time based news filtering  
- LLM powered summarization in Russian  
- Automatic inline link injection with anchors  
- Telegram posting with HTML formatting  
- Fully automated operation (cron friendly)  
- Zero sensitive data in repository  

---

## 🧩 Stack

- Python 3.10+  
- feedparser  
- sqlite3  
- python-dotenv  
- requests  
- OpenAI API (or any compatible LLM endpoint)  
- Telegram Bot API  

---

## 📁 Project Structure

project/
├── data/
│ └── rss_items.sqlite3 # auto generated, ignored by git
├── rss_fetcher/
│ ├── config.py # base config
│ ├── feeds.py # RSS feed list
│ ├── fetch_rss.py # RSS ingestion
│ ├── filtering.py # selection and thresholds
│ ├── db.py # SQLite helpers
│ ├── gpt_batch.py # payload builder
│ ├── llm_client.py # LLM communication
│ ├── telegram_client.py # Telegram posting
│ └── run_digest.py # full digest pipeline
├── requirements.txt
├── .env.example
└── .gitignore

yaml
Copy code

---

## 🔧 Installation

Clone the repository:

```bash
git clone https://github.com/yourname/tito_autoposter
cd tito_autoposter
Install dependencies:

bash
Copy code
pip install -r requirements.txt
🔑 Environment Setup
Copy config template:

bash
Copy code
cp .env.example .env
Fill it with your tokens:

env
Copy code
OPENAI_API_KEY=your_api_key
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=-100xxxxxxxxxx
Your .env is ignored by git.

⚙️ How It Works
1. RSS Fetching
The script reads multiple crypto RSS feeds and stores fresh entries in SQLite.

2. Filtering
Only recent, relevant headlines are selected for the next stage.

3. LLM Digest Generation
The LLM receives a structured JSON payload:

produces a clean digest in Russian

highlights 3 to 4 key events

generates anchor phrases for inline links

4. Inline Links
Anchors inside the text become clickable HTML links.
The final message stays clean and readable.

5. Telegram Posting
The digest is sent to your Telegram channel using HTML formatting.

▶️ Manual Run
bash
Copy code
python3 -m rss_fetcher.run_digest
⏱ Automation
Add to cron:

cron
Copy code
0 */8 * * * cd /path/to/tito_autoposter && venv/bin/python -m rss_fetcher.run_digest
Runs three digests per day with zero maintenance.

📈 Roadmap
Weekly analytics posts

Breaking news triggers

Visual charts (BTC dominance, ETF flows, liquidations)

Professional multi language mode

Automatic sentiment analysis

AI powered long form explainers

🤝 Contributing
Pull requests are welcome.
For major changes, please open an issue first to discuss what you want to modify.

📄 License
MIT License

<p align="center"> <sub>Built with precision, clarity and no noise.</sub> </p> ```