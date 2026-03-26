from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

DATA_FILE = Path(__file__).with_name("dati.csv")
INCOME = "Ien\u0101kums"
EXPENSE = "Izdevums"
VALID_TYPES = {INCOME, EXPENSE}


def ieladet_datus() -> list[dict]:
    if not DATA_FILE.exists():
        return []

    ieraksti = []
    with DATA_FILE.open("r", newline="", encoding="utf-8") as fails:
        reader = csv.DictReader(fails)
        for row in reader:
            try:
                tips = row["tips"]
                summa = float(row["summa"])
                apraksts = row["apraksts"].strip()
                datums = row["datums"]
            except (KeyError, TypeError, ValueError):
                continue

            if tips not in VALID_TYPES:
                continue

            ieraksti.append(
                {
                    "tips": tips,
                    "summa": summa,
                    "apraksts": apraksts,
                    "datums": datums,
                }
            )

    ieraksti.sort(key=lambda ieraksts: ieraksts["datums"], reverse=True)
    return ieraksti


def saglabat_datus(ieraksti: list[dict]) -> None:
    with DATA_FILE.open("w", newline="", encoding="utf-8") as fails:
        writer = csv.DictWriter(fails, fieldnames=["tips", "summa", "apraksts", "datums"])
        writer.writeheader()
        writer.writerows(ieraksti)


dati = ieladet_datus()


@app.template_filter("currency")
def currency(value: float) -> str:
    return f"{value:.2f} \u20ac"


@app.route("/")
def index():
    ienakumi = sum(ieraksts["summa"] for ieraksts in dati if ieraksts["tips"] == INCOME)
    izdevumi = sum(ieraksts["summa"] for ieraksts in dati if ieraksts["tips"] == EXPENSE)
    bilance = ienakumi - izdevumi
    return render_template(
        "index.html",
        dati=dati,
        ienakumi=ienakumi,
        izdevumi=izdevumi,
        bilance=bilance,
        today=datetime.now().strftime("%Y-%m-%d"),
        income_type=INCOME,
        expense_type=EXPENSE,
    )


@app.route("/pievienot", methods=["POST"])
def pievienot():
    tips = request.form.get("tips", "").strip()
    apraksts = request.form.get("apraksts", "").strip()
    summa_raw = request.form.get("summa", "").replace(",", ".").strip()
    datums = request.form.get("datums", "").strip()

    try:
        summa = float(summa_raw)
        datetime.strptime(datums, "%Y-%m-%d")
    except ValueError:
        return redirect(url_for("index"))

    if tips not in VALID_TYPES or not apraksts or summa <= 0:
        return redirect(url_for("index"))

    dati.append(
        {
            "tips": tips,
            "summa": summa,
            "apraksts": apraksts,
            "datums": datums,
        }
    )
    dati.sort(key=lambda ieraksts: ieraksts["datums"], reverse=True)
    saglabat_datus(dati)
    return redirect(url_for("index"))


@app.route("/dzest/<int:ieraksta_indekss>", methods=["POST"])
def dzest(ieraksta_indekss: int):
    if 0 <= ieraksta_indekss < len(dati):
        dati.pop(ieraksta_indekss)
        saglabat_datus(dati)
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
