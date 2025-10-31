from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime, timedelta
import re


def configurar_selenium():
    chrome_options = Options()
    chrome_options.add_experimental_option("detach", True)
    chrome_options.add_argument("--start-maximized")
    # Optional: to speed up load
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=chrome_options)


def extrair_dados_pagina(driver):
    soup = BeautifulSoup(driver.page_source, "html.parser")
    timeline = soup.find("div", class_="readingTimeline")
    if not timeline:
        raise Exception("Não foi possível encontrar a linha do tempo de leitura.")

    rows = timeline.find_all("div", class_="readingTimeline__row")
    data = []

    for row in rows:
        text_block = row.find("div", class_="readingTimeline__text")
        if not text_block:
            continue

        text = text_block.get_text(" ", strip=True)

        # Data
        date_match = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})", text)
        if not date_match:
            continue
        date = datetime.strptime(date_match.group(1), "%B %d, %Y")

        # Página e porcentagem
        page_match = re.search(r"page\s*(\d+)", text)
        percent_match = re.search(r"(\d+(?:\.\d+)?)%", text)

        if page_match and percent_match:
            page = int(page_match.group(1))
            percent = float(percent_match.group(1))
            data.append((date, page, percent))

    if not data:
        raise Exception("Nenhum dado de progresso encontrado.")

    df = pd.DataFrame(data, columns=["date", "page", "percent"])
    df = df.sort_values("date").reset_index(drop=True)
    return df


def gerar_grafico(df):
    """Gera gráfico de progresso e previsão de término."""
    total_pages = round(df["page"].iloc[-1] / (df["percent"].iloc[-1] / 100))
    df["percent"] = (df["page"] / total_pages) * 100

    # Taxa de leitura
    days = (df["date"].iloc[-1] - df["date"].iloc[0]).days or 1
    rate = (df["page"].iloc[-1] - df["page"].iloc[0]) / days
    remaining_pages = total_pages - df["page"].iloc[-1]
    finish_date = df["date"].iloc[-1] + timedelta(days=remaining_pages / rate)

    # Projeção
    future_dates = pd.date_range(df["date"].iloc[-1], finish_date, periods=5)
    future_days = (future_dates - df["date"].iloc[-1]).days
    future_pages = df["page"].iloc[-1] + rate * future_days

    # Plot
    plt.figure(figsize=(10, 6))
    plt.plot(df["date"], df["page"], "o-", label="Progresso Real", color="gold")
    plt.plot(future_dates, future_pages, "--", color="orange", label="Projeção")
    plt.axvline(
        finish_date,
        color="red",
        linestyle=":",
        label=f"Previsão: {finish_date.strftime('%d %b %Y')}",
    )
    plt.title("Progresso de Leitura (Goodreads)", fontsize=14, weight="bold")
    plt.xlabel("Data")
    plt.ylabel("Página Lida")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.legend()
    plt.tight_layout()
    plt.savefig("reading_progress.png", dpi=300)
    plt.show()

    print("\n📘 Total estimado de páginas:", total_pages)
    print(f"⏱ Ritmo médio: {rate:.2f} páginas/dia")
    print("🎯 Previsão de término:", finish_date.strftime("%d de %B de %Y"))
    print("📊 Gráfico salvo como: reading_progress.png\n")


def iniciar_processo():
    """Fluxo principal: pede o link, abre o Chrome e gera o gráfico."""
    link = input("Cole o link do review do Goodreads: ").strip()
    if not link:
        print("❌ Nenhum link informado. Encerrando.")
        return

    print("🔄 Iniciando o navegador...")
    driver = configurar_selenium()
    driver.set_window_size(350, 800)
    driver.get(link)

    input(
        "⏳ Quando a página terminar de carregar (e o Goodreads estiver logado se necessário), pressione [ENTER] para continuar... "
    )

    print("📄 Extraindo dados da linha do tempo...")
    df = extrair_dados_pagina(driver)
    gerar_grafico(df)

    print("✅ Processo concluído!")


if __name__ == "__main__":
    iniciar_processo()
