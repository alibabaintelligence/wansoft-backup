# main.py
"""
Wansoft Integration API

This FastAPI application provides endpoints for:
- Creating orders in Wansoft
- Cancelling orders in Wansoft  
- Receiving webhooks from Wansoft
- Managing business configurations
- Development mode controls for testing
"""

from fastapi import FastAPI, HTTPException, Body
from typing import Dict, Any, List

# Import our modules
from .file_operations import load_orders_from_file, load_webhooks_from_file, get_mexico_time
from .wansoft_orders import crear_orden_wansoft, cancelar_orden_wansoft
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
    version="1.0.5",
)


@app.get("/", tags=["Status"])
async def root():
    return {"message": "Wansoft Integration API (Simplified) is running!"}


@app.get("/dev-status", tags=["System"], response_model=Dict[str, Any])
async def get_dev_status():
    """
    Get development mode status and system health
    
    Returns:
        Dict with current dev mode settings and system status
    """
    import os
    
    # Get all dev mode settings
    dev_modes = {
        "DEV_MODE_WANSOFT": os.getenv("DEV_MODE_WANSOFT", "false").lower() == "true",
        "DEV_MODE_AWS": os.getenv("DEV_MODE_AWS", "false").lower() == "true", 
        "DEV_MODE_WHATSAPP": os.getenv("DEV_MODE_WHATSAPP", "false").lower() == "true"
    }
    
    # Get other important environment variables
    env_vars = {
        "AWS_BASE_URL": os.getenv("AWS_BASE_URL", "Not set"),
        "WHATSAPP_BASE_URL": os.getenv("WHATSAPP_BASE_URL", "Not set")
    }
    
    # Determine overall system behavior
    system_behavior = {
        "wansoft_integration": "Simulated" if dev_modes["DEV_MODE_WANSOFT"] else "Live",
        "aws_integration": "Simulated" if dev_modes["DEV_MODE_AWS"] else "Live",
        "whatsapp_notifications": "Simulated" if dev_modes["DEV_MODE_WHATSAPP"] else "Live"
    }
    
    return {
        "timestamp": get_mexico_time().isoformat(),
        "dev_modes": dev_modes,
        "environment_variables": env_vars,
        "system_behavior": system_behavior,
        "note": "Individual dev modes can be controlled separately for better testing flexibility"
    }


@app.get("/version", tags=["System"], response_model=Dict[str, Any])
async def get_version():
    """
    Get detailed version information and code status
    
    Returns:
        Dict with version details, last modified dates, and code status
    """
    import os
    from datetime import datetime
    import time
    
    # Get file modification times for key files
    def get_file_info(filepath: str) -> dict:
        try:
            stat = os.stat(filepath)
            return {
                "exists": True,
                "last_modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "size_bytes": stat.st_size
            }
        except FileNotFoundError:
            return {
                "exists": False,
                "last_modified": None,
                "size_bytes": None
            }
    
    # Check key application files
    key_files = {
        "main.py": get_file_info("app/main.py"),
        "phone_utils.py": get_file_info("app/phone_utils.py"),
        "wansoft_orders.py": get_file_info("app/wansoft_orders.py"),
        "whatsapp_backend.py": get_file_info("app/whatsapp_backend.py"),
        "aws_client.py": get_file_info("app/aws_client.py"),
        "wansoft_webhooks.py": get_file_info("app/wansoft_webhooks.py")
    }
    
    # Get environment info
    env_info = {
        "python_version": os.sys.version,
        "platform": os.sys.platform,
        "deployment_env": os.getenv("FLY_ENV", "development")
    }
    
    return {
        "api_version": "1.0.0",
        "deployment_timestamp": get_mexico_time().isoformat(),
        "key_files": key_files,
        "environment": env_info,
        "note": "This endpoint shows the current version and modification times of key application files"
    }


@app.get("/health", tags=["System"], response_model=Dict[str, Any])
async def health_check():
    """
    Health check endpoint for Fly.io monitoring
    
    Returns:
        Dict with service status and configuration info
    """
    import os
    
    return {
        "status": "healthy",
        "service": "Wansoft Integration API",
        "timestamp": get_mexico_time().isoformat(),
        "dev_modes": {
            "DEV_MODE_WANSOFT": os.getenv("DEV_MODE_WANSOFT", "false").lower() == "true",
            "DEV_MODE_AWS": os.getenv("DEV_MODE_AWS", "false").lower() == "true",
            "DEV_MODE_WHATSAPP": os.getenv("DEV_MODE_WHATSAPP", "false").lower() == "true"
        },
        "configured_businesses": get_all_business_ids(),
        "stored_orders": len(load_orders_from_file()),
        "stored_webhooks": len(load_webhooks_from_file()),
        "uptime": "running"
    }


@app.get("/status", tags=["Status"])
async def get_status():
    """Get current service status including dev mode"""
    import os
    orders_count = len(load_orders_from_file())
    webhooks_count = len(load_webhooks_from_file())
    
    return {
        "service": "Wansoft Integration API",
        "timestamp": get_mexico_time().isoformat(),
        "dev_modes": {
            "DEV_MODE_WANSOFT": os.getenv("DEV_MODE_WANSOFT", "false").lower() == "true",
            "DEV_MODE_AWS": os.getenv("DEV_MODE_AWS", "false").lower() == "true",
            "DEV_MODE_WHATSAPP": os.getenv("DEV_MODE_WHATSAPP", "false").lower() == "true"
        },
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
    
    Expected format:
    {
        "business_id": "7a993b817eab405c9233eeb86047a077",
        "send_whatsapp": true,  // Optional, defaults to true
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
    send_whatsapp = request_data.get("send_whatsapp", True)  # Default to true if not specified
    
    return await crear_orden_wansoft(business_id, agent_order, send_whatsapp)


@app.post("/cancelar-orden-wansoft/", tags=["Wansoft Integration"], response_model=Dict[str, Any])
async def cancelar_orden_directo(order_data: Dict = Body(...)):
    """
    Cancel order in Wansoft
    
    Expected format: 
    {
        "business_id": "7a993b817eab405c9233eeb86047a077",
        "order_id": "RIKO-abcd12345",
        "customer_phone": "5212345678901",  // Required, without + prefix
        "send_whatsapp": true  // Optional, defaults to true
    }
    """
    if "business_id" not in order_data:
        raise HTTPException(status_code=400, detail="business_id is required")
    
    if "order_id" not in order_data:
        raise HTTPException(status_code=400, detail="order_id is required")
    
    if "customer_phone" not in order_data:
        raise HTTPException(status_code=400, detail="customer_phone is required")
    
    business_id = order_data["business_id"]
    order_id = order_data["order_id"]
    customer_phone = order_data["customer_phone"]
    send_whatsapp = order_data.get("send_whatsapp", True)  # Default to true if not specified
    
    return await cancelar_orden_wansoft(business_id, order_id, customer_phone, send_whatsapp)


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