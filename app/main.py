# main.py
"""
Wansoft Integration API for Todo Empanadas - Main Orchestrator

CURRENT STRUCTURE (August 2025):

OUTBOUND: Sending orders to Wansoft
- POST /crear-orden-wansoft/ -> Translates agent orders and sends to Wansoft API
- POST /cancelar-orden-wansoft/ -> Cancels orders in Wansoft
- Respects DEV_MODE environment variable (true = don't send to Wansoft)

INBOUND: Receiving webhooks from Wansoft
- POST / -> Menu item status updates {"app_item_id", "status", "integrationStoreId"}
- POST /order_update -> Order status updates {"orden", "estatus", "reason"}
- POST /menu_updates -> Full menu updates {"menu": {"categories", "items"}}
- POST /store_update -> Store status updates (structure undocumented, requested by Wansoft team)

PROCESSING:
- All webhooks are logged, saved to webhooks.json
- Specific processors extract relevant data for further use
- TODO comments indicate where to add external service calls

FILES:
- orders.json -> Stores all outbound orders sent to Wansoft
- webhooks.json -> Stores all inbound webhooks from Wansoft

MODULES:
- file_operations.py -> Save/load operations for JSON files
- wansoft_orders.py -> Order creation and cancellation logic
- wansoft_webhooks.py -> Webhook processing logic
"""

from fastapi import FastAPI, HTTPException, Body
from typing import Dict, Any, List

# Import our modules
from .file_operations import load_orders_from_file, load_webhooks_from_file, get_mexico_time
from .wansoft_orders import crear_orden_wansoft, cancelar_orden_wansoft, DEV_MODE
from .business_config import get_all_business_ids, get_business_info
from .wansoft_webhooks import (
    process_webhook, 
    process_order_status_webhook, 
    process_menu_item_status_webhook, 
    process_menu_update_webhook, 
    process_store_update_webhook
)

app = FastAPI(
    title="Traductor: Output Agente a Wansoft (Todo Empanadas)",
    description="Recibe órdenes como diccionarios, las traduce y las envía.",
    version="0.0.1",
)


@app.get("/", tags=["Status"])
async def root():
    return {"message": "Wansoft Integration API (Simplified) is running!"}


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for Fly.io monitoring"""
    return {
        "status": "healthy",
        "timestamp": get_mexico_time().isoformat(),
        "service": "Wansoft Integration API"
    }


@app.get("/status", tags=["Status"])
async def get_status():
    """Get current service status including dev mode"""
    orders_count = len(load_orders_from_file())
    webhooks_count = len(load_webhooks_from_file())
    
    return {
        "service": "Wansoft Integration API",
        "timestamp": get_mexico_time().isoformat(),
        "dev_mode": DEV_MODE,
        "dev_mode_description": "Orders are NOT sent to Wansoft when dev_mode is True" if DEV_MODE else "Orders are sent to Wansoft when dev_mode is False",
        "configured_businesses": get_all_business_ids(),
        "stored_orders": orders_count,
        "stored_webhooks": webhooks_count,
        "endpoints": {
            "orders": "/orders",
            "webhooks": "/webhooks",
            "create_order": "/crear-orden-wansoft/",
            "cancel_order": "/cancelar-orden-wansoft/",
            "webhook_endpoints": {
                "menu_item_status": "/ (root endpoint)",
                "menu_updates": "/menu_updates",
                "order_updates": "/order_update",
                "store_updates": "/store_update"
            }
        }
    }


# === WEBHOOK ENDPOINTS ===

@app.post("/", tags=["Webhooks"])
async def receive_webhook_root(data: Dict = Body(...)):
    """
    Root webhook endpoint - handles menu item status updates
    
    Current structure (Aug 2025):
    - Menu item status updates from Wansoft are sent here
    - Expected: {"app_item_id": "SKU", "status": 1|2, "integrationStoreId": "6561"}
    - Also serves as fallback for other general webhooks
    """
    # Try to detect if this is a menu item status webhook
    if "app_item_id" in data and "status" in data and "integrationStoreId" in data:
        return await process_menu_item_status_webhook(data)
    else:
        # Generic processing for other types
        return process_webhook(data, "general_webhook", "/")


@app.post("/menu_updates", tags=["Webhooks"], response_model=Dict[str, Any])
async def receive_menu_updates(webhook_data: Dict = Body(...)):
    """
    Webhook endpoint for full menu updates from Wansoft
    
    Current structure (Aug 2025):
    - Triggered 5 minutes after menu changes in Wansoft portal
    - Expected: {"client_id": "...", "client_secret": "...", "store_id": "6561", "menu": {...}}
    - Contains full menu with categories, items, payment_forms, schedule
    """
    return await process_menu_update_webhook(webhook_data)


@app.post("/order_update", tags=["Webhooks"], response_model=Dict[str, Any])
async def receive_order_updates(webhook_data: Dict = Body(...)):
    """
    Webhook endpoint for order status updates from Wansoft
    
    Current structure (Aug 2025):
    - Sent when orders are accepted or rejected by Wansoft
    - Expected: {"client_id": "...", "store_id": "6561", "orden": "ORDER_ID", "estatus": "Accept"/"Deny"/"Ready"/"Sent"/"Delivered", "reason": "..."}
    - Critical for order management and customer notifications
    """
    return await process_order_status_webhook(webhook_data)


@app.post("/store_update", tags=["Webhooks"], response_model=Dict[str, Any])
async def receive_store_updates(webhook_data: Dict = Body(...)):
    """
    Webhook endpoint for store status updates from Wansoft
    
    Current structure (Aug 2025):
    - Structure not documented in wansoft.md but requested by Wansoft team
    - Likely for store-wide status changes (open/closed, operational status)
    - Processing generically until structure is clarified
    """
    return process_store_update_webhook(webhook_data)


# === ORDER MANAGEMENT ENDPOINTS ===

@app.get("/orders", tags=["Orders"], response_model=List[Dict[str, Any]])
async def get_orders():
    """Get all orders, sorted by most recent first"""
    orders = load_orders_from_file()

    # Sort by timestamp (most recent first)
    orders.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

    return orders


@app.get("/orders/{order_id}", tags=["Orders"], response_model=Dict[str, Any])
async def get_order_by_id(order_id: str):
    """Get a specific order by ID"""
    orders = load_orders_from_file()

    for order in orders:
        if order.get("id") == order_id or order.get("order_id") == order_id:
            return order

    raise HTTPException(status_code=404, detail="Order not found")


@app.post("/crear-orden-wansoft/", tags=["Wansoft Integration"], response_model=Dict[str, Any])
async def crear_orden_directo(request_data: Dict = Body(...)):
    """
    Create order in Wansoft
    
    Translates agent order format to Wansoft format and sends to their API.
    Respects DEV_MODE environment variable for testing.
    
    Expected format:
    {
        "business_id": "7a993b817eab405c9233eeb86047a077",
        "agent_order": {
            // agent order structure
        }
    }
    """
    if "business_id" not in request_data:
        raise HTTPException(status_code=400, detail="business_id is required")
    
    if "agent_order" not in request_data:
        raise HTTPException(status_code=400, detail="agent_order is required")
    
    business_id = request_data["business_id"]
    agent_order = request_data["agent_order"]
    
    return await crear_orden_wansoft(business_id, agent_order)


@app.post("/cancelar-orden-wansoft/", tags=["Wansoft Integration"], response_model=Dict[str, Any])
async def cancelar_orden_directo(order_data: Dict = Body(...)):
    """
    Cancel order in Wansoft
    
    Expected format: 
    {
        "business_id": "7a993b817eab405c9233eeb86047a077",
        "order_id": "RIKO-abcd12345"
    }
    """
    if "business_id" not in order_data:
        raise HTTPException(status_code=400, detail="business_id is required")
    
    if "order_id" not in order_data:
        raise HTTPException(status_code=400, detail="order_id is required")
    
    business_id = order_data["business_id"]
    order_id = order_data["order_id"]
    
    return await cancelar_orden_wansoft(business_id, order_id)


# === BUSINESS MANAGEMENT ENDPOINTS ===

@app.get("/businesses", tags=["Business"], response_model=List[str])
async def get_businesses():
    """Get list of all configured business IDs"""
    return get_all_business_ids()


@app.get("/businesses/{business_id}", tags=["Business"], response_model=Dict[str, Any])
async def get_business_details(business_id: str):
    """Get business configuration details (excluding sensitive credentials)"""
    return get_business_info(business_id)


# === WEBHOOK MANAGEMENT ENDPOINTS ===

@app.get("/webhooks", tags=["Webhooks"], response_model=List[Dict[str, Any]])
async def get_webhooks():
    """Get all webhooks, sorted by most recent first"""
    webhooks = load_webhooks_from_file()
    
    # Sort by timestamp (most recent first)
    webhooks.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    
    return webhooks


@app.get("/webhooks/{webhook_id}", tags=["Webhooks"], response_model=Dict[str, Any])
async def get_webhook_by_id(webhook_id: str):
    """Get a specific webhook by ID"""
    webhooks = load_webhooks_from_file()
    
    for webhook in webhooks:
        if webhook.get("id") == webhook_id:
            return webhook
    
    raise HTTPException(status_code=404, detail="Webhook not found")


@app.get("/webhooks/filter/{source_type}", tags=["Webhooks"], response_model=List[Dict[str, Any]])
async def get_webhooks_by_source(source_type: str):
    """Get webhooks filtered by source type"""
    webhooks = load_webhooks_from_file()
    
    # Filter by source
    filtered_webhooks = [w for w in webhooks if w.get("source") == source_type]
    
    # Sort by timestamp (most recent first)
    filtered_webhooks.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    
    return filtered_webhooks