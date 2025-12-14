/**DROP TABLE CruiseShip
CREATE TABLE Cruiseship (
    CruiseshipID              SERIAL PRIMARY KEY,
    ShipName       TEXT NOT NULL,
    YearBuilt      INT,
    MinPassengers  INT,
    MaxPassengers  INT,
    CruiseLine     TEXT,
    CruiseLineURL TEXT,
    ShipNameURL   TEXT UNIQUE      -- the CruiseMapper ship URL
);
-- =========================
-- Cruise Ships DB Schema
-- =========================

-- Drop child first (because of FK)
DROP TABLE IF EXISTS CruiseShip;
DROP TABLE IF EXISTS CruiseLine;

-- -------------------------
-- 1) CruiseLine (parent)
-- -------------------------
CREATE TABLE CruiseLine (
    CruiseLineID   SERIAL,
    CruiseLineName TEXT,
    CruiseLineURL  TEXT,

    CONSTRAINT pk_cruiseline PRIMARY KEY (CruiseLineID),
    CONSTRAINT uq_cruiseline_name UNIQUE (CruiseLineName)
);

-- -------------------------
-- 2) CruiseShip (child)
-- -------------------------
CREATE TABLE CruiseShip (
    CruiseShipID  SERIAL,
    ShipName      TEXT NOT NULL,
    YearBuilt     INT,
    MinPassengers INT,
    MaxPassengers INT,
    CruiseLineID  INT NOT NULL,
    ShipNameURL   TEXT NOT NULL,

    CONSTRAINT pk_cruiseship PRIMARY KEY (CruiseShipID),

    CONSTRAINT fk_cruiseship_cruiseline
        FOREIGN KEY (CruiseLineID)
        REFERENCES CruiseLine (CruiseLineID)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT uq_cruiseship_shipurl UNIQUE (ShipNameURL),

    CONSTRAINT chk_passengers_minmax
        CHECK (
            MinPassengers IS NULL
            OR MaxPassengers IS NULL
            OR MinPassengers <= MaxPassengers
        )
);


ALTER TABLE CruiseShip
ADD CONSTRAINT uq_cruiseship_name UNIQUE (ShipName);

DROP TABLE IF EXISTS CruiseSchedule;

CREATE TABLE CruiseSchedule (
    CruiseScheduleID SERIAL PRIMARY KEY,

    CruiseShipID INT NOT NULL,
    Berth TEXT,
    ArrivalDateTime TIMESTAMP NOT NULL,
    DepartureDateTime TIMESTAMP,
    PaxMax INT,

    CONSTRAINT fk_schedule_ship
        FOREIGN KEY (CruiseShipID)
        REFERENCES CruiseShip (CruiseShipID)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT uq_schedule UNIQUE (CruiseShipID, ArrivalDateTime, Berth)
);
**/

select * from CruiseShip 
where shipnameurl = 'https://www.cruisemapper.com/ships/ms-Noordam-613'