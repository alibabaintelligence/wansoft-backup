# Complete Testing Guide - Wansoft Integration

## Overview

This guide provides complete curl commands and payloads for testing all endpoints in the Wansoft integration system.

## Base Configuration

```bash
# API Base URL (adjust for your environment)
API_BASE_URL="https://todoempanadas-wansoft.fly.dev/"
```

# available business_id
```json
"7a993b817eab405c9233eeb86047a077": {
        "name": "Todo Empanadas Magma Towers",
        "store_id": "6561",
        "password": "...",
        "branch_code": "RIKOMX AGENTE",
        "api_url": "https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook"
}
```

---

## Order Types Reference

| Type | Code | Description | Requirements |
|------|------|-------------|--------------|
| Restaurant | `"0"` | Dine-in at restaurant | None |
| Takeaway | `"1"` | Take away from restaurant | None |
| **Pickup** | `"2"` | Customer picks up (DEFAULT) | None |
| **Delivery** | `"3"` | Standard delivery | Address required |
| Catering | `"4"` | Catering service | None |
| Delivery Alt | `"5"` | Alternative delivery | Address required |

---

## Order Status Reference

| Status | From Wansoft | To WhatsApp | Spanish Display | When Used |
|--------|--------------|-------------|-----------------|-----------|
| `accept` | - | `"accept"` | Confirmado | Order creation |
| `deny` | `"Deny"` | `"deny"` | Rechazado | Order rejected |
| `ready` | `"Ready"` | `"ready"` | Listo | Order ready |
| `sent` | `"Sent"` | `"sent"` | Enviado | Out for delivery |
| `delivered` | `"Delivered"` | `"delivered"` | Entregado | Order delivered |
| `cancelled` | - | `"cancelled"` | Cancelado | Order cancellation |

---

## 1. ORDER CREATION TESTS

### ⭐ WORKING COMBO EXAMPLE (Reference)

This is the **actual working payload** that successfully processes combos:

```json
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "send_whatsapp": true,
  "agent_order": {
    "order_type": "2",
    "notes": "",
    "shipping_charge": 0.00,
    "items": [
      {
        "item_id": "combo_con_todo",
        "quantity": 1,
        "modifiers": ["soda:sprite"],
        "combo_components": [
          {
            "name": "Carne Tradicional",
            "empanada_id": "carne_tradicional",
            "type": "empanada"
          },
          {
            "name": "Empapizza", 
            "empanada_id": "empapizza",
            "type": "empanada"
          }
        ],
        "price": 139.0
      }
    ],
    "summary": {
      "subtotal": 139.0,
      "total": 139.0
    },
    "customer": {
      "name": "José Rodríguez",
      "phone": "+528116056082"
    }
  }
}
```

**Key differences from old format:**
- ✅ `modifiers` array for drinks: `["soda:sprite"]`
- ✅ `combo_components` with proper structure
- ✅ `empanada_id` matches actual product IDs in mappers
- ✅ `type` field for each component
- ✅ `name` field for display purposes

**WhatsApp Backend Payload:**
```json
{
  "to_phone_number": "+528116056082",
  "restaurant_name": "Todo Empanadas Magma Towers",
  "order_id": "RIKO-XXXXXXXX",
  "customer_name": "José Rodríguez",
  "items_text": "1× Combo Con Todo\n  - Carne Tradicional\n  - Empapizza",
  "total": 139.0,
  "order_type": "pickup"
}
```

### Test 1A: Pickup Order (Simple)

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/crear-orden-wansoft/" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "send_whatsapp": true,
    "agent_order": {
      "order_type": "2",
      "customer": {
        "name": "Juan Pérez",
        "phone": "+5218342870544",
        "email": "juan@example.com"
      },
      "items": [
        {
          "item_id": "empanada_carne",
          "quantity": 3,
          "price": 45.0
        },
        {
          "item_id": "coca_cola_sin_azucar",
          "quantity": 1,
          "price": 25.0
        }
      ],
      "summary": {
        "subtotal": 70.0,
        "tax": 0.0,
        "total": 70.0
      },
      "notes": "Sin cebolla en las empanadas"
    }
  }'
```

### Test 1B: Pickup Order (With Combo)

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/crear-orden-wansoft/" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "send_whatsapp": true,
    "agent_order": {
      "order_type": "2",
      "notes": "",
      "shipping_charge": 0.00,
      "items": [
        {
          "item_id": "combo_con_todo",
          "quantity": 1,
          "modifiers": ["soda:sprite"],
          "combo_components": [
            {
              "name": "Carne Tradicional",
              "empanada_id": "carne_tradicional",
              "type": "empanada"
            },
            {
              "name": "Empapizza", 
              "empanada_id": "empapizza",
              "type": "empanada"
            }
          ],
          "price": 139.0
        }
      ],
      "summary": {
        "subtotal": 139.0,
        "total": 139.0
      },
      "customer": {
        "name": "José Rodríguez",
        "phone": "+528116056082"
      }
    }
  }'
```

### Test 2A: Delivery Order (Complete Address)

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/crear-orden-wansoft/" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "send_whatsapp": true,
    "agent_order": {
      "order_type": "3",
      "shipping_charge": 30.0,
      "customer": {
        "name": "Carlos López",
        "phone": "+5218342870544",
        "email": "carlos@example.com",
        "street": "Av. Insurgentes Sur",
        "exterior_number": "1234",
        "interior_number": "5A",
        "suburb": "Del Valle",
        "municipality": "Benito Juárez",
        "zipcode": "03100",
        "sketch": "Entre Félix Cuevas y Parroquia"
      },
      "items": [
        {
          "item_id": "empanada_pollo",
          "quantity": 4,
          "price": 60.0
        },
        {
          "item_id": "empanada_jamon_queso",
          "quantity": 2,
          "price": 35.0
        },
        {
          "item_id": "coca_cola",
          "quantity": 2,
          "price": 50.0
        }
      ],
      "summary": {
        "subtotal": 145.0,
        "tax": 0.0,
        "shipping": 30.0,
        "total": 175.0
      },
      "notes": "Tocar el timbre, casa azul"
    }
  }'
```

### Test 2B: Delivery Order (Minimum Address)

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/crear-orden-wansoft/" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "send_whatsapp": true,
    "agent_order": {
      "order_type": "3",
      "shipping_charge": 25.0,
      "customer": {
        "name": "José Martínez",
        "phone": "+5218342870544",
        "email": "jose@example.com",
        "street": "Calle Reforma",
        "exterior_number": "456",
        "suburb": "Centro",
        "municipality": "Cuauhtémoc",
        "zipcode": "06000"
      },
      "items": [
        {
          "item_id": "promocion_media_docena",
          "quantity": 1,
          "price": 120.0,
          "combo_components": [
            {
              "name": "Carne Tradicional",
              "empanada_id": "carne_tradicional",
              "type": "empanada"
            },
            {
              "name": "Carne Tradicional",
              "empanada_id": "carne_tradicional",
              "type": "empanada"
            },
            {
              "name": "Queso con Queso",
              "empanada_id": "queso_con_queso",
              "type": "empanada"
            },
            {
              "name": "Queso con Queso",
              "empanada_id": "queso_con_queso",
              "type": "empanada"
            },
            {
              "name": "Pollo",
              "empanada_id": "pollo",
              "type": "empanada"
            },
            {
              "name": "Pollo",
              "empanada_id": "pollo",
              "type": "empanada"
            }
          ]
        }
      ],
      "summary": {
        "subtotal": 120.0,
        "tax": 0.0,
        "shipping": 25.0,
        "total": 145.0
      },
      "notes": "Edificio blanco, portero conoce"
    }
  }'
```

---

## 2. ORDER CANCELLATION TESTS

### Test: Cancel Order

```bash
# Replace ORDER_ID with actual order ID from creation (e.g., RIKO-a1b2c3d4e)
curl -X POST "https://todoempanadas-wansoft.fly.dev/cancelar-orden-wansoft/" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "order_id": "RIKO-XXXXXXXX",
    "customer_phone": "+5218342870544",
    "send_whatsapp": true
  }'
```

### Test: Cancel Order Without WhatsApp

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/cancelar-orden-wansoft/" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "order_id": "RIKO-XXXXXXXX",
    "customer_phone": "+5218342870544",
    "send_whatsapp": false
  }'
```

---

## 3. WANSOFT WEBHOOK TESTS

### Test 3A: Order Status Update - Accept

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/order_update" \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "",
    "client_secret": "",
    "store_id": "6561",
    "orden": "RIKO-XXXXXXXX",
    "estatus": "Accept",
    "reason": ""
  }'
```

### Test 3B: Order Status Update - Ready

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/order_update" \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "",
    "client_secret": "",
    "store_id": "6561",
    "orden": "RIKO-XXXXXXXX",
    "estatus": "Ready",
    "reason": ""
  }'
```

### Test 3C: Order Status Update - Sent (Delivery)

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/order_update" \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "",
    "client_secret": "",
    "store_id": "6561",
    "orden": "RIKO-XXXXXXXX",
    "estatus": "Sent",
    "reason": ""
  }'
```

### Test 3D: Order Status Update - Delivered

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/order_update" \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "",
    "client_secret": "",
    "store_id": "6561",
    "orden": "RIKO-XXXXXXXX",
    "estatus": "Delivered",
    "reason": ""
  }'
```

### Test 3E: Order Status Update - Deny (Rejection)

```bash
curl -X POST "https://todoempanadas-wansoft.fly.dev/order_update" \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "",
    "client_secret": "",
    "store_id": "6561",
    "orden": "RIKO-XXXXXXXX",
    "estatus": "Deny",
    "reason": "No hay inventario de empanadas de carne"
  }'
```

### Test 3F: Menu Item Status Update (Deactivate)

```bash
# Note: This webhook is sent by Wansoft TO your root endpoint (/)
# status: 2 = deactivated (apagado) - item is unavailable
curl -X POST "https://todoempanadas-wansoft.fly.dev/" \
  -H "Content-Type: application/json" \
  -d '{
    "app_item_id": "empanada_carne",
    "status": 2,
    "integrationStoreId": "6561"
  }'
```

### Test 3G: Menu Item Status Update (Activate)

```bash
# Note: This webhook is sent by Wansoft TO your root endpoint (/)
# status: 1 = activated (encendido) - item is available
curl -X POST "https://todoempanadas-wansoft.fly.dev/" \
  -H "Content-Type: application/json" \
  -d '{
    "app_item_id": "empanada_carne",
    "status": 1,
    "integrationStoreId": "6561"
  }'
```

---

## 4. HEALTH CHECK & INFO ENDPOINTS

### Health Check

```bash
curl -X GET "https://todoempanadas-wansoft.fly.dev/health"
```

### Root Endpoint

```bash
curl -X GET "https://todoempanadas-wansoft.fly.dev/"
```

---

## FLOW SUMMARIES

### Order Creation Flow

```mermaid
graph LR
    A[Client Request] --> B[Your Backend]
    B --> C[Wansoft API<br/>POST order]
    B --> D[AWS Backend<br/>Store order]
    B --> E[WhatsApp Backend<br/>/send-confirmed-order-manual]
    E --> F[WhatsApp Agent<br/>Webhook: accept status]
    E --> G[Customer<br/>WhatsApp message]
```

**Data sent to each service:**

1. **Wansoft**: Full order with translated product codes, customer info, payment details
2. **AWS**: Order ID, full payload, customer phone, business ID
3. **WhatsApp**: Customer phone, restaurant name, order ID, customer name, items text, total, order type
4. **WhatsApp Agent**: Receives `"accept"` status to enable order tracking

### Order Cancellation Flow

```mermaid
graph LR
    A[Cancel Request] --> B[Your Backend]
    B --> C[Wansoft API<br/>OrderCancel event]
    B --> D[AWS Backend<br/>Update status]
    B --> E[WhatsApp Backend<br/>/send-order-status-change]
    E --> F[WhatsApp Agent<br/>Webhook: cancelled status]
    E --> G[Customer<br/>WhatsApp message]
```

**Data sent to each service:**

1. **Wansoft**: Order ID with `"OrderCancel"` event
2. **AWS**: Order ID marked as cancelled
3. **WhatsApp**: Customer phone, restaurant name, order ID, status: `"cancelled"`
4. **WhatsApp Agent**: Receives `"cancelled"` status to mark order as cancelled

### Status Update Flow (from Wansoft)

```mermaid
graph LR
    A[Wansoft Webhook] --> B[Your Backend<br/>/order_update]
    B --> C[AWS Backend<br/>Update status]
    C --> D[Retrieve phone]
    D --> E[WhatsApp Backend<br/>/send-order-status-change]
    E --> F[WhatsApp Agent<br/>Webhook: new status]
    E --> G[Customer<br/>WhatsApp message]
```

**Status transformations:**

1. **From Wansoft**: `"Accept"`, `"Ready"`, `"Sent"`, `"Delivered"`, `"Deny"` (capitalized)
2. **Your Backend**: Converts to lowercase: `"accept"`, `"ready"`, `"sent"`, `"delivered"`, `"deny"`
3. **To WhatsApp**: Sends lowercase English status
4. **WhatsApp Backend**: Translates to Spanish for customer messages

### Menu Item Status Flow

```mermaid
graph LR
    A[Wansoft Webhook] --> B[Your Backend<br/>Root endpoint]
    B --> C[AWS Backend<br/>Update item availability]
```

**Status values:**
- `status: 1` = Item activated (available)
- `status: 2` = Item deactivated (unavailable)

---

## Testing Checklist

### Order Creation
- [ ] Pickup order without address
- [ ] Delivery order with complete address
- [ ] Order with combo items
- [ ] Order with simple items
- [ ] Verify WhatsApp message received
- [ ] Check AWS storage
- [ ] Confirm Wansoft received order

### Order Cancellation
- [ ] Cancel existing order
- [ ] Verify WhatsApp cancellation message
- [ ] Check AWS status update
- [ ] Confirm Wansoft cancellation

### Status Updates
- [ ] Test each status: Accept, Ready, Sent, Delivered, Deny
- [ ] Verify WhatsApp notifications for each
- [ ] Check AWS status updates
- [ ] Test with different business IDs

### Menu Updates
- [ ] Deactivate item (status: 2)
- [ ] Activate item (status: 1)
- [ ] Verify AWS menu updates

### Error Cases
- [ ] Missing required fields for delivery
- [ ] Invalid business ID
- [ ] Invalid product IDs
- [ ] Network timeout handling

---

## Environment Variables Required

```bash
# Wansoft Integration
DEV_MODE_WANSOFT=false
DEV_MODE_WHATSAPP=false

# AWS Configuration
AWS_API_URL=https://your-aws-backend.com
AWS_API_KEY=your-aws-api-key

# WhatsApp Backend
WHATSAPP_BASE_URL=https://livekit-whatsapp-backend.fly.dev

# Logging
AGENT_LOGGING_ENABLED=true
```

---

## Notes

1. **Order IDs**: Generated automatically as `RIKO-XXXXXXXXX` format
2. **Phone Numbers**: Must include country code with or without "+" (e.g., "+5218342870544" or "5218342870544")
3. **Business IDs**: Must match configured businesses in `business_config.py`
4. **DEV_MODE**: When enabled, calls to Wansoft/WhatsApp are simulated but AWS calls still execute
5. **Webhooks**: Save to JSON files in `webhooks/` directory for debugging
6. **Orders**: Save to JSON files in `orders/` directory for tracking

## ⚠️ Important: Combo Component Mapping

**For combos to work properly, ensure your `empanada_id` values match the actual product IDs in your mappers:**

```python
# In app/mappers.py - these must exist:
ID_MAPPING = {
    "carne_tradicional": "EIN007",      # ✅ This exists
    "empapizza": "ALIMENTOS",           # ✅ This exists
    "queso_con_queso": "EIN003",       # ✅ This exists
    # ... other products
}

PRODUCT_TO_MODIFIER_MAPPING = {
    "carne_tradicional": "MA007",       # ✅ This exists
    "empapizza": "MA018",               # ✅ This exists
    "queso_con_queso": "MA003",        # ✅ This exists
    # ... other mappings
}
```

**If you get "Componente de combo no mapeado a MODIFICADOR" errors, check that your `empanada_id` values exist in both mapping dictionaries.**