# wansoft_orders.py
"""
Wansoft order processing module

Handles:
- Order creation and translation to Wansoft format
- Order cancellation
- Product ID mappings
- Wansoft API communication
"""

import httpx
import json
import os
import uuid
from typing import Dict, Any, List
from fastapi import HTTPException

from .mappers import ID_MAPPING, PRODUCT_TO_MODIFIER_MAPPING, SODA_MODIFIER_MAPPING
from .file_operations import get_mexico_time, save_order_to_file
from .aws_client import send_order_to_aws, cancel_order_in_aws, extract_customer_phone_from_order
from .business_config import get_business_credentials
from .whatsapp_backend import send_order_creation_whatsapp, send_order_cancellation_whatsapp
from .phone_utils import normalize_phone_for_wansoft


# Dev mode - controls whether orders are actually sent to Wansoft
DEV_MODE_WANSOFT = os.getenv("DEV_MODE_WANSOFT", "false").lower() == "true"


async def crear_orden_wansoft(business_id: str, agent_order: Dict[str, Any], send_whatsapp: bool = True) -> Dict[str, Any]:
    """
    Create and send order to Wansoft
    
    Args:
        business_id: Business identifier to get correct Wansoft credentials
        agent_order: Order data in agent format
        send_whatsapp: Whether to send WhatsApp notification (default: True)
    
    Translates agent order format to Wansoft format and sends to their API.
    Respects DEV_MODE_WANSOFT setting for testing.
    """
    try:
        # Get business-specific Wansoft credentials
        credentials = get_business_credentials(business_id)
        wansoft_store_id = credentials["store_id"]
        wansoft_password = credentials["password"]
        wansoft_api_url = credentials["api_url"]
        wansoft_branch_code = credentials["branch_code"]
        
        print(f"📋 Processing order for business: {business_id}")
        print(f"📋 Using Wansoft Store ID: {wansoft_store_id}")
        
        # --- Translation Logic (working with dictionaries) ---
        wansoft_commands = []
        errors = []
        
        for item in agent_order["items"]:
            wansoft_product_code = ID_MAPPING.get(item["item_id"])
            if not wansoft_product_code:
                errors.append(f"ID de producto no mapeado: {item['item_id']}")
                continue

            wansoft_complementaries = []

            is_combo = item["item_id"] in ["combo_con_todo", "combo_goleador", "promocion_media_docena", "promocion_12x10"]

            if is_combo and item.get("combo_components"):
                for component in item["combo_components"]:
                    comp_code = None
                    if component["type"] == "empanada":
                        comp_code = PRODUCT_TO_MODIFIER_MAPPING.get(
                            component["empanada_id"]
                        )
                    elif component["type"] == "modifier":
                        comp_code = SODA_MODIFIER_MAPPING.get(
                            f"{component['modifier_type']}:{component['modifier_option']}"
                        )

                    if not comp_code:
                        errors.append(
                            f"Componente de combo no mapeado a MODIFICADOR: {component['name']}")
                        continue

                    wansoft_complementaries.append(
                        {
                            "quantity": "1",
                            "unit_price": "0.00",
                            "product_code": comp_code,
                            "description": component["name"],
                            "total": "0.00",
                        }
                    )

            command = {
                "quantity": str(item["quantity"]),
                "size_Id": "1",  # Hardcoded default, as it's not used
                "unit_price": f"{item['price'] / item['quantity']:.2f}",
                "product_code": wansoft_product_code,
                "description": item["item_id"].replace("_", " ").title(),
                "subtotal": f"{item['price']:.2f}",
                "total": f"{item['price']:.2f}",
                "comments": agent_order.get("notes", ""),
                "complementaries": wansoft_complementaries,
                "discounts": {"total_discount": "0.00", "discount_reason": ""},
            }
            wansoft_commands.append(command)
            
        order_id = f"RIKO-{str(uuid.uuid4())[:9]}"
        print(f"Order ID to Wansoft: {order_id}")

        # Get order_type from payload or use default "2" (pickup)
        order_type = agent_order.get("order_type", "2")
        if order_type not in ["0", "1", "2", "3", "4", "5"]:
            order_type = "2"
        print(f"Order type: {order_type}")

        # Validate delivery orders require address fields
        is_delivery = order_type in ["3", "5"]  # Delivery types
        if is_delivery:
            customer = agent_order.get("customer", {})
            required_fields = ["street", "exterior_number",
                               "suburb", "municipality", "zipcode"]
            missing_fields = [
                field for field in required_fields if not customer.get(field)]
            if missing_fields:
                raise HTTPException(
                    status_code=400,
                    detail=f"Para órdenes de delivery, los siguientes campos son requeridos: {', '.join(missing_fields)}"
                )

        # Get shipping charge (string int) (optional for delivery, 0 for pickup)
        shipping_charge = "0.00"
        if is_delivery:
            shipping_charge = str(agent_order.get("shipping_charge", 0.00))

        now = get_mexico_time()

        final_payload = {
            "Integration_StoreId": wansoft_store_id,
            "Integration_Password": wansoft_password,
            "order": {
                "order_id": order_id,
                "event": "OrderNew",
                "branch_code": wansoft_branch_code,
                "tax_rate": "0",
                "shipping_charge": shipping_charge,
                "discount": "0.00",
                "subtotal": f"{agent_order['summary']['subtotal']:.2f}",
                "total": f"{agent_order['summary']['total']:.2f}",
                "order_date": now.strftime('%Y-%m-%dT%H:%M:%S'),
                "delivery_date": now.strftime('%Y-%m-%dT%H:%M:%S'),
                "table_number": "0",
                "pos_user": "0",
                # Type 0=restaurante, 1=takeaway, 2=pickup, 3=delivery, 4=catering, 5=delivery alternativo
                "order_type": str(order_type),
                "command": wansoft_commands,
                "customer": {
                    "name": agent_order["customer"]["name"],
                    "email": agent_order["customer"].get("email", ""),
                    "phone_number": normalize_phone_for_wansoft(agent_order["customer"]["phone"]),
                    "street": agent_order["customer"].get("street", ""),
                    "interior_number": agent_order["customer"].get("interior_number", ""),
                    "exterior_number": agent_order["customer"].get("exterior_number", ""),
                    "suburb": agent_order["customer"].get("suburb", ""),
                    "sketch": agent_order["customer"].get("sketch", ""),
                    "municipality": agent_order["customer"].get("municipality", ""),
                    "zipcode": agent_order["customer"].get("zipcode", ""),
                },
            },
        }

        print("--- [SIMPLIFIED] Payload a enviar a Wansoft ---")
        print(json.dumps(final_payload, indent=2))
        
        # Always save the order for debugging/tracking
        save_order_to_file(final_payload)
        
        # Extract customer phone for AWS and WhatsApp
        customer_phone = extract_customer_phone_from_order(agent_order)
        
        # Initialize whatsapp_result
        whatsapp_result = None
        
        if send_whatsapp:
            print(f"📱 Sending WhatsApp notification for order: {order_id}")
            whatsapp_result = await send_order_creation_whatsapp(
                customer_phone, 
                order_id, 
                agent_order, 
                business_id
            )
        else:
            print(f"📱 WhatsApp notification skipped for order: {order_id}")
            whatsapp_result = {
                "status": "WhatsApp notification skipped",
                "order_id": order_id,
                "note": "send_whatsapp parameter was false"
            }
        
        if DEV_MODE_WANSOFT:
            print("--- DEV MODE: Orden NO enviada a Wansoft ---")
            # Still send to AWS in dev mode to test AWS integration
            aws_result = await send_order_to_aws(order_id, final_payload, customer_phone, business_id)
            
            return {
                "status": "DEV MODE: Orden traducida pero NO enviada a Wansoft (modo desarrollo).",
                "agent_order_id": order_id,
                "dev_mode": True,
                "wansoft_response_code": "DEV_MODE_SIMULATED",
                "aws_result": aws_result,
                "whatsapp_result": whatsapp_result,
                "errors": errors,
            }
        else:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    wansoft_api_url, json=final_payload, timeout=30.0
                )
                response.raise_for_status()
                
                # Send to AWS after successful Wansoft order creation
                aws_result = await send_order_to_aws(order_id, final_payload, customer_phone, business_id)
                
                return {
                    "status": "Orden traducida y enviada exitosamente a Wansoft.",
                    "agent_order_id": order_id,
                    "dev_mode": False,
                    "wansoft_response_code": response.status_code,
                    "aws_result": aws_result,
                    "whatsapp_result": whatsapp_result,
                    "errors": errors,
                }

    except KeyError as e:
        # Ensure whatsapp_result is defined even in error cases
        if 'whatsapp_result' not in locals():
            whatsapp_result = {
                "status": "WhatsApp notification failed due to order processing error",
                "order_id": "unknown",
                "error": f"Missing key: {e}"
            }
        
        raise HTTPException(
            status_code=400,
            detail=f"Falta una clave requerida en el JSON de la orden: {e}",
        )
    except httpx.HTTPStatusError as e:
        # Ensure whatsapp_result is defined even in error cases
        if 'whatsapp_result' not in locals():
            whatsapp_result = {
                "status": "WhatsApp notification failed due to Wansoft error",
                "order_id": "unknown",
                "error": f"Wansoft HTTP error: {e.response.status_code}"
            }
        
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Error de Wansoft: {e.response.status_code}. Respuesta: {e.response.text}",
        )
    except httpx.RequestError as e:
        # Ensure whatsapp_result is defined even in error cases
        if 'whatsapp_result' not in locals():
            whatsapp_result = {
                "status": "WhatsApp notification failed due to connection error",
                "order_id": "unknown",
                "error": f"Connection error: {str(e)}"
            }
        
        raise HTTPException(
            status_code=503, detail=f"Error de conexión con Wansoft: {str(e)}"
        )


async def cancelar_orden_wansoft(business_id: str, order_id: str, customer_phone: str, send_whatsapp: bool = True) -> Dict[str, Any]:
    """
    Cancel order in Wansoft
    
    Args:
        business_id: Business identifier to get correct Wansoft credentials
        order_id: ID of the order to cancel
        customer_phone: Customer's phone number (with country code, no "+")
        send_whatsapp: Whether to send WhatsApp notification (default: True)
    
    Sends cancellation request to Wansoft API
    """
    try:
        # Get business-specific Wansoft credentials
        credentials = get_business_credentials(business_id)
        wansoft_store_id = credentials["store_id"]
        wansoft_password = credentials["password"]
        wansoft_api_url = credentials["api_url"]
        
        print(f"📋 Cancelling order for business: {business_id}")
        print(f"📋 Using Wansoft Store ID: {wansoft_store_id}")
        
        cancel_payload = {
            "Integration_StoreId": wansoft_store_id,
            "Integration_Password": wansoft_password,
            "order": {
                "order_id": order_id,
                "event": "OrderCancel"
            }
        }

        print("--- [CANCEL] Payload a enviar a Wansoft ---")
        print(json.dumps(cancel_payload, indent=2))
        
        # Check if WhatsApp notification should be sent
        whatsapp_result = None
        
        if send_whatsapp:
            print(f"📱 Sending WhatsApp cancellation notification for order: {order_id}")
            whatsapp_result = await send_order_cancellation_whatsapp(
                customer_phone, 
                order_id, 
                business_id
            )
        else:
            print(f"📱 WhatsApp cancellation notification skipped for order: {order_id}")
            whatsapp_result = {
                "status": "WhatsApp cancellation notification skipped",
                "order_id": order_id,
                "note": "send_whatsapp parameter was false"
            }
        
        if DEV_MODE_WANSOFT:
            print("--- DEV MODE: Cancelación NO enviada a Wansoft ---")
            # Still cancel in AWS in dev mode to test AWS integration
            aws_result = await cancel_order_in_aws(order_id, business_id)
            
            return {
                "status": "DEV MODE: Cancelación NO enviada a Wansoft (modo desarrollo).",
                "order_id": order_id,
                "business_id": business_id,
                "dev_mode": True,
                "wansoft_response_code": "DEV_MODE_SIMULATED",
                "aws_result": aws_result,
                "whatsapp_result": whatsapp_result,
            }
        else:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    wansoft_api_url, json=cancel_payload, timeout=30.0
                )
                response.raise_for_status()
                
                # Cancel in AWS after successful Wansoft cancellation
                aws_result = await cancel_order_in_aws(order_id, business_id)
                
                return {
                    "status": "Orden cancelada exitosamente en Wansoft.",
                    "order_id": order_id,
                    "business_id": business_id,
                    "dev_mode": False,
                    "wansoft_response_code": response.status_code,
                    "aws_result": aws_result,
                    "whatsapp_result": whatsapp_result,
                }

    except httpx.HTTPStatusError as e:
        # Ensure whatsapp_result is defined even in error cases
        if 'whatsapp_result' not in locals():
            whatsapp_result = {
                "status": "WhatsApp cancellation notification failed due to Wansoft error",
                "order_id": order_id,
                "error": f"Wansoft HTTP error: {e.response.status_code}"
            }
        
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Error de Wansoft al cancelar: {e.response.status_code}. Respuesta: {e.response.text}",
        )
    except httpx.RequestError as e:
        # Ensure whatsapp_result is defined even in error cases
        if 'whatsapp_result' not in locals():
            whatsapp_result = {
                "status": "WhatsApp cancellation notification failed due to connection error",
                "order_id": order_id,
                "error": f"Connection error: {str(e)}"
            }
        
        raise HTTPException(
            status_code=503, detail=f"Error de conexión con Wansoft al cancelar: {str(e)}"
        )
