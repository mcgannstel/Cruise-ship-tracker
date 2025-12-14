# db.py
import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

from sqlalchemy import text

def upsert_ship(ship: dict) -> None:
    """
    Upsert CruiseLine, get CruiseLineID,
    then upsert CruiseShip using that ID.
    """

    upsert_cruiseline_sql = text("""
        INSERT INTO CruiseLine (CruiseLineName, CruiseLineURL)
        VALUES (:name, :url)
        ON CONFLICT (CruiseLineName)
        DO UPDATE SET CruiseLineURL = EXCLUDED.CruiseLineURL
        RETURNING CruiseLineID;
    """)

    upsert_ship_sql = text("""
        INSERT INTO CruiseShip (
            ShipName,
            YearBuilt,
            MinPassengers,
            MaxPassengers,
            CruiseLineID,
            ShipNameURL
        )
        VALUES (
            :ship_name,
            :year_built,
            :min_passengers,
            :max_passengers,
            :cruiseline_id,
            :ship_url
        )
        ON CONFLICT (ShipNameURL)
        DO UPDATE SET
            ShipName      = EXCLUDED.ShipName,
            YearBuilt     = EXCLUDED.YearBuilt,
            MinPassengers = EXCLUDED.MinPassengers,
            MaxPassengers = EXCLUDED.MaxPassengers,
            CruiseLineID  = EXCLUDED.CruiseLineID;
    """)

    with engine.begin() as conn:
        # 1️⃣ Upsert cruise line & get ID
        result = conn.execute(
            upsert_cruiseline_sql,
            {
                "name": ship.get("cruise_line"),
                "url": ship.get("cruise_line_url"),
            }
        )

        cruiseline_id = result.scalar_one()

        # 2️⃣ Upsert ship using CruiseLineID
        conn.execute(
            upsert_ship_sql,
            {
                "ship_name": ship.get("name"),
                "year_built": ship.get("year_built"),
                "min_passengers": ship.get("passengers_min"),
                "max_passengers": ship.get("passengers_max"),
                "cruiseline_id": cruiseline_id,
                "ship_url": ship.get("ship_url"),
            }
        )


def get_all_ships(limit: int = 50):
    """
    Simple helper to fetch ships for display.
    """
    stmt = text(
        """
        select * from cruiseship c join cruiseline cl on cl.cruiselineid = c.cruiselineid

        """
    )
    with engine.begin() as conn:
        rows = conn.execute(stmt, {"limit": limit}).mappings().all()
    return list(rows)

from sqlalchemy import text

def upsert_schedule_row(row):
    with engine.begin() as conn:
        # 1) Get or create ship
        ship_id = conn.execute(
            text("""
                INSERT INTO CruiseShip (ShipName)
                VALUES (:name)
                ON CONFLICT (ShipName)
                DO UPDATE SET ShipName = EXCLUDED.ShipName
                RETURNING CruiseShipID;
            """),
            {"name": row["vessel_name"]}
        ).scalar_one()

        # 2) Insert schedule
        conn.execute(
            text("""
                INSERT INTO CruiseSchedule (
                    CruiseShipID, Berth, ArrivalDateTime, DepartureDateTime, PaxMax
                )
                VALUES (
                    :ship_id, :berth, :arrival, :departure, :pax
                )
                ON CONFLICT (CruiseShipID, ArrivalDateTime, Berth)
                DO UPDATE SET
                    DepartureDateTime = EXCLUDED.DepartureDateTime,
                    PaxMax = EXCLUDED.PaxMax;
            """),
            {
                "ship_id": ship_id,
                "berth": row["berth"],
                "arrival": row["arrival_dt"],
                "departure": row["departure_dt"],
                "pax": row["pax_max"],
            }
        )



def get_upcoming_schedule(limit: int = 20):
    stmt = text("""
    SELECT
        cs.ShipName,
        sch.Berth,
        sch.ArrivalDateTime,
        sch.DepartureDateTime,
        sch.PaxMax
    FROM CruiseSchedule sch
    JOIN CruiseShip cs ON cs.CruiseShipID = sch.CruiseShipID
    WHERE
        sch.DepartureDateTime >= (NOW() AT TIME ZONE 'Pacific/Auckland')
    ORDER BY sch.ArrivalDateTime ASC
    LIMIT :limit;
""")


    with engine.begin() as conn:
        return list(conn.execute(stmt, {"limit": limit}).mappings().all())

def get_next_7_days_counts():
    stmt = text("""
        SELECT
            DATE(ArrivalDateTime) AS arrival_date,
            COUNT(*) AS ship_count
        FROM CruiseSchedule
        WHERE ArrivalDateTime >= CURRENT_DATE
          AND ArrivalDateTime < CURRENT_DATE + INTERVAL '7 days'
        GROUP BY DATE(ArrivalDateTime)
        ORDER BY arrival_date;
    """)
    with engine.begin() as conn:
        return list(conn.execute(stmt).mappings().all())


def get_next_arrival():
    stmt = text("""
        SELECT
            cs.ShipName,
            sch.ArrivalDateTime,
            sch.Berth,
            sch.PaxMax
        FROM CruiseSchedule sch
        JOIN CruiseShip cs ON cs.CruiseShipID = sch.CruiseShipID
        WHERE sch.ArrivalDateTime >= NOW()
        ORDER BY sch.ArrivalDateTime
        LIMIT 1;
    """)
    with engine.begin() as conn:
        return conn.execute(stmt).mappings().first()

