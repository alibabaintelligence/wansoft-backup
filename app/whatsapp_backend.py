import httpx
import json
import os
from typing import Dict, Any, Optional
from fastapi import HTTPException

# Import business configuration for restaurant names
from .business_config import get_business_info
from .phone_utils import normalize_phone_for_whatsapp

# WhatsApp Backend Configuration
WHATSAPP_BASE_URL = os.getenv("WHATSAPP_BASE_URL", "https://livekit-whatsapp-backend.fly.dev")
WHATSAPP_TIMEOUT = 30.0

# Dev mode - controls whether calls are actually sent to WhatsApp backend
DEV_MODE_WHATSAPP = os.getenv("DEV_MODE_WHATSAPP", "false").lower() == "true"


async def send_order_creation_whatsapp(customer_phone: str, order_id: str, order_details: Dict[str, Any], business_id: str) -> Dict[str, Any]:
    """
    Send WhatsApp notification when order is created
    
    Args:
        customer_phone: Customer's phone number (with country code, no "+")
        order_id: Generated order ID (e.g., "RIKO-a1b2c3d4e")
        order_details: Order details for the message
        business_id: Business identifier
    
    Returns:
        Dict with WhatsApp sending result
    """
    try:
        # Normalize phone number for WhatsApp (E.164 format with +)
        clean_phone = normalize_phone_for_whatsapp(customer_phone)
        
        # Extract restaurant name from business configuration
        try:
            business_info = get_business_info(business_id)
            restaurant_name = business_info.get("name", "Restaurante")
        except Exception as e:
            print(f"⚠️ Warning: Could not get business name for {business_id}: {str(e)}")
            restaurant_name = "Restaurante"  # Fallback name
        
        # Build items text from order details
        items_text = ""
        for item in order_details.get("items", []):
            quantity = item.get("quantity", 1)
            item_name = item.get("item_id", "Unknown Item").replace("_", " ").title()
            price = item.get("price", 0.0)
            items_text += f"{quantity}x {item_name} — ${price:.2f}\n"
        
        # Get order type
        order_type = order_details.get("order_type", "2")
        order_type_map = {
            "0": "restaurant",
            "1": "takeaway", 
            "2": "pickup",
            "3": "delivery",
            "4": "catering",
            "5": "delivery"
        }
        order_type_text = order_type_map.get(order_type, "pickup")
        
        # Handle null/empty customer name - provide a fallback
        customer_name = order_details.get("customer", {}).get("name")
        if customer_name is None or customer_name == "" or (isinstance(customer_name, str) and customer_name.strip() == ""):
            customer_name = "Cliente"  # Default name for WhatsApp API
        
        payload = {
            "to_phone_number": clean_phone,
            "restaurant_name": restaurant_name,
            "order_id": order_id,
            "customer_name": customer_name,
            "items_text": items_text.strip(),
            "total": order_details.get("summary", {}).get("total", 0.0),
            "order_type": order_type_text
        }
        
        print(f"📱 Sending order creation WhatsApp: {order_id}")
        print(f"📱 Customer Phone: {clean_phone} (normalized from: {customer_phone})")
        print(f"📱 WhatsApp Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE_WHATSAPP:
            print("--- DEV MODE: WhatsApp NOT sent ---")
            return {
                "status": "DEV MODE: WhatsApp NOT sent (development mode)",
                "order_id": order_id,
                "phone": clean_phone,
                "dev_mode": True,
                "whatsapp_response_code": "DEV_MODE_SIMULATED"
            }
        
        # Use the actual LiveKit WhatsApp backend endpoint
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{WHATSAPP_BASE_URL}/send-confirmed-order-manual",
                json=payload,
                timeout=WHATSAPP_TIMEOUT
            )
            response.raise_for_status()
            
            response_data = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            
            return {
                "status": "WhatsApp order creation notification sent successfully",
                "order_id": order_id,
                "phone": clean_phone,
                "dev_mode": False,
                "whatsapp_response_code": response.status_code,
                "whatsapp_response": response_data
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"WhatsApp HTTP Error {e.response.status_code}: {e.response.text}"
        print(f"❌ WhatsApp order creation error: {error_msg}")
        return {
            "status": "Failed to send WhatsApp order creation notification",
            "error": error_msg,
            "order_id": order_id,
            "phone": customer_phone,
            "whatsapp_response_code": e.response.status_code
        }
    except httpx.RequestError as e:
        error_msg = f"WhatsApp Connection Error: {str(e)}"
        print(f"❌ WhatsApp order creation connection error: {error_msg}")
        return {
            "status": "Failed to connect to WhatsApp backend",
            "error": error_msg,
            "order_id": order_id,
            "phone": customer_phone
        }


async def send_order_cancellation_whatsapp(customer_phone: str, order_id: str, business_id: str) -> Dict[str, Any]:
    """
    Send WhatsApp notification when order is cancelled
    
    Args:
        customer_phone: Customer's phone number (with country code, no "+")
        order_id: Order ID being cancelled
        business_id: Business identifier
    
    Returns:
        Dict with WhatsApp sending result
    """
    try:
        # Normalize phone number for WhatsApp (E.164 format with +)
        clean_phone = normalize_phone_for_whatsapp(customer_phone)
        
        # Extract restaurant name from business configuration
        try:
            business_info = get_business_info(business_id)
            restaurant_name = business_info.get("name", "RestauranteS")
        except Exception as e:
            print(f"⚠️ Warning: Could not get business name for {business_id}: {str(e)}")
            restaurant_name = "Restaurante"  # Fallback name
        
        payload = {
            "to_phone_number": clean_phone,
            "restaurant_name": restaurant_name,
            "order_id": order_id,
            "new_status": "cancelled"  # Must use English status for WhatsApp backend
        }
        
        print(f"📱 Sending order cancellation WhatsApp: {order_id}")
        print(f"📱 Customer Phone: {clean_phone} (normalized from: {customer_phone})")
        print(f"📱 WhatsApp Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE_WHATSAPP:
            print("--- DEV MODE: WhatsApp NOT sent ---")
            return {
                "status": "DEV MODE: WhatsApp NOT sent (development mode)",
                "order_id": order_id,
                "phone": clean_phone,
                "dev_mode": True,
                "whatsapp_response_code": "DEV_MODE_SIMULATED"
            }
        
        # Use the actual LiveKit WhatsApp backend endpoint
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{WHATSAPP_BASE_URL}/send-order-status-change",
                json=payload,
                timeout=WHATSAPP_TIMEOUT
            )
            response.raise_for_status()
            
            response_data = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            
            return {
                "status": "WhatsApp order cancellation notification sent successfully",
                "order_id": order_id,
                "phone": clean_phone,
                "dev_mode": False,
                "whatsapp_response_code": response.status_code,
                "whatsapp_response": response_data
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"WhatsApp HTTP Error {e.response.status_code}: {e.response.text}"
        print(f"❌ WhatsApp order cancellation error: {error_msg}")
        return {
            "status": "Failed to send WhatsApp order cancellation notification",
            "error": error_msg,
            "order_id": order_id,
            "phone": customer_phone,
            "whatsapp_response_code": e.response.status_code
        }
    except httpx.RequestError as e:
        error_msg = f"WhatsApp Connection Error: {str(e)}"
        print(f"❌ WhatsApp order cancellation connection error: {error_msg}")
        return {
            "status": "Failed to connect to WhatsApp backend",
            "error": error_msg,
            "order_id": order_id,
            "phone": customer_phone
        }


async def send_order_status_update_whatsapp(customer_phone: str, order_id: str, status: str, business_id: str) -> Dict[str, Any]:
    """
    Send WhatsApp notification when order status changes
    
    Args:
        customer_phone: Customer's phone number (with country code, no "+")
        order_id: Order ID being updated
        status: New order status (ready, sent, delivered, etc.)
        business_id: Business identifier
    
    Returns:
        Dict with WhatsApp sending result
    """
    try:
        # Normalize phone number for WhatsApp (E.164 format with +)
        clean_phone = normalize_phone_for_whatsapp(customer_phone)
        
        # Extract restaurant name from business configuration
        try:
            business_info = get_business_info(business_id)
            restaurant_name = business_info.get("name", "Restaurant")
        except Exception as e:
            print(f"⚠️ Warning: Could not get business name for {business_id}: {str(e)}")
            restaurant_name = "Restaurant"  # Fallback name
        
        # Ensure we send English statuses to WhatsApp backend
        # The backend handles Spanish translation internally
        valid_statuses = ["accept", "deny", "ready", "sent", "delivered", "cancelled"]
        
        # Use the status as-is if it's valid, otherwise keep original
        english_status = status.lower() if status.lower() in valid_statuses else status
        
        payload = {
            "to_phone_number": clean_phone,
            "restaurant_name": restaurant_name,
            "order_id": order_id,
            "new_status": english_status  # Must use English status for WhatsApp backend
        }
        
        print(f"📱 Sending order status update WhatsApp: {order_id} -> {english_status}")
        print(f"📱 Customer Phone: {clean_phone} (normalized from: {customer_phone})")
        print(f"📱 WhatsApp Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE_WHATSAPP:
            print("--- DEV MODE: WhatsApp NOT sent ---")
            return {
                "status": "DEV MODE: WhatsApp NOT sent (development mode)",
                "order_id": order_id,
                "phone": clean_phone,
                "status": english_status,
                "dev_mode": True,
                "whatsapp_response_code": "DEV_MODE_SIMULATED"
            }
        
        # Use the actual LiveKit WhatsApp backend endpoint
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{WHATSAPP_BASE_URL}/send-order-status-change",
                json=payload,
                timeout=WHATSAPP_TIMEOUT
            )
            response.raise_for_status()
            
            response_data = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            
            return {
                "status": "WhatsApp order status update notification sent successfully",
                "order_id": order_id,
                "phone": clean_phone,
                "status": english_status,
                "dev_mode": False,
                "whatsapp_response_code": response.status_code,
                "whatsapp_response": response_data
            }
            
    except httpx.HTTPStatusError as e:
        error_msg = f"WhatsApp HTTP Error {e.response.status_code}: {e.response.text}"
        print(f"❌ WhatsApp order status update error: {error_msg}")
        return {
            "status": "Failed to send WhatsApp order status update notification",
            "error": error_msg,
            "order_id": order_id,
            "phone": customer_phone,
            "status": status,
            "whatsapp_response_code": e.response.status_code
        }
    except httpx.RequestError as e:
        error_msg = f"WhatsApp Connection Error: {str(e)}"
        print(f"❌ WhatsApp order status update connection error: {error_msg}")
        return {
            "status": "Failed to connect to WhatsApp backend",
            "error": error_msg,
            "order_id": order_id,
            "phone": customer_phone,
            "status": status
        }
