import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.modules.copilot.services import tools


@pytest.mark.asyncio
async def test_device_ranking_excludes_unidentified_other(monkeypatch):
    other_id, kettle_id, fridge_id = (uuid.uuid4() for _ in range(3))
    parts = [
        SimpleNamespace(device_id=other_id, kwh=20),
        SimpleNamespace(device_id=kettle_id, kwh=8.2),
        SimpleNamespace(device_id=fridge_id, kwh=4.1),
    ]
    monkeypatch.setattr(tools, "device_breakdown", AsyncMock(return_value=parts))
    devices = [
        SimpleNamespace(id=other_id, name="Other", origin="nilm", device_type_code="other"),
        SimpleNamespace(id=kettle_id, name="Kettle 1", origin="nilm", device_type_code="kettle"),
        SimpleNamespace(id=fridge_id, name="Fridge 1", origin="plug", device_type_code="fridge"),
    ]
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalars=lambda: devices))
    )
    ctx = tools.Ctx(session, uuid.uuid4(), datetime.now(UTC), "vi")

    result = await tools.devices_breakdown(ctx, days=7)

    assert result.data["devices"] == [
        {"id": str(kettle_id), "name": "Kettle 1", "kwh": 8.2},
        {"id": str(fridge_id), "name": "Fridge 1", "kwh": 4.1},
    ]
    assert [slice_["label"] for slice_ in result.widgets[0]["slices"]] == [
        "Kettle 1",
        "Fridge 1",
    ]
