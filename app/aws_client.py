# aws_client.py
"""
AWS Backend Integration Client

Handles communication with the AWS backend that serves as the database/state management system.
All successful Wansoft operations should be synced to AWS to maintain consistent state.
"""

import httpx
import json
import os
from typing import Dict, Any, Optional
from fastapi import HTTPException

# AWS Backend Configuration
AWS_BASE_URL = os.getenv("AWS_BASE_URL", "http://admin-view-2080478908.us-east-1.elb.amazonaws.com/api/v1")
AWS_TIMEOUT = 30.0

# Dev mode - controls whether calls are actually sent to AWS
DEV_MODE = os.getenv("DEV_MODE", "false").lower() == "true"


async def send_order_to_aws(order_id: str, order: Dict[str, Any], customer_phone: str, business_id: str) -> Dict[str, Any]:
    """
    Send order to AWS backend after successful Wansoft order creation
    
    POST /orders
    - business_id: string
    - customer_phone: int (only numbers, no "+")
    - external_id: string (Wansoft external ID)
    - content: json (order content)
    """
    try:
        # Clean phone number - remove any non-digit characters
        clean_phone = ''.join(filter(str.isdigit, customer_phone))
        
        payload = {
            "business_id": business_id,
            "customer_phone": int(clean_phone),
            "external_id": order_id,
            "content": order
        }
        
        print(f"🔄 Sending order to AWS: {order_id}")
        print(f"🔄 Business ID: {business_id}")
        print(f"🔄 Customer Phone: {clean_phone}")
        print(f"🔄 AWS Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE:
            print("--- DEV MODE: Order NOT sent to AWS ---")
            return {
                "status": "DEV MODE: Order NOT sent to AWS (development mode)",
                "order_id": order_id,
                "business_id": business_id,
                "dev_mode": True,
                "aws_response_code": "DEV_MODE_SIMULATED"
            }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AWS_BASE_URL}/orders",
                json=payload,
                timeout=AWS_TIMEOUT
            )
            response.raise_for_status()
            
            return {
                "status": "Order sent to AWS successfully",
                "order_id": order_id,
                "business_id": business_id,
                "dev_mode": False,
                "aws_response_code": response.status_code,
                "aws_response": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"AWS HTTP Error {e.response.status_code}: {e.response.text}"
        print(f"❌ AWS orders error: {error_msg}")
        return {
            "status": "Failed to send order to AWS",
            "error": error_msg,
            "order_id": order_id,
            "business_id": business_id,
            "aws_response_code": e.response.status_code
        }
    except httpx.RequestError as e:
        error_msg = f"AWS Connection Error: {str(e)}"
        print(f"❌ AWS orders connection error: {error_msg}")
        return {
            "status": "Failed to connect to AWS",
            "error": error_msg,
            "order_id": order_id,
            "business_id": business_id
        }


async def cancel_order_in_aws(order_id: str, business_id: str) -> Dict[str, Any]:
    """
    Cancel order in AWS backend after successful Wansoft cancellation
    
    PUT /orders/<external_id>
    - external_id: string (Wansoft external ID)
    BODY:
        {
            "status": string,
            "content": json (optional)
        }
    """
    try:
        payload = {
            "status": "cancelled"
        }
        
        print(f"🔄 Cancelling order in AWS: {order_id}")
        print(f"🔄 Business ID: {business_id}")
        print(f"🔄 AWS Cancel Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE:
            print("--- DEV MODE: Order cancellation NOT sent to AWS ---")
            return {
                "status": "DEV MODE: Order cancellation NOT sent to AWS (development mode)",
                "order_id": order_id,
                "business_id": business_id,
                "dev_mode": True,
                "aws_response_code": "DEV_MODE_SIMULATED"
            }
        
        async with httpx.AsyncClient() as client:
            response = await client.put(
                f"{AWS_BASE_URL}/orders/{order_id}",
                json=payload,
                timeout=AWS_TIMEOUT
            )
            response.raise_for_status()
            
            return {
                "status": "Order cancelled in AWS successfully",
                "order_id": order_id,
                "business_id": business_id,
                "dev_mode": False,
                "aws_response_code": response.status_code,
                "aws_response": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"AWS HTTP Error {e.response.status_code}: {e.response.text}"
        print(f"❌ AWS orders cancel error: {error_msg}")
        return {
            "status": "Failed to cancel order in AWS",
            "error": error_msg,
            "order_id": order_id,
            "business_id": business_id,
            "aws_response_code": e.response.status_code
        }
    except httpx.RequestError as e:
        error_msg = f"AWS Connection Error: {str(e)}"
        print(f"❌ AWS orders cancel connection error: {error_msg}")
        return {
            "status": "Failed to connect to AWS",
            "error": error_msg,
            "order_id": order_id,
            "business_id": business_id
        }


async def update_order_status_in_aws(order_id: str, status: str, business_id: str) -> Dict[str, Any]:
    """
    Update order status in AWS backend when receiving Wansoft order status webhooks
    
    PUT /orders/<external_id>
    - external_id: string (Wansoft external ID)
    BODY:
        {
            "status": string,
            "content": json (optional)
        }
    
    Note: Status values from Wansoft come with first letter capitalized:
    "deny", "accept", "ready", "sent", "delivered"
    """
    try:
        # Convert Wansoft status to lowercase for consistency
        normalized_status = status.lower()
        
        payload = {
            "status": normalized_status
        }
        
        print(f"🔄 Updating order status in AWS: {order_id} -> {normalized_status}")
        print(f"🔄 Business ID: {business_id}")
        print(f"🔄 Original Wansoft Status: {status}")
        print(f"🔄 AWS Status Update Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE:
            print("--- DEV MODE: Order status update NOT sent to AWS ---")
            return {
                "status": "DEV MODE: Order status update NOT sent to AWS (development mode)",
                "order_id": order_id,
                "new_status": normalized_status,
                "business_id": business_id,
                "dev_mode": True,
                "aws_response_code": "DEV_MODE_SIMULATED"
            }
        
        async with httpx.AsyncClient() as client:
            response = await client.put(
                f"{AWS_BASE_URL}/orders/{order_id}",
                json=payload,
                timeout=AWS_TIMEOUT
            )
            response.raise_for_status()
            
            return {
                "status": "Order status updated in AWS successfully",
                "order_id": order_id,
                "new_status": normalized_status,
                "business_id": business_id,
                "dev_mode": False,
                "aws_response_code": response.status_code,
                "aws_response": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"AWS HTTP Error {e.response.status_code}: {e.response.text}"
        print(f"❌ AWS orders status update error: {error_msg}")
        return {
            "status": "Failed to update order status in AWS",
            "error": error_msg,
            "order_id": order_id,
            "new_status": status,
            "business_id": business_id,
            "aws_response_code": e.response.status_code
        }
    except httpx.RequestError as e:
        error_msg = f"AWS Connection Error: {str(e)}"
        print(f"❌ AWS orders status update connection error: {error_msg}")
        return {
            "status": "Failed to connect to AWS",
            "error": error_msg,
            "order_id": order_id,
            "new_status": status,
            "business_id": business_id
        }


async def update_wansoft_menu_in_aws(business_id: str, menu: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update Wansoft menu in AWS backend when receiving menu update webhooks
    
    POST /update-wansoft-menu
    - business_id: str
    - menu: json
    """
    try:
        payload = {
            "business_id": business_id,
            "menu": menu
        }
        
        print(f"🔄 Updating Wansoft menu in AWS for business: {business_id}")
        # Don't log the full menu as it's very large
        print(f"🔄 Menu categories count: {len(menu.get('categories', []))}")
        print(f"🔄 Menu items count: {len(menu.get('items', []))}")
        
        if DEV_MODE:
            print("--- DEV MODE: Menu update NOT sent to AWS ---")
            return {
                "status": "DEV MODE: Menu update NOT sent to AWS (development mode)",
                "business_id": business_id,
                "categories_count": len(menu.get('categories', [])),
                "items_count": len(menu.get('items', [])),
                "dev_mode": True,
                "aws_response_code": "DEV_MODE_SIMULATED"
            }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AWS_BASE_URL}/update-wansoft-menu",
                json=payload,
                timeout=AWS_TIMEOUT
            )
            response.raise_for_status()
            
            return {
                "status": "Wansoft menu updated in AWS successfully",
                "business_id": business_id,
                "categories_count": len(menu.get('categories', [])),
                "items_count": len(menu.get('items', [])),
                "dev_mode": False,
                "aws_response_code": response.status_code,
                "aws_response": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"AWS HTTP Error {e.response.status_code}: {e.response.text}"
        print(f"❌ AWS update-wansoft-menu error: {error_msg}")
        return {
            "status": "Failed to update menu in AWS",
            "error": error_msg,
            "business_id": business_id,
            "aws_response_code": e.response.status_code
        }
    except httpx.RequestError as e:
        error_msg = f"AWS Connection Error: {str(e)}"
        print(f"❌ AWS update-wansoft-menu connection error: {error_msg}")
        return {
            "status": "Failed to connect to AWS",
            "error": error_msg,
            "business_id": business_id
        }


async def update_menu_item_status_in_aws(business_id: str, item_id: str, status: int, is_available: bool) -> Dict[str, Any]:
    """
    Update menu item status in AWS backend when receiving Wansoft item status webhooks
    
    POST /update-menu-item-status
    - business_id: str
    - item_id: str
    - status: int (1=activated, 2=deactivated)
    - is_available: bool
    """
    try:
        payload = {
            "business_id": business_id,
            "item_id": item_id,
            "status": status,
            "is_available": is_available
        }
        
        print(f"🔄 Updating menu item status in AWS: {item_id} -> {'available' if is_available else 'unavailable'}")
        print(f"🔄 Business ID: {business_id}")
        print(f"🔄 AWS Menu Item Status Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE:
            print("--- DEV MODE: Menu item status update NOT sent to AWS ---")
            return {
                "status": "DEV MODE: Menu item status update NOT sent to AWS (development mode)",
                "item_id": item_id,
                "business_id": business_id,
                "is_available": is_available,
                "dev_mode": True,
                "aws_response_code": "DEV_MODE_SIMULATED"
            }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AWS_BASE_URL}/update-menu-item-status",
                json=payload,
                timeout=AWS_TIMEOUT
            )
            response.raise_for_status()
            
            return {
                "status": "Menu item status updated in AWS successfully",
                "item_id": item_id,
                "business_id": business_id,
                "is_available": is_available,
                "dev_mode": False,
                "aws_response_code": response.status_code,
                "aws_response": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"AWS HTTP Error {e.response.status_code}: {e.response.text}"
        print(f"❌ AWS update-menu-item-status error: {error_msg}")
        return {
            "status": "Failed to update menu item status in AWS",
            "error": error_msg,
            "item_id": item_id,
            "business_id": business_id,
            "aws_response_code": e.response.status_code
        }
    except httpx.RequestError as e:
        error_msg = f"AWS Connection Error: {str(e)}"
        print(f"❌ AWS update-menu-item-status connection error: {error_msg}")
        return {
            "status": "Failed to connect to AWS",
            "error": error_msg,
            "item_id": item_id,
            "business_id": business_id
        }


def extract_customer_phone_from_order(agent_order: Dict[str, Any]) -> str:
    """
    Extract customer phone from agent order
    """
    return agent_order.get("customer", {}).get("phone", "")
