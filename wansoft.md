# 🍽️ Wansoft API Integration Guide

> **Complete integration documentation for Wansoft POS system**  
> This document outlines the key API interactions for the Wansoft integration. It covers sending orders and cancellations to Wansoft, and receiving status updates from Wansoft via webhooks.

---

## 📤 1. Sending Data to Wansoft

All requests to create or cancel orders are sent to the same Wansoft endpoint. The action is determined by the `event` field in the JSON payload.

### 🔗 Endpoint Information
- **URL:** `https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook`
- **Method:** `POST`
- **Authentication:** Provided via `Integration_StoreId` and `Integration_Password` in the request body

---

### 📋 1.1 Order Creation

To send a new order, set `order.event` to `"OrderNew"`.

#### 📊 Response Patterns
- **✅ 200 OK:** The request was received successfully and is queued for processing. This is not a confirmation that the order was accepted.
- **❌ 500 Internal Server Error:** The request failed due to invalid credentials or a malformed JSON.

> **⚠️ Important:** The final status (Accept or Deny) will be sent asynchronously to your order status webhook.

#### 📝 JSON Structure (POST Body)

```json
{
  "Integration_StoreId": "YOUR_STORE_ID",
  "Integration_Password": "YOUR_PASSWORD",
  "order": {
    "order_id": "YOUR_UNIQUE_ORDER_ID",
    "event": "OrderNew",
    "branch_code": "STORE_BRANCH_CODE",
    "tax_rate": "16.00",
    "shipping_charge": "25.00",
    "discount": "0.00",
    "subtotal": "155.00",
    "total": "180.00",
    "order_date": "2023-10-27T10:00:00",
    "delivery_date": "2023-10-27T10:35:00",
    "order_type": "5",
    "special_instructions": "Extra napkins please.",
    "command": [
      {
        "quantity": 1,
        "size_id": 7,
        "unit_price": 155.00,
        "product_code": "HAMRBXx",
        "description": "HAMBURGUESA CON QUESO",
        "total": 155.00,
        "comments": "sin tomate",
        "complementaries": [
          {
            "quantity": 1,
            "unit_price": 10.00,
            "product_code": "BONELESS01",
            "description": "CON BONELESS",
            "total": 10.00
          }
        ],
        "discounts": null
      }
    ],
    "payments": {
      "quantity": 180.00,
      "payment_form_code": "Efectivo",
      "buck_change": "200.00",
      "tips": "15.00"
    },
    "customer": {
      "name": "Ernesto Grijaldo",
      "email": "customer@email.com",
      "phone_number": "8123456789",
      "street": "Blv Antonio L rodriguez",
      "exterior_number": "3000",
      "suburb": "staMaria",
      "municipality": "SanPedro",
      "zipcode": "64650"
    }
  }
}
```
### ❌ 1.2 Order Cancellation

To cancel an existing order, set `order.event` to `"OrderCancel"`.

#### 📊 Response Patterns
- **✅ 200 OK:** The cancellation request was received successfully. This does not confirm the cancellation was successful, only that the request was valid.
- **❌ 500 Internal Server Error:** The request failed due to invalid credentials or a malformed JSON.

#### 📝 JSON Structure (POST Body)

```json
{
  "Integration_StoreId": "YOUR_STORE_ID",
  "Integration_Password": "YOUR_PASSWORD",
  "order": {
    "order_id": "THE_ID_OF_THE_ORDER_TO_CANCEL",
    "event": "OrderCancel"
  }
}
```
---

## 📥 2. Receiving Data from Wansoft (Webhooks)

Wansoft will send POST requests to your configured endpoints when certain events occur.

---

### 📊 2.1 Estatus de Órdenes

Wansoft will notify you when an order is accepted or rejected.

#### 🔗 Endpoint Information
- **Your Endpoint:** `https://todoempanadas-wansoft.fly.dev/order_update`
- **Trigger:** An order's status changes to Accepted or Rejected

#### 📝 Webhook JSON Structure

```json
{
  "client_id": "YOUR_CLIENT_ID_FROM_WANSOFT_PORTAL",
  "client_secret": "YOUR_CLIENT_SECRET_FROM_WANSOFT_PORTAL",
  "store_id": "YOUR_STORE_ID",
  "orden": "THE_ORDER_ID_BEING_UPDATED",
  "estatus": "Accept", // "Accept"/"Deny"/"Ready"/"Sent"/"Delivered"
  "reason": "" // Contains the reason for rejection if estatus is "Deny"
}
```

#### 📋 Status Values
- **`"Accept"`** - Order accepted
- **`"Deny"`** - Order rejected
- **`"Ready"`** - Order ready for pickup/delivery
- **`"Sent"`** - Order sent out
- **`"Delivered"`** - Order delivered
### 🔄 2.2 Apagado/Encendido de Platillos

Wansoft will notify you when a menu item's availability changes.

#### 🔗 Endpoint Information
- **Your Endpoint:** `https://todoempanadas-wansoft.fly.dev`
- **Trigger:** A user enables or disables a specific item in the Wansoft portal

#### 📝 Webhook JSON Structure

```json
{
  "app_item_id": "PRODUCT_SKU_OR_ID",
  "status": 2,
  "integrationStoreId": "YOUR_STORE_ID"
}
```

#### 📋 Status Values
- **`1`** - Item is activated (encendido) ✅
- **`2`** - Item is deactivated (apagado) ❌

### 📋 2.3 Actualización de Menú

Wansoft will send the entire menu structure when it is updated.

#### 🔗 Endpoint Information
- **Your Endpoint:** `https://todoempanadas-wansoft.fly.dev/menu_updates`
- **Trigger:** 5 minutes after a change is made to the menu in the Wansoft portal

#### 📝 Webhook JSON Structure

> **⚠️ Note:** This is a large object containing the entire menu. The top-level structure is as follows:

```json
{
  "client_id": "YOUR_CLIENT_ID",
  "client_secret": "YOUR_CLIENT_SECRET",
  "store_id": "YOUR_STORE_ID",
  "menu": {
    "categories": [
      {
        "category_id": "42",
        "category_name": "REFRESCOS",
        "sorting_position": 0,
        "image_url": "..."
      }
    ],
    "items": [
      {
        "item_id": "RE",
        "category_id": "42",
        "item_name": "REFRESCO",
        // ... many more fields including size_price, level_with_modifiers, etc.
      }
    ]
  }
  // The full structure also includes payment_forms and schedule at the top level.
}
```

#### 📊 Menu Structure Components
- **`categories`** - Array of menu categories with IDs, names, and sorting
- **`items`** - Array of menu items with detailed information
- **`payment_forms`** - Available payment methods
- **`schedule`** - Store operating hours and availability
### 🏪 2.4 Apagado/Encendido de Tienda

#### 🔗 Endpoint Information
- **Your Endpoint:** `https://todoempanadas-wansoft.fly.dev/store_update`

> **⚠️ Important Note:** The provided documentation does not describe a webhook for store-level status changes (turning the entire store on/off). It only details the webhook for individual items (platillos). Please confirm this functionality with your Wansoft contact, as your endpoint may not receive any data for this event based on the current documentation.

---

## 🎯 Summary

This integration guide covers all the essential webhook endpoints and data structures for the Wansoft POS system:

1. **📤 Sending Orders** - Create and cancel orders via API
2. **📥 Receiving Updates** - Get real-time notifications for:
   - Order status changes
   - Menu item availability
   - Complete menu updates
   - Store status (if available)

All webhook examples and JSON structures have been preserved exactly as provided in the original documentation.
