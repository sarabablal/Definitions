# Definitions

A simple tool that helps students find French definitions for any word.

Type a word, and the tool looks it up in 10 free French dictionaries, keeps the best definition, and tells you where it came from. All definitions are French → French.

As well, happy to help my classmates in their work by that ;)

## Why I made this

This started as a project for my French class. Our teacher asked us to make a French dictionary this semester, and I was too lazy to search for every word by hand. Every dictionary also gives something a little different, and opening them one by one takes time.

So I used what I learned in the IBM course *Python for Data Science and AI* (which I took last vacation) to build a tool that checks several dictionaries for me and picks the most complete answer.

## What it does

- Searches 10 free French dictionaries for each word
- Keeps the source with the most definitions (random choice if there is a tie)
- Shows the source name and the link, so you can check it yourself
- Works with one word or a whole list
- Saves results to **CSV** (opens in Excel) and **JSON**
- Has two ways to use it: a terminal version and a small **Streamlit** web app

## Dictionaries used

Larousse, Le Robert, CNRTL (TLFi), Wiktionnaire, Reverso, Linternaute, Le Dictionnaire, Littré, Usito, FranceTerme.

Only free sources, no paid ones.

## Installation

You need Python 3. On Linux (Ubuntu), `pip` won't install packages system-wide, so I use a virtual environment:

```bash
git clone https://github.com/sarabablal/<repo-name>.git
cd <repo-name>

python3 -m venv venv
source venv/bin/activate

pip install streamlit requests beautifulsoup4
```

Replace `<repo-name>` with the name of this repository.

## How to use it

### Option 1: Streamlit app

```bash
streamlit run app.py
```

It opens in your browser. Type your words (separated by commas or one per line), click **Chercher**, and download the results as CSV or JSON if you want.

### Option 2: Terminal

```bash
python definitions.py
```

Type your words separated by commas, press Enter on an empty line to start. Results are printed and saved as `definitions.json` and `definitions.csv`.

## Files

| File | What it is |
|------|-----------|
| `definitions.py` | The main script: one scraper per dictionary, scoring, saving |
| `app.py` | The Streamlit interface (uses `definitions.py`) |

## Good to know

- It takes around 15 seconds per word, because I wait 1.5 seconds between each request to be polite to the websites.
- This tool reads the public pages of the dictionaries. If a website changes its design, its scraper can stop working. In that case, update the CSS selector in that dictionary's function.
- Some sites (like Reverso) can block scripts, so they may return nothing.
- It's meant for personal and study use. Please respect each dictionary's terms of use.

## Built with

Python, Requests, BeautifulSoup, Streamlit.

## Credits

I wrote the main script with the Python I learned in the IBM course *Python for Data Science and AI*. I used Claude (by Anthropic) to help with the project organization, the Streamlit interface, and adding more dictionaries.

## Try it here
https://definitions.streamlit.app/

---

Made by **Sara Bablal**, energy engineering student. 
GitHub: [sarabablal](https://github.com/sarabablal)
LinkedIn : [Sara Bablal](https://www.linkedin.com/in/sara-bablal-b919a4426/)
