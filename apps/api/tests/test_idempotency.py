from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from fincore.db.models import IdempotencyRecord
from fincore.services.idempotency import execute_idempotent


def test_expired_key_can_be_reused(db: Session, seeded: dict[str, object]) -> None:
    organization = seeded["customer_org"]
    user = seeded["customer"]
    calls = 0

    def operation() -> tuple[int, dict[str, int], int]:
        nonlocal calls
        calls += 1
        return calls, {"call": calls}, 201

    first = execute_idempotent(
        db,
        organization_id=organization.id,  # type: ignore[attr-defined]
        user_id=user.id,  # type: ignore[attr-defined]
        key="expired-idempotency-0001",
        path="/api/v1/test",
        payload={"amount": 1},
        operation=operation,
    )
    assert first[1] == {"call": 1} and first[3] is False

    record = db.scalar(
        select(IdempotencyRecord).where(IdempotencyRecord.key == "expired-idempotency-0001")
    )
    assert record is not None
    record.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()

    second = execute_idempotent(
        db,
        organization_id=organization.id,  # type: ignore[attr-defined]
        user_id=user.id,  # type: ignore[attr-defined]
        key="expired-idempotency-0001",
        path="/api/v1/test",
        payload={"amount": 1},
        operation=operation,
    )
    assert second[1] == {"call": 2} and second[3] is False
    assert calls == 2
