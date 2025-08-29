import httpx
import json
import os
from typing import Dict, Any, Optional
from fastapi import HTTPException

# WhatsApp Backend Configuration
WHATSAPP_BASE_URL = os.getenv("WHATSAPP_BASE_URL", "https://livekit-whatsapp-backend.fly.dev")
WHATSAPP_TIMEOUT = 30.0

# Dev mode - controls whether calls are actually sent to WhatsApp backend
DEV_MODE = os.getenv("DEV_MODE", "false").lower() == "true"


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
        # Clean phone number - remove any non-digit characters and ensure E.164 format
        clean_phone = ''.join(filter(str.isdigit, customer_phone))
        if not clean_phone.startswith('+'):
            clean_phone = f"+{clean_phone}"
        
        # Extract restaurant name from business_id (you might want to map this properly)
        restaurant_name = "Todo Empanadas"  # TODO: Map business_id to restaurant name
        
        # Build items text from order details
        items_text = ""
        for item in order_details.get("items", []):
            quantity = item.get("quantity", 1)
            item_name = item.get("item_id", "Unknown Item").replace("_", " ").title()
            price = item.get("price", 0.0)
            items_text += f"{quantity}× {item_name} — ${price:.2f}\n"
        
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
        
        payload = {
            "to_phone_number": clean_phone,
            "restaurant_name": restaurant_name,
            "order_id": order_id,
            "items_text": items_text.strip(),
            "total": order_details.get("summary", {}).get("total", 0.0),
            "order_type": order_type_text
        }
        
        print(f"📱 Sending order creation WhatsApp: {order_id}")
        print(f"📱 Customer Phone: {clean_phone}")
        print(f"📱 WhatsApp Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE:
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
        # Clean phone number - remove any non-digit characters and ensure E.164 format
        clean_phone = ''.join(filter(str.isdigit, customer_phone))
        if not clean_phone.startswith('+'):
            clean_phone = f"+{clean_phone}"
        
        # Extract restaurant name from business_id (you might want to map this properly)
        restaurant_name = "Todo Empanadas"  # TODO: Map business_id to restaurant name
        
        payload = {
            "to_phone_number": clean_phone,
            "restaurant_name": restaurant_name,
            "order_id": order_id,
            "new_status": "Cancelado"
        }
        
        print(f"📱 Sending order cancellation WhatsApp: {order_id}")
        print(f"📱 Customer Phone: {clean_phone}")
        print(f"📱 WhatsApp Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE:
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
        # Clean phone number - remove any non-digit characters and ensure E.164 format
        clean_phone = ''.join(filter(str.isdigit, customer_phone))
        if not clean_phone.startswith('+'):
            clean_phone = f"+{clean_phone}"
        
        # Extract restaurant name from business_id (you might want to map this properly)
        restaurant_name = "Todo Empanadas"  # TODO: Map business_id to restaurant name
        
        # Map Wansoft statuses to Spanish customer-friendly statuses
        status_mapping = {
            "accept": "Confirmado",
            "deny": "Rechazado", 
            "ready": "Listo para Recoger",
            "sent": "En Camino",
            "delivered": "Entregado",
            "cancelled": "Cancelado"
        }
        
        customer_status = status_mapping.get(status.lower(), status.title())
        
        payload = {
            "to_phone_number": clean_phone,
            "restaurant_name": restaurant_name,
            "order_id": order_id,
            "new_status": customer_status
        }
        
        print(f"📱 Sending order status update WhatsApp: {order_id} -> {customer_status}")
        print(f"📱 Customer Phone: {clean_phone}")
        print(f"📱 WhatsApp Payload: {json.dumps(payload, indent=2)}")
        
        if DEV_MODE:
            print("--- DEV MODE: WhatsApp NOT sent ---")
            return {
                "status": "DEV MODE: WhatsApp NOT sent (development mode)",
                "order_id": order_id,
                "phone": clean_phone,
                "status": customer_status,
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
                "status": customer_status,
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
