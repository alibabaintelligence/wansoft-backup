# file_operations.py
"""
File operations for the Wansoft Integration API

Handles:
- Loading and saving orders to/from JSON files
- Loading and saving webhooks to/from JSON files
- Mexico timezone utilities
"""

import json
import os
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List


# File paths
ORDERS_FILE = "orders.json"
WEBHOOKS_FILE = "webhooks.json"


def get_mexico_time():
    """Get current time in Mexico timezone (UTC-6)"""
    utc_now = datetime.now(timezone.utc)
    mexico_offset = timedelta(hours=-6)
    mexico_time = utc_now + mexico_offset
    return mexico_time


def save_order_to_file(order_data: Dict[str, Any]) -> None:
    """Save order to JSON file with timestamp"""
    orders = load_orders_from_file()

    # Add timestamp if not present
    if "timestamp" not in order_data:
        order_data["timestamp"] = get_mexico_time().isoformat()

    # Add unique ID if not present
    if "id" not in order_data:
        order_data["id"] = f"order_{len(orders) + 1}_{int(get_mexico_time().timestamp())}"

    orders.append(order_data)

    # Save to file
    with open(ORDERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(orders, f, indent=2, ensure_ascii=False)


def load_orders_from_file() -> List[Dict[str, Any]]:
    """Load orders from JSON file, create if doesn't exist"""
    if not os.path.exists(ORDERS_FILE):
        return []

    try:
        with open(ORDERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def save_webhook_to_file(webhook_data: Dict[str, Any]) -> None:
    """Save webhook to JSON file with timestamp"""
    webhooks = load_webhooks_from_file()

    # Add timestamp if not present
    if "timestamp" not in webhook_data:
        webhook_data["timestamp"] = get_mexico_time().isoformat()

    # Add unique ID if not present
    if "id" not in webhook_data:
        webhook_data["id"] = f"webhook_{len(webhooks) + 1}_{int(get_mexico_time().timestamp())}"

    webhooks.append(webhook_data)

    # Save to file
    with open(WEBHOOKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(webhooks, f, indent=2, ensure_ascii=False)


def load_webhooks_from_file() -> List[Dict[str, Any]]:
    """Load webhooks from JSON file, create if doesn't exist"""
    if not os.path.exists(WEBHOOKS_FILE):
        return []

    try:
        with open(WEBHOOKS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []
