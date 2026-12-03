import uuid
from datetime import timedelta

import pandas as pd

from scripts import refit
from scripts.import_refit_appliances import matched_samples, minute_readings

CHANNELS = {"fridge_freezer": "Appliance1", "dishwasher": "Appliance3"}


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "wall": pd.to_datetime(["2014-01-01 10:00:00", "2014-01-01 10:00:08"]),
            "Aggregate": [100.0, 150.0],
            "Appliance1": [30.0, 40.0],
            "Appliance3": [20.0, 60.0],
            "Issues": [0, 1],
        }
    )


def test_imports_measured_channels_and_remainder_only_for_matching_meter_sample():
    frame = _frame()
    ts = refit.db_time(frame["wall"].to_numpy(), 0).to_pydatetime()
    main = {ts[0]: 100.0, ts[1]: 150.0}
    found, unmatched = matched_samples(
        frame, CHANNELS, main, ts[0] - timedelta(seconds=1), ts[1], 0
    )
    assert found == [
        (
            ts[0],
            {"fridge_freezer": 30.0, "dishwasher": 20.0, "other": 50.0},
        )
    ]
    assert unmatched == 1  # Issues=1 is excluded


def test_matches_weekly_replay_but_rejects_a_different_aggregate():
    frame = _frame().iloc[:1]
    repeated = refit.db_time(frame["wall"].to_numpy(), 7)[0].to_pydatetime()
    assert repeated.utcoffset() == timedelta(0)
    found, unmatched = matched_samples(
        frame,
        CHANNELS,
        {repeated: 100.0, repeated + timedelta(seconds=1): 999.0},
        repeated - timedelta(seconds=1),
        repeated + timedelta(seconds=1),
        0,
    )
    assert [ts for ts, _ in found] == [repeated]
    assert unmatched == 1


def test_minute_readings_average_raw_refit_power_without_losing_device_identity():
    minute = refit.db_time(pd.DatetimeIndex(["2014-01-01 10:00:00"]), 0)[0].to_pydatetime()
    fridge = uuid.uuid4()
    other = uuid.uuid4()
    rows = minute_readings(
        [
            (minute, {"fridge_freezer": 20.0, "other": 80.0}),
            (minute + timedelta(seconds=8), {"fridge_freezer": 40.0, "other": 60.0}),
        ],
        {"fridge_freezer": fridge, "other": other},
    )
    assert rows == [(minute, fridge, 30.0), (minute, other, 70.0)]
