from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from colorama import Fore, Style, init
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime, timedelta
import re
import os
from tqdm import tqdm

init(autoreset=True)


def print_header(text):
    print(Fore.CYAN + Style.BRIGHT + "━" * 60)
    print(Fore.WHITE + Style.BRIGHT + text.center(60))
    print(Fore.CYAN + Style.BRIGHT + "━" * 60)


def print_success(text):
    print(Fore.GREEN + "✅ " + text)


def print_error(text):
    print(Fore.RED + "❌ " + text)


def print_info(text):
    print(Fore.YELLOW + "ℹ️  " + text)


def print_divider():
    print(Fore.CYAN + "─" * 60)


def configure_interface():
    plt.rcParams.update(
        {
            "axes.facecolor": "#121212",
            "figure.facecolor": "#121212",
            "axes.labelcolor": "white",
            "text.color": "white",
            "xtick.color": "white",
            "ytick.color": "white",
            "grid.color": "#444",
        }
    )


def configure_selenium():
    chrome_options = Options()
    chrome_options.add_experimental_option("detach", True)
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=chrome_options)


def generate_safe_filename(title):
    safe_title = re.sub(r"[\\/*?\"<>|]", "", title)
    return safe_title.replace(" ", "_").lower()


def extract_page_data(driver):
    soup = BeautifulSoup(driver.page_source, "html.parser")
    title_tag = soup.find("a", class_="bookTitle")
    author_tag = soup.find("span", itemprop="name")
    title = title_tag.get_text(strip=True) if title_tag else "Book"
    author = author_tag.get_text(strip=True) if author_tag else "Unknown Author"
    timeline = soup.find("div", class_="readingTimeline")
    if not timeline:
        raise Exception("No timeline found.")
    rows = timeline.find_all("div", class_="readingTimeline__row")
    data = []
    for row in rows:
        text_block = row.find("div", class_="readingTimeline__text")
        if not text_block:
            continue
        text = text_block.get_text(" ", strip=True)
        date_match = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})", text)
        if not date_match:
            continue
        date = datetime.strptime(date_match.group(1), "%B %d, %Y")
        page_match = re.search(r"page\s*(\d+)", text)
        percent_match = re.search(r"(\d+(?:\.\d+)?)%", text)
        if page_match and percent_match:
            page = int(page_match.group(1))
            percent = float(percent_match.group(1))
            data.append((date, page, percent))
    if not data:
        raise Exception("No progress found.")
    df = pd.DataFrame(data, columns=["date", "page", "percent"])
    df = df.sort_values("date").reset_index(drop=True)
    return df, title, author


def generate_chart(df, title, author):
    total_pages = round(df["page"].iloc[-1] / (df["percent"].iloc[-1] / 100))
    df["percent"] = (df["page"] / total_pages) * 100
    days = (df["date"].iloc[-1] - df["date"].iloc[0]).days or 1
    rate = (df["page"].iloc[-1] - df["page"].iloc[0]) / days
    remaining_pages = total_pages - df["page"].iloc[-1]
    finish_date = df["date"].iloc[-1] + timedelta(days=remaining_pages / rate)

    df["pages_read_since_last"] = df["page"].diff().fillna(df["page"].iloc[0])
    df["days_since_last"] = df["date"].diff().dt.days.fillna(0)
    df["pace_per_session"] = df["pages_read_since_last"] / df[
        "days_since_last"
    ].replace(0, 1)

    max_burst_read = df["pages_read_since_last"].max()
    max_days_gap = df["days_since_last"].max()

    valid_sessions = df[df["pages_read_since_last"] > 0]["pace_per_session"]
    mean_session_pace = valid_sessions.mean() if not valid_sessions.empty else 0.0

    future_dates = pd.date_range(df["date"].iloc[-1], finish_date, periods=5)
    future_days = (future_dates - df["date"].iloc[-1]).days
    future_pages = df["page"].iloc[-1] + rate * future_days
    for _ in tqdm(range(100), desc="Generating chart", ncols=70):
        plt.pause(0.01)
    plt.figure(figsize=(10, 6))
    plt.plot(df["date"], df["page"], "o-", label="Actual Progress", color="gold")
    plt.plot(future_dates, future_pages, "--", color="orange", label="Projection")
    plt.axvline(
        finish_date,
        color="red",
        linestyle=":",
        label=f"Estimated finish: {finish_date.strftime('%d %b %Y')}",
    )
    plt.title(f"{title} – {author}", fontsize=14, weight="bold")
    plt.xlabel("Date")
    plt.ylabel("Page")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.legend()
    plt.tight_layout()
    if not os.path.exists("data"):
        os.makedirs("data")
    filename = f"data/{generate_safe_filename(title)}.png"
    plt.savefig(filename, dpi=300)
    plt.show()

    print_success(f"{author} – {title}")
    print_info(f"Estimated total pages: {total_pages}")
    print_info(f"Average overall pace: {rate:.2f} pages/day")
    print_info(f"Estimated finish date: {finish_date.strftime('%d %B %Y')}")

    print_divider()
    print_info("📊 Habit Detailed Analysis:")
    print_info(f"Largest reading burst: {max_burst_read:.0f} pages in a single update")
    print_info(f"Longest gap without reading: {max_days_gap:.0f} days")
    print_info(
        f"Average pace per reading session: {mean_session_pace:.2f} pages/session"
    )

    print_success(f"Chart saved to: {filename}")
    print_divider()


def start_process():
    configure_interface()
    print_header("GOODREADS TRACKER")
    print_info("Paste the review link and press ENTER")
    print_info("Type 'exit' to quit")
    print_divider()
    driver = configure_selenium()
    driver.set_window_size(350, 800)
    counter = 1
    while True:
        link = input(Fore.CYAN + f"🔗 Link #{counter}: ").strip()
        if link.lower() == "exit":
            print_header("👋 Exiting program")
            break
        if not link:
            print_error("No link provided.")
            continue
        try:
            driver.get(link)
            input(
                Fore.YELLOW
                + "⏳ When the page finishes loading and you are logged in, press [ENTER]..."
            )
            print_info("Extracting data...")
            df, title, author = extract_page_data(driver)
            generate_chart(df, title, author)
            counter += 1
        except Exception as e:
            print_error(str(e))
            print_divider()


if __name__ == "__main__":
    start_process()
