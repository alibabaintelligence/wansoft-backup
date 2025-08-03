# main.py
import httpx
import json
import os
import uuid
from fastapi import FastAPI, HTTPException, Body
from typing import Dict, Any, List
from datetime import datetime, timezone, timedelta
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


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for Fly.io monitoring"""
    return {
        "status": "healthy",
        "timestamp": get_mexico_time().isoformat(),
        "service": "Wansoft Integration API"
    }


@app.post("/", tags=["Debug"])
async def debug_post(data: Dict = Body(...)):
    """Debug endpoint that prints and returns the received data"""
    print(f"Received POST data: {json.dumps(data, indent=2)}")
    return {"received": data}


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
# Ejemplo para PICKUP (order_type: "2" - por defecto)
{
  "order_id": "ORDER-ID",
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
  "status": "pending", 
  "order_type": "2",  // Opcional: "0"=restaurante, "1"=takeaway, "2"=pickup, "3"=delivery, "4"=catering, "5"=delivery alternativo
  "notes": "Extra chimi por favor"
}

# Ejemplo para DELIVERY (order_type: "3") - REQUIERE campos de dirección
{
  "order_id": "ORDER-ID",
  "customer": { 
    "name": "Cliente de Prueba Final", 
    "phone": "5599998888",
    "email": "cliente@email.com",  // Opcional
    "street": "Av. Insurgentes Sur",
    "exterior_number": "1234",     // REQUERIDO para delivery
    "interior_number": "Apto 5",   // Opcional
    "suburb": "Del Valle",         // REQUERIDO para delivery
    "municipality": "Benito Juárez", // REQUERIDO para delivery
    "zipcode": "03100"             // REQUERIDO para delivery
  },
  "items": [...],
  "summary": { "subtotal": 209.0, "total": 209.0, "items_count": 3 },
  "status": "pending", 
  "order_type": "3",  // Delivery
  "shipping_charge": 25.00,  // Opcional para delivery
  "notes": "Extra chimi por favor"
}
"""
# order types
# 0: comer en el restaurante
# 2: recoger
# 3: domicilio
# 5: ecommerce


@app.post(
    "/crear-orden-wansoft/", tags=["Wansoft Integration"], response_model=Dict[str, Any]
)
async def crear_orden_directo(agent_order: Dict = Body(...)):
    # print(f"Received order: {json.dumps(agent_order, indent=2)}")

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
        order_id = f"RIKOMX-{str(uuid.uuid4())[:10]}"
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
        # TODO: Add actual shipping charge to the payload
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
