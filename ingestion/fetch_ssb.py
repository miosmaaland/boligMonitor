from io import StringIO
import logging

import pandas as pd
import requests

logger = logging.getLogger(__name__)

TABLE_ID = "07221"

SSB_DATA_URL = (
    f"https://data.ssb.no/api/pxwebapi/v2/"
    f"tables/{TABLE_ID}/data"
)

REQUEST_TIMEOUT_SECONDS = 30


def fetch_house_prices() -> pd.DataFrame:
    """
    Henter boligprisdata fra SSB som CSV.

    API-spørringen henter:
    - alle regioner
    - alle boligtyper
    - alle innholdsvariabler
    - perioder fra 2015K1 og fremover

    Avhengig av den aktuelle metadataen i tabellen kan
    variabelnavnene måtte justeres.
    """

    params = {
        "lang": "no",
        "valueCodes[Region]": "*",
        "valueCodes[Boligtype]": "*",
        "valueCodes[ContentsCode]": "*",
        "valueCodes[Tid]": "from(2015K1)",
        "stub": "Tid,Region,Boligtype,ContentsCode",
        "outputFormat": "csv",
        "outputFormatParams": (
            "SeparatorSemicolon,"
            "UseCodesAndTexts"
        ),
    }

    logger.info("Henter boligprisdata fra SSB")

    response = requests.get(
        SSB_DATA_URL,
        params=params,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()

    raw = pd.read_csv(
        StringIO(response.text),
        sep=";",
    )

    logger.info(
        "Mottok %s rader og kolonnene %s",
        len(raw),
        list(raw.columns),
    )

    return normalize_house_prices(raw)


def normalize_house_prices(raw: pd.DataFrame) -> pd.DataFrame:
    """
    Gjør SSB-resultatet om til kolonnene databasen forventer.

    SSBs eksakte kolonnenavn kan variere med valgt outputformat.
    Derfor forsøker vi å finne dem basert på navn.
    """

    df = raw.copy()
    df.columns = [
        str(column).strip()
        for column in df.columns
    ]

    period_column = find_column(
        df,
        candidates=["Tid", "Kvartal", "år"],
    )

    region_column = find_column(
        df,
        candidates=["Region"],
    )

    housing_type_column = find_column(
        df,
        candidates=["Boligtype"],
    )

    value_column = find_value_column(
        df,
        excluded={
            period_column,
            region_column,
            housing_type_column,
            "ContentsCode",
        },
    )

    result = df[
        [
            period_column,
            region_column,
            housing_type_column,
            value_column,
        ]
    ].rename(
        columns={
            period_column: "period",
            region_column: "region",
            housing_type_column: "housing_type",
            value_column: "price_index",
        }
    )

    result["period"] = result["period"].astype(str).str.strip()
    result["region"] = result["region"].astype(str).str.strip()
    result["housing_type"] = (
        result["housing_type"].astype(str).str.strip()
    )

    result["price_index"] = pd.to_numeric(
        result["price_index"],
        errors="coerce",
    )

    result = result.dropna(
        subset=[
            "period",
            "region",
            "housing_type",
            "price_index",
        ]
    )

    result = result.drop_duplicates(
        subset=[
            "period",
            "region",
            "housing_type",
        ],
        keep="last",
    )

    return result.reset_index(drop=True)


def find_column(
    df: pd.DataFrame,
    candidates: list[str],
) -> str:
    for column in df.columns:
        lowercase_column = column.lower()

        if any(
            candidate.lower() in lowercase_column
            for candidate in candidates
        ):
            return column

    raise ValueError(
        f"Fant ingen kolonne som matcher {candidates}. "
        f"Tilgjengelige kolonner: {list(df.columns)}"
    )


def find_value_column(
    df: pd.DataFrame,
    excluded: set[str],
) -> str:
    remaining = [
        column
        for column in df.columns
        if column not in excluded
    ]

    numeric_candidates: list[str] = []

    for column in remaining:
        converted = pd.to_numeric(
            df[column],
            errors="coerce",
        )

        if converted.notna().any():
            numeric_candidates.append(column)

    if len(numeric_candidates) != 1:
        raise ValueError(
            "Kunne ikke identifisere målekolonnen entydig. "
            f"Kandidater: {numeric_candidates}. "
            f"Alle kolonner: {list(df.columns)}"
        )

    return numeric_candidates[0]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    house_prices = fetch_house_prices()

    print(house_prices.head())
    print(house_prices.dtypes)
    print(f"Antall rader: {len(house_prices)}")