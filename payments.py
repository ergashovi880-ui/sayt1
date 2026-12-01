"""Click, Payme & personal card checkout helpers for Uzbekistan SaaS subscriptions."""

from __future__ import annotations

import base64
import os
import secrets
from typing import Any
from urllib.parse import urlencode


def format_card_number(raw: str) -> str:
    """Format a 16-digit card number in groups of 4 if unspaced."""
    cleaned = raw.strip()
    digits = cleaned.replace(" ", "")
    if len(digits) == 16 and digits.isdigit():
        return " ".join(digits[i : i + 4] for i in range(0, 16, 4))
    return cleaned


def get_card_config() -> dict[str, Any]:
    """Read personal card / P2P payment settings from environment variables."""
    card_number = format_card_number(os.environ.get("PAYMENT_CARD_NUMBER", ""))
    card_holder = os.environ.get("PAYMENT_CARD_HOLDER", "").strip()
    card_bank = os.environ.get("PAYMENT_CARD_BANK", "Uzcard / Humo").strip() or "Uzcard / Humo"
    p2p_url = os.environ.get("PAYMENT_P2P_URL", "").strip()
    contact_url = os.environ.get("PAYMENT_CONTACT_URL", "").strip()
    configured = bool(card_number or p2p_url)
    return {
        "configured": configured,
        "card_number": card_number,
        "card_holder": card_holder,
        "card_bank": card_bank,
        "p2p_url": p2p_url,
        "contact_url": contact_url,
    }


def build_checkout(provider: str, amount_uzs: int, plan_id: str, business_name: str) -> dict[str, Any]:
    """Generate a sandbox/live-ready invoice code and checkout details for Card, Click, or Payme."""
    invoice_code = f"INV-{secrets.token_hex(3).upper()}"
    provider_clean = provider.lower().strip()

    if provider_clean == "card":
        cfg = get_card_config()
        return {
            "invoice_code": invoice_code,
            "provider": "card",
            "checkout_url": cfg["p2p_url"],
            "mode": "live" if cfg["configured"] else "demo",
            "card_info": {
                "card_number": cfg["card_number"] or "8600 0000 0000 0000 (Demo)",
                "card_holder": cfg["card_holder"] or "Karta egasi kiritilmagan",
                "card_bank": cfg["card_bank"],
                "p2p_url": cfg["p2p_url"],
                "contact_url": cfg["contact_url"],
                "configured": cfg["configured"],
            },
        }

    if provider_clean == "click":
        merchant_id = os.environ.get("CLICK_MERCHANT_ID", "DEMO_MERCHANT")
        service_id = os.environ.get("CLICK_SERVICE_ID", "DEMO_SERVICE")
        base_url = os.environ.get("APP_BASE_URL", "http://127.0.0.1:8080").rstrip("/")
        params = urlencode(
            {
                "service_id": service_id,
                "merchant_id": merchant_id,
                "amount": amount_uzs,
                "transaction_param": invoice_code,
                "return_url": f"{base_url}/?paid=click",
            }
        )
        checkout_url = f"https://my.click.uz/services/pay?{params}"
        is_demo = merchant_id == "DEMO_MERCHANT"
    elif provider_clean == "payme":
        merchant_id = os.environ.get("PAYME_MERCHANT_ID", "DEMO_PAYME_ID")
        amount_tiyin = amount_uzs * 100
        raw = f"m={merchant_id};ac.order_id={invoice_code};ac.plan={plan_id};ac.biz={business_name};a={amount_tiyin}"
        encoded = base64.b64encode(raw.encode("utf-8")).decode("ascii")
        checkout_url = f"https://checkout.paycom.uz/{encoded}"
        is_demo = merchant_id == "DEMO_PAYME_ID"
    else:
        raise ValueError("Faqat 'card', 'click' yoki 'payme' qo'llab-quvvatlanadi")

    return {
        "invoice_code": invoice_code,
        "provider": provider_clean,
        "checkout_url": checkout_url,
        "mode": "demo" if is_demo else "live",
    }
