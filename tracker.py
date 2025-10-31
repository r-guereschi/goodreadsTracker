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


def configurar_interface():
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


def configurar_selenium():
    chrome_options = Options()
    chrome_options.add_experimental_option("detach", True)
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=chrome_options)


def gerar_nome_arquivo_seguro(title):
    safe_title = re.sub(r"[\\/*?\"<>|]", "", title)
    return safe_title.replace(" ", "_").lower()


def extrair_dados_pagina(driver):
    soup = BeautifulSoup(driver.page_source, "html.parser")
    title_tag = soup.find("a", class_="bookTitle")
    author_tag = soup.find("span", itemprop="name")
    title = title_tag.get_text(strip=True) if title_tag else "Livro"
    author = author_tag.get_text(strip=True) if author_tag else "Autor desconhecido"
    timeline = soup.find("div", class_="readingTimeline")
    if not timeline:
        raise Exception("Nenhuma linha do tempo encontrada.")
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
        raise Exception("Nenhum progresso encontrado.")
    df = pd.DataFrame(data, columns=["date", "page", "percent"])
    df = df.sort_values("date").reset_index(drop=True)
    return df, title, author


def gerar_grafico(df, title, author):
    total_pages = round(df["page"].iloc[-1] / (df["percent"].iloc[-1] / 100))
    df["percent"] = (df["page"] / total_pages) * 100
    days = (df["date"].iloc[-1] - df["date"].iloc[0]).days or 1
    rate = (df["page"].iloc[-1] - df["page"].iloc[0]) / days
    remaining_pages = total_pages - df["page"].iloc[-1]
    finish_date = df["date"].iloc[-1] + timedelta(days=remaining_pages / rate)
    future_dates = pd.date_range(df["date"].iloc[-1], finish_date, periods=5)
    future_days = (future_dates - df["date"].iloc[-1]).days
    future_pages = df["page"].iloc[-1] + rate * future_days
    for _ in tqdm(range(100), desc="Gerando gráfico", ncols=70):
        plt.pause(0.01)
    plt.figure(figsize=(10, 6))
    plt.plot(df["date"], df["page"], "o-", label="Progresso Real", color="gold")
    plt.plot(future_dates, future_pages, "--", color="orange", label="Projeção")
    plt.axvline(
        finish_date,
        color="red",
        linestyle=":",
        label=f"Previsão: {finish_date.strftime('%d %b %Y')}",
    )
    plt.title(f"{title} – {author}", fontsize=14, weight="bold")
    plt.xlabel("Data")
    plt.ylabel("Página Lida")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.legend()
    plt.tight_layout()
    if not os.path.exists("data"):
        os.makedirs("data")
    filename = f"data/{gerar_nome_arquivo_seguro(title)}.png"
    plt.savefig(filename, dpi=300)
    plt.show()
    print_success(f"{author} – {title}")
    print_info(f"Total estimado de páginas: {total_pages}")
    print_info(f"Ritmo médio: {rate:.2f} páginas/dia")
    print_info(f"Previsão de término: {finish_date.strftime('%d de %B de %Y')}")
    print_success(f"Gráfico salvo em: {filename}")
    print_divider()


def iniciar_processo():
    configurar_interface()
    print_header("GOODREADS TRACKER")
    print_info("Cole o link de review e pressione ENTER")
    print_info("Digite 'sair' para encerrar")
    print_divider()
    driver = configurar_selenium()
    driver.set_window_size(350, 800)
    contador = 1
    while True:
        link = input(Fore.CYAN + f"🔗 Link #{contador}: ").strip()
        if link.lower() == "sair":
            print_header("👋 Encerrando o programa")
            break
        if not link:
            print_error("Nenhum link informado.")
            continue
        try:
            driver.get(link)
            input(
                Fore.YELLOW
                + "⏳ Quando a página terminar de carregar e você estiver logado, pressione [ENTER]..."
            )
            print_info("Extraindo dados...")
            df, title, author = extrair_dados_pagina(driver)
            gerar_grafico(df, title, author)
            contador += 1
        except Exception as e:
            print_error(str(e))
            print_divider()


if __name__ == "__main__":
    iniciar_processo()
