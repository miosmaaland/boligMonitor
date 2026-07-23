import logging

import pandas as pd
from sqlalchemy import text

from ingestion.database import get_engine
from ingestion.fetch_interest_rates import (
    fetch_interest_rates,
)
from ingestion.fetch_ssb import fetch_house_prices

logger = logging.getLogger(__name__)


HOUSE_PRICE_UPSERT = text(
    """
    INSERT INTO raw_house_prices (
        period,
        region,
        housing_type,
        price_index
    )
    VALUES (
        :period,
        :region,
        :housing_type,
        :price_index
    )
    ON CONFLICT (
        period,
        region,
        housing_type
    )
    DO UPDATE SET
        price_index = EXCLUDED.price_index,
        loaded_at = CURRENT_TIMESTAMP
    """
)


INTEREST_RATE_UPSERT = text(
    """
    INSERT INTO raw_interest_rates (
        rate_date,
        policy_rate
    )
    VALUES (
        :rate_date,
        :policy_rate
    )
    ON CONFLICT (rate_date)
    DO UPDATE SET
        policy_rate = EXCLUDED.policy_rate,
        loaded_at = CURRENT_TIMESTAMP
    """
)


def load_house_prices(df: pd.DataFrame) -> int:
    records = df.to_dict(orient="records")

    if not records:
        logger.warning("Ingen boligprisdata å laste")
        return 0

    engine = get_engine()

    with engine.begin() as connection:
        connection.execute(
            HOUSE_PRICE_UPSERT,
            records,
        )

    logger.info(
        "Lastet %s boligprisrader",
        len(records),
    )

    return len(records)


def load_interest_rates(df: pd.DataFrame) -> int:
    records = df.to_dict(orient="records")

    if not records:
        logger.warning("Ingen rentedata å laste")
        return 0

    engine = get_engine()

    with engine.begin() as connection:
        connection.execute(
            INTEREST_RATE_UPSERT,
            records,
        )

    logger.info(
        "Lastet %s renterader",
        len(records),
    )

    return len(records)


def run_pipeline() -> None:
    logger.info("Starter datapipeline")

    house_prices = fetch_house_prices()
    interest_rates = fetch_interest_rates()

    house_price_count = load_house_prices(
        house_prices
    )
    interest_rate_count = load_interest_rates(
        interest_rates
    )

    logger.info(
        "Pipeline ferdig: %s boligprisrader, "
        "%s renterader",
        house_price_count,
        interest_rate_count,
    )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        ),
    )

    try:
        run_pipeline()
    except Exception:
        logger.exception("Pipelinen feilet")
        raise