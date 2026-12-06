import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

def test_validate_ncm_compliance_success():
    payload = {
        "product_id": "987654321",
        "ncm_code": "8517.12.31",
        "origin_state": "SP",
        "destination_state": "RJ",
        "is_simples_nacional": True,
        "gross_price": 250.0,
        "apply_automatic_fix": False
    }
    result = execute_action("validate_ncm_cest_compliance", payload, {})
    assert result["status"] == "compliant"
    assert result["ncm"] == "8517.12.31"
    assert result["requires_manual_review"] is False
    assert "timestamp" in result

def test_calculate_tax_simulation_edge_cases():
    # Test Simples Nacional (4%)
    payload_simples = {"gross_price": 1000.0, "is_simples_nacional": True}
    res_simples = execute_action("calculate_tax_simulation", payload_simples, {})
    assert res_simples["breakdown"]["tax_amount"] == Decimal("40.00")
    assert res_simples["breakdown"]["net_price"] == Decimal("960.00")

    # Test Normal Tax (18%)
    payload_normal = {"gross_price": 1000.0, "is_simples_nacional": False}
    res_normal = execute_action("calculate_tax_simulation", payload_normal, {})
    assert res_normal["breakdown"]["tax_amount"] == Decimal("180.00")
    assert res_normal["breakdown"]["net_price"] == Decimal("820.00")
    assert len(res_normal["simulation_id"]) == 16

def test_sync_fiscal_classification_update():
    # Test with token
    ctx_with_token = {"access_token": "secret_abc_123"}
    res_sync = execute_action("sync_fiscal_classification_update", {}, ctx_with_token)
    assert res_sync["synced"] is True
    assert "remote ERP" in res_sync["message"]

    # Test without token
    res_offline = execute_action("sync_fiscal_classification_update", {}, {})
    assert res_offline["synced"] is False
    assert "Offline mode" in res_offline["message"]

def test_handle_webhook_logic():
    # Test order.created event
    payload = {"product": {"ncm": "1234.56.78"}}
    result = handle_webhook("order.created", payload, {})
    assert result["handled"] is True
    assert result["audit_result"]["status"] == "compliant"

    # Test invoice.payment_failed event
    result_fail = handle_webhook("invoice.payment_failed", {}, {})
    assert result_fail["handled"] is True
    assert result_fail["severity"] == "high"

    # Test unknown event
    result_unknown = handle_webhook("unknown.event", {}, {})
    assert result_unknown["handled"] is False

def test_boundary_and_invalid_inputs():
    # Invalid NCM format
    payload_bad_ncm = {"ncm_code": "123.45"}
    res_ncm = execute_action("validate_ncm_cest_compliance", payload_bad_ncm, {})
    assert res_ncm["status"] == "non_compliant"
    assert res_ncm["requires_manual_review"] is True

    # Zero price calculation
    payload_zero = {"gross_price": 0.0, "is_simples_nacional": True}
    res_zero = execute_action("calculate_tax_simulation", payload_zero, {})
    assert res_zero["breakdown"]["tax_amount"] == Decimal("0.00")

    # Unknown action
    res_unknown = execute_action("invalid_action", {}, {})
    assert res_unknown["error"] == "Unknown action"

    # Malformed payload type
    with pytest.raises(ValueError, match="Payload must be a dictionary"):
        execute_action("calculate_tax_simulation", "not_a_dict", {})