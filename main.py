# main.py
import httpx
import json
import os
from fastapi import FastAPI, HTTPException, Body
from typing import Dict, Any, List
from datetime import datetime
import random

app = FastAPI(
    title="Traductor: Output Agente a Wansoft (Todo Empanadas)",
    description="Recibe órdenes como diccionarios, las traduce y las envía.",
    version="0.0.1",
)

WANSOFT_STORE_ID = "6410"
WANSOFT_PASSWORD = "7aGCA237AD"
WANSOFT_API_URL = "https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook"
WANSOFT_BRANCH_CODE = "RIKOMX AGENTE"

# File to store orders
ORDERS_FILE = "orders.json"

def save_order_to_file(order_data: Dict[str, Any]) -> None:
    """Save order to JSON file with timestamp"""
    orders = load_orders_from_file()
    
    # Add timestamp if not present
    if "timestamp" not in order_data:
        order_data["timestamp"] = datetime.now().isoformat()
    
    # Add unique ID if not present
    if "id" not in order_data:
        order_data["id"] = f"order_{len(orders) + 1}_{int(datetime.now().timestamp())}"
    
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

@app.get("/", tags=["Status"])
async def root():
    return {"message": "Wansoft Integration API (Simplified) is running!"}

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

"""
{
  "order_id": "ORDER-ID",
  "timestamp": "2025-01-21T12:00:00.000000",
  "customer": { "name": "Cliente de Prueba Final", "phone": "5599998888" },
  "items": [
    {
      "item_id": "combo_con_todo", "quantity": 1, "modifiers": ["soda:sprite"], "price": 139.0,
      "combo_components": [
        { "name": "Carne Picante", "empanada_id": "carne_picante", "type": "empanada" },
        { "name": "Empapizza", "empanada_id": "empapizza", "type": "empanada" },
        { "name": "Sprite", "modifier_type": "soda", "modifier_option": "sprite", "type": "modifier" }
      ]
    },
    { "item_id": "alfajores", "quantity": 2, "modifiers": [], "price": 70.0 }
  ],
  "summary": { "subtotal": 209.0, "total": 209.0, "items_count": 3 },
  "status": "pending", "order_type": "pickup", "notes": "Extra chimi por favor"
}
"""

@app.post(
    "/crear-orden-wansoft/", tags=["Wansoft Integration"], response_model=Dict[str, Any]
)
async def crear_orden_directo(agent_order: Dict = Body(...)):
    print(f"Received order: {json.dumps(agent_order, indent=2)}")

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

            is_combo = item["item_id"] in ["combo_con_todo", "combo_goleador"]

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
                        errors.append(f"Componente de combo no mapeado a MODIFICADOR: {component['name']}")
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
        
        now = datetime.now()
        order_id = f"RIKOMX-{agent_order['customer']['name'].split(' ')[0]}-{now.strftime('%Y/%m/%dT%H:%M:%S')}"
        print(f"Order ID to Wansoft: {order_id}")

        # --- Assemble Final Wansoft Payload (as a dictionary) ---
        final_payload = {
            "Integration_StoreId": WANSOFT_STORE_ID,
            "Integration_Password": WANSOFT_PASSWORD,
            "order": {
                "order_id": order_id,
                "event": "OrderNew",
                "branch_code": WANSOFT_BRANCH_CODE,
                "tax_rate": "0",
                "shipping_charge": "0.00",  # Always pickup
                "discount": "0.00",
                "subtotal": f"{agent_order['summary']['subtotal']:.2f}",
                "total": f"{agent_order['summary']['total']:.2f}",
                "order_date": now.strftime('%Y-%m-%dT%H:%M:%S'),
                "delivery_date": now.strftime('%Y-%m-%dT%H:%M:%S'),
                "table_number": "0",
                "pos_user": "0",
                "order_type": "0",  # Always pickup, 3 and 5 are delivery
                "command": wansoft_commands,
                "payments": {
                    "quantity": f"{agent_order['summary']['total']:.2f}",
                    "payment_form_code": "RIKOMX-EFECTIVO",
                    "buck_change": "0.00",
                },
                "customer": {
                    "name": agent_order["customer"]["name"],
                    "email": "",
                    "phone_number": agent_order["customer"]["phone"],
                    "street": "",
                    "interior_number": "",
                    "exterior_number": "",
                    "suburb": "",
                    "sketch": "",
                    "municipality": "",
                    "zipcode": "",
                },
            },
        }

        async with httpx.AsyncClient() as client:
            print("--- [SIMPLIFIED] Payload a enviar a Wansoft ---")
            print(json.dumps(final_payload, indent=2))
            response = await client.post(
                WANSOFT_API_URL, json=final_payload, timeout=30.0
            )
            response.raise_for_status()
            save_order_to_file(final_payload)
            return {
                "status": "Orden traducida y enviada exitosamente a Wansoft.",
                "agent_order_id": order_id,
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
