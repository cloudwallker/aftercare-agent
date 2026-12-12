"""规则边界必须由程序判断，不能由模型覆盖。"""

import pytest
from pydantic import ValidationError

from aftercare.refunds.policy import OrderSnapshot, ShipmentSnapshot, evaluate_refund

ORDER = dict(
    id="O",
    customer_id="C",
    paid_amount_cents=19900,
    currency="CNY",
    payment_status="paid",
    refunded=False,
    order_version=1,
)
SHIPMENT = dict(order_id="O", shipment_status="delayed", delay_days=7, order_version=1)


@pytest.mark.parametrize(
    "order,shipment,code",
    [
        ({}, {}, "ELIGIBLE"),
        ({"paid_amount_cents": 100000}, {}, "ELIGIBLE"),
        ({"paid_amount_cents": 100001}, {}, "POLICY_DENIED"),
        ({"paid_amount_cents": 0}, {}, "POLICY_DENIED"),
        ({"currency": "USD"}, {}, "POLICY_DENIED"),
        ({"payment_status": "unpaid"}, {}, "POLICY_DENIED"),
        ({"refunded": True}, {}, "POLICY_DENIED"),
        ({}, {"delay_days": 6}, "POLICY_DENIED"),
        ({}, {"shipment_status": "delivered"}, "POLICY_DENIED"),
        ({"customer_id": "other"}, {}, "ORDER_NOT_FOUND"),
        ({}, {"order_version": 2}, "INCONSISTENT_SNAPSHOT"),
        ({}, {"order_id": "other"}, "INCONSISTENT_SNAPSHOT"),
    ],
)
def test_rule_boundaries(order, shipment, code):
    result = evaluate_refund(
        OrderSnapshot(**(ORDER | order)), ShipmentSnapshot(**(SHIPMENT | shipment)), "C"
    )
    assert result.code == code
    assert result.eligible == (code == "ELIGIBLE")


@pytest.mark.parametrize("value", [True, 1.5, "19900"])
def test_amount_is_strict_integer(value):
    with pytest.raises(ValidationError):
        OrderSnapshot(**(ORDER | {"paid_amount_cents": value}))


@pytest.mark.parametrize("value", ["", " \t", "\u3000", b"O"])
def test_missing_or_implicitly_decoded_identity_is_never_eligible(value):
    for key in ("id", "customer_id"):
        with pytest.raises(ValidationError):
            OrderSnapshot(**(ORDER | {key: value}))
    with pytest.raises(ValidationError):
        ShipmentSnapshot(**(SHIPMENT | {"order_id": value}))


def test_mismatched_identity_is_distinct_from_stale_version_and_hidden_from_other_customers():
    order = OrderSnapshot(**ORDER)
    shipment = ShipmentSnapshot(**(SHIPMENT | {"order_id": "different"}))
    verdict = evaluate_refund(order, shipment, "C")
    assert verdict.code == "INCONSISTENT_SNAPSHOT"
    assert "不匹配" in verdict.summary
    assert "different" not in verdict.summary
    assert evaluate_refund(order, shipment, "other").code == "ORDER_NOT_FOUND"


def test_distinct_shipping_denials_and_remaining_days():
    order = OrderSnapshot(**ORDER)
    delivered = ShipmentSnapshot(**(SHIPMENT | {"shipment_status": "delivered"}))
    verdict = evaluate_refund(order, delivered, "C")
    assert verdict.code == "POLICY_DENIED"
    assert "当前状态" in verdict.summary
    assert "还差" not in verdict.summary

    for elapsed, remaining in [(0, 7), (6, 1)]:
        delayed = ShipmentSnapshot(**(SHIPMENT | {"delay_days": elapsed}))
        verdict = evaluate_refund(order, delayed, "C")
        assert verdict.code == "POLICY_DENIED"
        assert f"还差 {remaining} 天" in verdict.summary
