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

from .file_operations import get_mexico_time, save_order_to_file


# Wansoft API Configuration
WANSOFT_STORE_ID = "6561"
WANSOFT_PASSWORD = "7vK40384F4"
WANSOFT_API_URL = "https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook"
WANSOFT_BRANCH_CODE = "RIKOMX AGENTE"

# Dev mode - controls whether orders are actually sent to Wansoft
DEV_MODE = os.getenv("DEV_MODE", "false").lower() == "true"


# Product ID mappings
ID_MAPPING = {
    "acelga_con_queso": "EIN001",
    "carne_con_queso": "EIN003",
    "carne_dulce": "EIN004",
    "carne_picante": "EIN005",
    "carne_tradicional": "EIN007",
    "champiñones_con_queso": "EIN008",
    "chistorra_con_queso": "EIN009",
    "chorizo_argentino_con_queso": "EIN010",
    "empanada_quesolovers": "EMPAQLVS",
    "empapizza": "ALIMENTOS",
    "humita": "EIN012",
    "jamon_con_queso": "EIN013",
    "pepperonni_con_queso": "EIN015",
    "rajas_con_queso": "EIN016",
    "combo_con_todo": "COM001",
    "combo_goleador": "COM003",
    "papas_gauchas": "AD001",
    "ensalada_gaucha_chica": "ENS001",
    "ensalada_gaucha_mediana": "ENS002",
    "ensalada_gaucha_grande": "ENS003",
    "alfajores": "POS001",
    "cheesecake_de_membrillo": "POS002",
    "tiramisu": "POS003",
    "empanada_eugenio": "EMPAZ011",
    "lasana": "AD006",
    "empanada_keto": "EIN006",
    "promocion_media_docena": "PROM6E",
    "promocion_12x10": "PMR005",
    "aderezo_yogurt": "ADERESOYOGURT",
    "aderezo_aguacate": "ADEX004",
    "bolsa_chimi_picante": "ADEX008",
    "bolsa_chimichurri": "ADEX001",
    "bolsa_chipotle": "ADEX002",
}

PRODUCT_TO_MODIFIER_MAPPING = {
    "acelga_con_queso": "MA001",
    "carne_con_queso": "MA003",
    "carne_dulce": "MA004",
    "carne_picante": "MA005",
    "carne_tradicional": "MA007",
    "champiñones_con_queso": "MA008",
    "chistorra_con_queso": "MA009",
    "chorizo_argentino_con_queso": "MA010",
    "empapizza": "MA018",
    "humita": "MA012",
    "jamon_con_queso": "MA013",
    "pepperonni_con_queso": "MA015",
    "empanada_quesolovers": "MA014",
    "rajas_con_queso": "MA016",
    "papas_gauchas": "MA80",
    "ensalada_gaucha_chica": "MA081",
}

SODA_MODIFIER_MAPPING = {
    "soda:coca_cola": "MB001",
    "soda:coca_cola_light": "MB002",
    "soda:coca_cola_sin_azucar": "MB003",
    "soda:sprite": "MB007",
    "soda:fanta_naranja": "MB006",
    "soda:manzana": "MB005",
    "soda:agua_natural": "MB004",
    # "soda:agua_mineral": "MB009",
}


async def crear_orden_wansoft(agent_order: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create and send order to Wansoft
    
    Translates agent order format to Wansoft format and sends to their API
    Respects DEV_MODE setting for testing
    """
    try:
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
            
        order_id = f"RIKOMX-{str(uuid.uuid4())[:6]}"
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
            "Integration_StoreId": WANSOFT_STORE_ID,
            "Integration_Password": WANSOFT_PASSWORD,
            "order": {
                "order_id": order_id,
                "event": "OrderNew",
                "branch_code": WANSOFT_BRANCH_CODE,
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
                "payments": {
                    "quantity": f"{agent_order['summary']['total']:.2f}",
                    "payment_form_code": "RIKOMX-EFECTIVO",
                    "buck_change": "0.00",
                },
                "customer": {
                    "name": agent_order["customer"]["name"],
                    "email": agent_order["customer"].get("email", ""),
                    "phone_number": agent_order["customer"]["phone"],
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
        
        if DEV_MODE:
            print("--- DEV MODE: Orden NO enviada a Wansoft ---")
            return {
                "status": "DEV MODE: Orden traducida pero NO enviada a Wansoft (modo desarrollo).",
                "agent_order_id": order_id,
                "dev_mode": True,
                "wansoft_response_code": "DEV_MODE_SIMULATED",
                "errors": errors,
            }
        else:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    WANSOFT_API_URL, json=final_payload, timeout=30.0
                )
                response.raise_for_status()
                return {
                    "status": "Orden traducida y enviada exitosamente a Wansoft.",
                    "agent_order_id": order_id,
                    "dev_mode": False,
                    "wansoft_response_code": response.status_code,
                    "errors": errors,
                }

    except KeyError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Falta una clave requerida en el JSON de la orden: {e}",
        )
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Error de Wansoft: {e.response.status_code}. Respuesta: {e.response.text}",
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Error de conexión con Wansoft: {str(e)}"
        )


async def cancelar_orden_wansoft(order_id: str) -> Dict[str, Any]:
    """
    Cancel order in Wansoft
    
    Sends cancellation request to Wansoft API
    """
    try:
        cancel_payload = {
            "Integration_StoreId": WANSOFT_STORE_ID,
            "Integration_Password": WANSOFT_PASSWORD,
            "order": {
                "order_id": order_id,
                "event": "OrderCancel"
            }
        }

        print("--- [CANCEL] Payload a enviar a Wansoft ---")
        print(json.dumps(cancel_payload, indent=2))
        
        if DEV_MODE:
            print("--- DEV MODE: Cancelación NO enviada a Wansoft ---")
            return {
                "status": "DEV MODE: Cancelación NO enviada a Wansoft (modo desarrollo).",
                "order_id": order_id,
                "dev_mode": True,
                "wansoft_response_code": "DEV_MODE_SIMULATED",
            }
        else:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    WANSOFT_API_URL, json=cancel_payload, timeout=30.0
                )
                response.raise_for_status()
                return {
                    "status": "Orden cancelada exitosamente en Wansoft.",
                    "order_id": order_id,
                    "dev_mode": False,
                    "wansoft_response_code": response.status_code,
                }

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Error de Wansoft al cancelar: {e.response.status_code}. Respuesta: {e.response.text}",
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Error de conexión con Wansoft al cancelar: {str(e)}"
        )
