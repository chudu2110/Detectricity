"""Import REFIT's measured appliance channels for the House 2 demo.

The demo meter has already been shifted onto local time by replay_refit. Match
each source sample to an existing meter reading (timestamp AND aggregate W)
before writing device power, so a different weekly replay shift cannot create
device data where the home has no matching meter measurement.

    docker compose exec -T api python -m scripts.import_refit_appliances
    docker compose exec -T api python -m scripts.import_refit_appliances --incremental
"""

import argparse
import asyncio
import math
import os
import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import text

from app.database import SessionLocal, engine
from app.modules.energy.api import backfill_aggregates
from app.modules.nilm.services.devices import DEVICE_TYPES, OTHER, ensure_devices
from app.modules.ops.api import ingest_estimates
from scripts import refit
from scripts.eval_nilm import CHANNELS

WINDOW = timedelta(hours=6)
MODEL = "refit-direct"
VERSION = "appliance-csv-v1"
DEFAULT_DAYS = 14


def load(path: Path, channels: dict[str, str]) -> pd.DataFrame:
    columns = ["Unix", "Aggregate", "Issues", *channels.values()]
    frame = pd.read_csv(
        path,
        usecols=columns,
        dtype={column: "float32" for column in ["Aggregate", *channels.values()]},
    )
    wall = pd.to_datetime(frame["Unix"], unit="s", utc=True).dt.tz_localize(None)
    frame["wall"] = wall
    return frame.sort_values("wall", kind="stable").reset_index(drop=True)


def matched_samples(
    frame: pd.DataFrame,
    channels: dict[str, str],
    main: dict[datetime, float],
    lo: datetime,
    hi: datetime,
    base_shift: int,
) -> tuple[list[tuple[datetime, dict[str, float]]], int]:
    """Source samples matching the stored main meter, including weekly repeats."""
    if not main:
        return [], 0
    wall = frame["wall"].to_numpy()
    shift = refit.shift_for(hi, base_shift, frame["wall"].iloc[-1].to_pydatetime())
    found: dict[datetime, dict[str, float]] = {}
    for days in (shift, shift - 7, shift + 7):
        source_lo = (refit._local(lo) - pd.Timedelta(days=days)).to_datetime64()
        source_hi = (refit._local(hi) - pd.Timedelta(days=days)).to_datetime64()
        a = np.searchsorted(wall, source_lo, "right")
        b = np.searchsorted(wall, source_hi, "right")
        if a == b:
            continue
        part = frame.iloc[a:b]
        times = refit.db_time(part["wall"].to_numpy(), days).to_pydatetime()
        for ts, row in zip(times, part.itertuples(index=False), strict=True):
            if ts in found or ts not in main or row.Issues == 1:
                continue
            aggregate = float(row.Aggregate)
            if not math.isfinite(aggregate) or not math.isclose(
                aggregate, main[ts], rel_tol=0, abs_tol=0.02
            ):
                continue
            values = {
                code: max(0.0, float(getattr(row, column)))
                for code, column in channels.items()
                if math.isfinite(float(getattr(row, column)))
            }
            if len(values) == len(channels):
                values["other"] = max(0.0, aggregate - sum(values.values()))
            found[ts] = values
    return sorted(found.items()), len(main) - len(found)


def minute_readings(
    samples: list[tuple[datetime, dict[str, float]]], series: dict[str, uuid.UUID]
) -> list[tuple[datetime, uuid.UUID, float]]:
    """Average REFIT's 6-8 second power samples into the app's one-minute buckets."""
    values: dict[tuple[datetime, str], list[float]] = defaultdict(list)
    for ts, channels in samples:
        minute = ts.replace(second=0, microsecond=0)
        for code, watts in channels.items():
            values[(minute, code)].append(watts)
    return [
        (minute, series[code], sum(watts) / len(watts))
        for (minute, code), watts in sorted(values.items())
    ]


async def import_house(house: int, days: int, incremental: bool) -> None:
    channels = CHANNELS[house]
    path = Path(os.environ.get("REFIT_SEED_DIR") or "dataset") / f"CLEAN_House{house}.csv"
    if not path.is_file():
        raise SystemExit(f"REFIT CSV missing: {path}")
    async with SessionLocal() as session:
        row = (
            await session.execute(
                text(
                    "SELECT m.home_id, w.shift_days FROM public.tb_meter m "
                    "JOIN etl.tb_watermark w ON w.source = :src AND w.segment = :seg "
                    "WHERE m.serial = :meter"
                ),
                {"src": refit.source(house), "seg": refit.SEGMENT, "meter": refit.meter(house)},
            )
        ).one_or_none()
        if row is None:
            raise SystemExit(f"House {house} is not seeded; run seed_demo_homes first")
        cursor = (
            await session.scalar(
                text(
                    "SELECT max(window_end) FROM public.tb_inference_run "
                    "WHERE home_id = :h AND model_name = :m AND model_version = :v "
                    "AND status = 'ok'"
                ),
                {"h": row.home_id, "m": MODEL, "v": VERSION},
            )
            if incremental
            else None
        )
    now = datetime.now(UTC)
    lo = (cursor if cursor is not None else now - timedelta(days=days)).replace(
        second=0, microsecond=0
    )
    if lo >= now:
        print(f"house {house}: already current", flush=True)
        return
    print(f"house {house}: loading REFIT CSV for {days} days of appliance readings", flush=True)
    frame = load(path, channels)
    labels = [label for label, code in DEVICE_TYPES.items() if code in channels and label != OTHER]
    async with SessionLocal() as session, session.begin():
        series = await ensure_devices(session, row.home_id, labels)
    series_by_code = {DEVICE_TYPES[label]: sid for label, sid in series.items()}
    matched = unmatched = written = windows = 0
    start = lo
    while lo < now:
        hi = min(lo + WINDOW, now)
        async with SessionLocal() as session, session.begin():
            main = dict(
                (
                    await session.execute(
                        text(
                            "SELECT r.ts, r.value FROM public.tb_reading r "
                            "JOIN public.tb_series s USING (series_id) "
                            "WHERE s.home_id = :h AND s.kind = 'main' "
                            "AND r.ts > :lo AND r.ts <= :hi AND (r.quality & 1) = 0"
                        ),
                        {"h": row.home_id, "lo": lo, "hi": hi},
                    )
                ).all()
            )
            samples, missed = matched_samples(frame, channels, main, lo, hi, row.shift_days)
            unmatched += missed
            matched += len(samples)
            if samples:
                run_id = await session.scalar(
                    text(
                        "INSERT INTO public.tb_inference_run "
                        "(home_id, model_name, model_version, window_start, window_end, "
                        "status, finished_at) "
                        "VALUES (:h, :m, :v, :lo, :hi, 'ok', now()) RETURNING run_id"
                    ),
                    {"h": row.home_id, "m": MODEL, "v": VERSION, "lo": lo, "hi": hi},
                )
                readings = minute_readings(samples, series_by_code)
                written += await ingest_estimates(session, run_id, readings)
        lo = hi
        windows += 1
        if windows % 4 == 0 or lo >= now:
            print(
                f"house {house}: {lo:%Y-%m-%d %H:%M} UTC, "
                f"{matched} matched meter samples, {written} device-minute values",
                flush=True,
            )
    if written:
        print(f"house {house}: refreshing energy charts", flush=True)
        async with engine.connect() as connection:
            connection = await connection.execution_options(isolation_level="AUTOCOMMIT")
            await backfill_aggregates(connection, start, now)
    print(
        f"house {house}: matched {matched} meter samples, "
        f"unmatched {unmatched}, wrote {written} REFIT appliance-minute values",
        flush=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--house", type=int, choices=sorted(CHANNELS), default=2)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--incremental", action="store_true")
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be at least 1")
    asyncio.run(import_house(args.house, args.days, args.incremental))


if __name__ == "__main__":
    main()
