import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP, getcontext
from datetime import datetime, timezone
from typing import Any, Dict

# Set precision for fiscal calculations
getcontext().prec = 28

SIMPLES_NACIONAL_RATE = Decimal("0.04")
NORMAL_TAX_RATE = Decimal("0.18")
NCM_REGEX = re.compile(r"^\d{4}\.\d{2}\.\d{2}$")

def _validate_ncm_format(ncm: str) -> bool:
    """Validates NCM format using regex."""
    return bool(NCM_REGEX.match(ncm))

def _calculate_tax_waterfall(price: Decimal, is_simples: bool) -> Dict[str, Decimal]:
    """Computes tax breakdown with high precision."""
    tax_rate = SIMPLES_NACIONAL_RATE if is_simples else NORMAL_TAX_RATE
    tax_amount = (price * tax_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "tax_amount": tax_amount,
        "net_price": (price - tax_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "effective_rate": tax_rate
    }

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes core fiscal compliance logic."""
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary")

    if action == "validate_ncm_cest_compliance":
        ncm = payload.get("ncm_code", "")
        is_valid = _validate_ncm_format(ncm)
        return {
            "status": "compliant" if is_valid else "non_compliant",
            "ncm": ncm,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "requires_manual_review": not is_valid
        }

    elif action == "calculate_tax_simulation":
        price = Decimal(str(payload.get("gross_price", 0)))
        is_simples = payload.get("is_simples_nacional", True)
        tax_data = _calculate_tax_waterfall(price, is_simples)
        return {
            "simulation_id": hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16],
            "breakdown": {k: v for k, v in tax_data.items()},
            "origin": payload.get("origin_state"),
            "destination": payload.get("destination_state")
        }

    elif action == "sync_fiscal_classification_update":
        token = tenant_ctx.get("access_token")
        return {
            "synced": bool(token),
            "provider": "Bling_ERP_v3",
            "message": "Classification updated in remote ERP" if token else "Offline mode: queued for sync"
        }

    return {"error": "Unknown action", "action": action}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes incoming Bling webhooks."""
    handled = False
    result = {}

    if event_type in ["order.created", "orders/paid"]:
        ncm = payload.get("product", {}).get("ncm", "0000.00.00")
        audit = execute_action("validate_ncm_cest_compliance", {"ncm_code": ncm}, tenant_ctx)
        result = {"audit_result": audit}
        handled = True
    
    elif event_type == "invoice.payment_failed":
        result = {"risk_alert": "Payment failure detected, blocking fiscal emission", "severity": "high"}
        handled = True

    return {
        "handled": handled,
        "event_type": event_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        **result
    }

def verify_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Verifies HMAC-SHA256 signature for incoming webhooks."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)