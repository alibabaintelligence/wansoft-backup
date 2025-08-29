# 📋 Wansoft Orders - Complete API Documentation

## 🎯 Overview

This document covers the complete order flow in the Wansoft integration service, including:
- **Order Creation**: Agent-initiated order creation
- **Order Cancellation**: Agent-initiated order cancellation  
- **Order Status Updates**: Wansoft-initiated webhook processing

---

## 🚀 **1. ORDER CREATION FLOW**

### **Endpoint**
```
POST /crear-orden-wansoft/
```

### **Request Format**
```json
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "send_whatsapp": true,
  "agent_order": {
    "order_type": "2",
    "notes": "Bien doraditas",
    "shipping_charge": 0.00,
    "items": [
      {
        "item_id": "combo_con_todo",
        "quantity": 1,
        "price": 139.0,
        "combo_components": [
          {
            "name": "Carne Picante",
            "empanada_id": "carne_picante",
            "type": "empanada"
          },
          {
            "name": "Empapizza",
            "empanada_id": "empapizza",
            "type": "empanada"
          },
          {
            "name": "Sprite",
            "modifier_type": "soda",
            "modifier_option": "sprite",
            "type": "modifier"
          }
        ]
      },
      {
        "item_id": "alfajores",
        "quantity": 2,
        "price": 70.0,
        "combo_components": []
      }
    ],
    "summary": {
      "subtotal": 209.0,
      "total": 209.0
    },
    "customer": {
      "name": "Juan Prueba",
      "phone": "+528342870544"
    }
  }
}
```

### **Processing Steps**

#### **1. Validation & Translation**
- Validates `business_id` exists
- Maps product IDs to Wansoft codes
- Generates order ID: `RIKO-{uuid}` (e.g., `RIKO-a1b2c3d4e`)
- Translates agent format to Wansoft format

#### **2. Wansoft API Call**
**Endpoint**: `POST https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook`

**Payload**:
```json
{
  "Integration_StoreId": "6561",
  "Integration_Password": "7vK40384F4",
  "order": {
    "order_id": "RIKO-a1b2c3d4e",
    "event": "OrderNew",
    "branch_code": "RIKOMX AGENTE",
    "tax_rate": "0",
    "shipping_charge": "0.00",
    "discount": "0.00",
    "subtotal": "209.00",
    "total": "209.00",
    "order_date": "2025-01-21T14:30:52",
    "delivery_date": "2025-01-21T14:30:52",
    "table_number": "0",
    "pos_user": "0",
    "order_type": "2",
    "command": [
      {
        "quantity": "1",
        "size_Id": "1",
        "unit_price": "139.00",
        "product_code": "COM001",
        "description": "Combo Con Todo",
        "subtotal": "139.00",
        "total": "139.00",
        "comments": "Bien doraditas",
        "complementaries": [
          {
            "quantity": "1",
            "unit_price": "0.00",
            "product_code": "MA012",
            "description": "Carne Picante",
            "total": "0.00"
          },
          {
            "quantity": "1",
            "unit_price": "0.00",
            "product_code": "MA004",
            "description": "Empapizza",
            "total": "0.00"
          },
          {
            "quantity": "1",
            "unit_price": "0.00",
            "product_code": "SODA001",
            "description": "Sprite",
            "total": "0.00"
          }
        ],
        "discounts": {
          "total_discount": "0.00",
          "discount_reason": ""
        }
      },
      {
        "quantity": "2",
        "size_Id": "1",
        "unit_price": "35.00",
        "product_code": "ALF001",
        "description": "Alfajores",
        "subtotal": "70.00",
        "total": "70.00",
        "comments": "Bien doraditas",
        "complementaries": [],
        "discounts": {
          "total_discount": "0.00",
          "discount_reason": ""
        }
      }
    ],
    "payments": {
      "quantity": "209.00",
      "payment_form_code": "RIKOMX-EFECTIVO",
      "buck_change": "0.00"
    },
    "customer": {
      "name": "Juan Prueba",
      "email": "",
      "phone_number": "8342870544",
      "street": "",
      "interior_number": "",
      "exterior_number": "",
      "suburb": "",
      "sketch": "",
      "municipality": "",
      "zipcode": ""
    }
  }
}
```

#### **3. AWS API Call**
**When**: After successful Wansoft order creation
**Endpoint**: `POST http://admin-view-2080478908.us-east-1.elb.amazonaws.com/api/v1/orders`

**Payload**:
```json
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "customer_phone": 528342870544,
  "external_id": "RIKO-a1b2c3d4e",
  "content": { /* full Wansoft payload above */ }
}
```

### **Response**
```json
{
  "status": "Orden traducida y enviada exitosamente a Wansoft.",
  "agent_order_id": "RIKO-a1b2c3d4e",
  "dev_mode": false,
  "wansoft_response_code": 200,
  "aws_result": {
    "status": "Order sent to AWS successfully",
    "order_id": "RIKO-a1b2c3d4e",
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "dev_mode": false,
    "aws_response_code": 200
  },
  "whatsapp_result": {
    "status": "WhatsApp order creation notification sent successfully",
    "order_id": "RIKO-a1b2c3d4e",
    "phone": "528342870544",
    "dev_mode": false,
    "whatsapp_response_code": 200
  },
  "errors": []
}
```

---

## ❌ **2. ORDER CANCELLATION FLOW**

### **Endpoint**
```
POST /cancelar-orden-wansoft/
```

### **Request Format**
```json
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "order_id": "RIKO-a1b2c3d4e",
  "customer_phone": "+528342870544",
  "send_whatsapp": true
}
```

### **Processing Steps**

#### **1. Validation**
- Validates `business_id` exists
- Checks `order_id` is provided

#### **2. Wansoft API Call**
**Endpoint**: `POST https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook`

**Payload**:
```json
{
  "Integration_StoreId": "6561",
  "Integration_Password": "7vK40384F4",
  "order": {
    "order_id": "RIKO-a1b2c3d4e",
    "event": "OrderCancel"
  }
}
```

#### **3. AWS API Call**
**When**: After successful Wansoft cancellation
**Endpoint**: `PUT http://admin-view-2080478908.us-east-1.elb.amazonaws.com/api/v1/orders/RIKO-a1b2c3d4e`

**Payload**:
```json
{
  "status": "cancelled"
}
```

### **Response**
```json
{
  "status": "Orden cancelada exitosamente en Wansoft.",
  "order_id": "RIKO-a1b2c3d4e",
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "dev_mode": false,
  "wansoft_response_code": 200,
  "aws_result": {
    "status": "Order cancelled in AWS successfully",
    "order_id": "RIKO-a1b2c3d4e",
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "dev_mode": false,
    "aws_response_code": 200
  },
  "whatsapp_result": {
    "status": "WhatsApp order cancellation notification sent successfully",
    "order_id": "RIKO-a1b2c3d4e",
    "phone": "528342870544",
    "dev_mode": false,
    "whatsapp_response_code": 200
  }
}
```

---

## 🔄 **3. ORDER STATUS UPDATE WEBHOOK FLOW**

### **Endpoint**
```
POST /order_update
```

### **Request Format (from Wansoft)**
```json
{
  "client_id": "YOUR_CLIENT_ID_FROM_WANSOFT_PORTAL",
  "client_secret": "YOUR_CLIENT_SECRET_FROM_WANSOFT_PORTAL",
  "store_id": "6561",
  "orden": "RIKO-a1b2c3d4e",
  "estatus": "Ready",
  "reason": ""
}
```

### **Processing Steps**

#### **1. Webhook Processing**
- Maps `store_id: "6561"` → `business_id: "7a993b817eab405c9233eeb86047a077"`
- Extracts order details and status
- Normalizes status to lowercase

#### **2. AWS API Call**
**When**: Immediately when webhook is received
**Endpoint**: `PUT http://admin-view-2080478908.us-east-1.elb.amazonaws.com/api/v1/orders/RIKO-a1b2c3d4e`

**Payload**:
```json
{
  "status": "ready"
}
```

### **Response**
```json
{
  "received": {
    "client_id": "YOUR_CLIENT_ID_FROM_WANSOFT_PORTAL",
    "client_secret": "YOUR_CLIENT_SECRET_FROM_WANSOFT_PORTAL",
    "store_id": "6561",
    "orden": "RIKO-a1b2c3d4e",
    "estatus": "Ready",
    "reason": ""
  },
  "processed": {
    "order_id": "RIKO-a1b2c3d4e",
    "status": "ready",
    "reason": "",
    "processed_at": "2025-01-21T14:30:52.123456",
    "wansoft_store_id": "6561",
    "business_id": "7a993b817eab405c9233eeb86047a077"
  },
  "aws_result": {
    "status": "Order status updated in AWS successfully",
    "order_id": "RIKO-a1b2c3d4e",
    "new_status": "ready",
    "business_id": "7a993b817eab405c9233eeb86047a077",
    "dev_mode": false,
    "aws_response_code": 200
  },
  "status": "Order status webhook processed successfully",
  "timestamp": "2025-01-21T14:30:52.123456"
}
```

---

## 📊 **4. STATUS VALUES & MAPPING**

### **Wansoft Status Values**
- `"Accept"` - Order accepted
- `"Deny"` - Order rejected
- `"Ready"` - Order ready for pickup/delivery
- `"Sent"` - Order sent out
- `"Delivered"` - Order delivered

### **AWS Status Values**
- `"accept"` - Normalized to lowercase
- `"deny"` - Normalized to lowercase
- `"ready"` - Normalized to lowercase
- `"sent"` - Normalized to lowercase
- `"delivered"` - Normalized to lowercase

---

## 🔑 **5. KEY MAPPINGS**

### **Business Mapping**
- `store_id: "6561"` ↔ `business_id: "7a993b817eab405c9233eeb86047a077"`

### **Product Code Mapping**
- `"combo_con_todo"` → `"COM001"`
- `"alfajores"` → `"ALF001"`
- `"carne_picante"` → `"MA012"`
- `"empapizza"` → `"MA004"`
- `"soda:sprite"` → `"SODA001"`

### **Phone Number Processing**
- **Input**: `"+528342870544"` (string with "+")
- **Output**: `528342870544` (integer, no quotes, no "+")

---

## 📝 **6. ORDER TYPES**

| **Code** | **Type** | **Description** |
|----------|----------|-----------------|
| `"0"` | Restaurant | Dine-in orders |
| `"1"` | Takeaway | Takeaway orders |
| `"2"` | Pickup | Pickup orders (default) |
| `"3"` | Delivery | Delivery orders |
| `"4"` | Catering | Catering orders |
| `"5"` | Alternative Delivery | Alternative delivery method |

---

## 🚨 **7. ERROR HANDLING**

### **Validation Errors**
- Missing `business_id`
- Invalid order structure
- Missing required fields for delivery orders
- Product mapping failures

### **Wansoft Errors**
- HTTP status errors
- Connection timeouts
- Invalid credentials

### **AWS Errors**
- HTTP status errors
- Connection failures
- Invalid payload format

All errors are logged and returned in the response, but don't prevent successful operations from completing.

---

## 📱 **8. WHATSAPP INTEGRATION**

### **WhatsApp Notifications**
The service automatically sends WhatsApp notifications to customers for:
- **Order Creation**: Confirmation with order details using LiveKit WhatsApp backend
- **Order Cancellation**: Cancellation notification via status change
- **Order Status Updates**: Real-time status change notifications

### **Configuration**
- **Environment Variable**: `WHATSAPP_BASE_URL` (default: "https://livekit-whatsapp-backend.fly.dev")
- **Dev Mode**: Respects `DEV_MODE` setting for testing
- **Optional Field**: `send_whatsapp` at root level (default: `true`)

### **LiveKit WhatsApp Backend Endpoints**
- **Order Creation**: `POST /send-confirmed-order-manual`
- **Order Cancellation**: `POST /send-order-status-change` (status: "Cancelado")
- **Status Updates**: `POST /send-order-status-change`

### **WhatsApp Payload Structures**

#### **Order Creation**
```json
{
  "to_phone_number": "+528342870544",
  "restaurant_name": "Todo Empanadas",
  "order_id": "RIKO-a1b2c3d4e",
  "items_text": "1× Combo Con Todo — $139.00\n2× Alfajores — $70.00",
  "total": 209.0,
  "order_type": "pickup"
}
```

#### **Order Status Changes & Cancellation**
```json
{
  "to_phone_number": "+528342870544",
  "restaurant_name": "Todo Empanadas",
  "order_id": "RIKO-a1b2c3d4e",
  "new_status": "Listo para Recoger"
}
```

### **Status Mapping**
Wansoft statuses are automatically mapped to customer-friendly Spanish messages:
- `"accept"` → `"Confirmado"`
- `"ready"` → `"Listo para Recoger"`
- `"sent"` → `"En Camino"`
- `"delivered"` → `"Entregado"`
- `"cancelled"` → `"Cancelado"`

---

## 📋 **9. COMPLETE FLOW SUMMARY**

```
Agent Request → Validate → Translate → Wansoft API → AWS API → WhatsApp → Response
     ↓              ↓          ↓          ↓          ↓         ↓         ↓
  business_id   business_id  Wansoft   Wansoft   AWS      WhatsApp  Combined
  + order      validation   format    response  sync     notify    results
```

**Key Points:**
- All successful Wansoft operations trigger AWS sync
- WhatsApp notifications are sent automatically (configurable)
- Phone numbers are automatically cleaned and converted to integers
- Order IDs are generated in format: `RIKO-{uuid}`
- Status updates are processed in real-time via webhooks
- Business mapping happens automatically for all operations
