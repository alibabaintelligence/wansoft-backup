# Wansoft Webhooks Documentation

This document provides comprehensive information about the webhook endpoints that receive data from Wansoft, including their formats, triggers, and processing logic.

## Overview

The Wansoft Integration API receives webhooks from Wansoft at different endpoints to handle various types of updates:
- Order status changes
- Menu item availability changes  
- Full menu updates
- Store status updates

## Webhook Endpoints

### 1. Root Endpoint - Menu Item Status Updates

**Endpoint:** `POST /`  
**Purpose:** Handles menu item availability changes (on/off status)  
**Trigger:** When a user enables or disables a specific menu item in the Wansoft portal

#### Webhook Format
```json
{
  "app_item_id": "PRODUCT_SKU_OR_ID",
  "status": 2,
  "integrationStoreId": "YOUR_STORE_ID"
}
```

#### Field Descriptions
- `app_item_id` (string): The product SKU or ID of the menu item
- `status` (integer): 
  - `1` = Item activated (encendido/available)
  - `2` = Item deactivated (apagado/unavailable)
- `integrationStoreId` (string): The Wansoft store ID

#### Processing
- Maps `integrationStoreId` to internal `business_id`
- Updates menu item status in AWS backend
- Saves webhook data for audit trail

---

### 2. Menu Updates Endpoint

**Endpoint:** `POST /menu_updates`  
**Purpose:** Receives complete menu structure updates  
**Trigger:** 5 minutes after any changes are made to the menu in the Wansoft portal

#### Webhook Format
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
        "image_url": "https://example.com/image.jpg"
      }
    ],
    "items": [
      {
        "item_id": "RE",
        "category_id": "42",
        "item_name": "REFRESCO",
        "short_desc": "",
        "long_desc": "Description of the item",
        "image_url": "https://example.com/item.jpg",
        "sorting_position": 0,
        "available": true,
        "size_price": [
          {
            "size_id": 1,
            "size_name": "Regular",
            "price": 3200,
            "sorting_position": 1
          }
        ],
        "level_with_modifiers": [
          {
            "level_modifier": {
              "level_modifier_id": "1",
              "level_modifier_name": "SIZE",
              "quantity_min_permitted": 1,
              "quantity_max_permitted": 1,
              "sorting_position": 1
            },
            "modifiers": [
              {
                "modifier_id": "MOD001",
                "modifier_name": "Small",
                "sorting_position": 0,
                "size_price": [
                  {
                    "size_id": 1,
                    "size_name": "Small",
                    "price": 0,
                    "sorting_position": 1
                  }
                ],
                "available": true
              }
            ]
          }
        ],
        "saucervisibility_info": null
      }
    ]
  },
  "payment_forms": [
    {
      "payment_id": 1,
      "payment_code": "EFECTIVO",
      "name": "Efectivo"
    }
  ],
  "schedule": [
    {
      "day_of_week": "monday",
      "start_time": "10:00:00",
      "end_time": "23:00:00"
    }
  ]
}
```

#### Field Descriptions
- `client_id` (string): Wansoft client ID for authentication
- `client_secret` (string): Wansoft client secret for authentication
- `store_id` (string): The Wansoft store ID
- `menu` (object): Complete menu structure containing:
  - `categories`: Array of menu categories with IDs, names, and images
  - `items`: Array of menu items with full details including modifiers and pricing
- `payment_forms`: Available payment methods
- `schedule`: Store operating hours by day of week

#### Processing
- Maps `store_id` to internal `business_id`
- Updates complete menu in AWS backend
- Processes categories, items, modifiers, payment forms, and schedule
- Saves webhook data for audit trail

---

### 3. Order Status Updates Endpoint

**Endpoint:** `POST /order_update`  
**Purpose:** Receives order status change notifications  
**Trigger:** When an order's status changes (accepted, rejected, ready, sent, delivered)

#### Webhook Format
```json
{
  "client_id": "YOUR_CLIENT_ID_FROM_WANSOFT_PORTAL",
  "client_secret": "YOUR_CLIENT_SECRET_FROM_WANSOFT_PORTAL",
  "store_id": "YOUR_STORE_ID",
  "orden": "THE_ORDER_ID_BEING_UPDATED",
  "estatus": "Accept",
  "reason": ""
}
```

#### Field Descriptions
- `client_id` (string): Wansoft client ID for authentication
- `client_secret` (string): Wansoft client secret for authentication
- `store_id` (string): The Wansoft store ID
- `orden` (string): The order ID being updated
- `estatus` (string): New order status
  - `"Accept"` = Order accepted
  - `"Deny"` = Order rejected
  - `"Ready"` = Order ready for pickup/delivery
  - `"Sent"` = Order sent out
  - `"Delivered"` = Order delivered
- `reason` (string): Reason for rejection (only present when `estatus` is "Deny")

#### Processing
- Maps `store_id` to internal `business_id`
- Updates order status in AWS backend
- Retrieves customer phone number from AWS response
- Sends WhatsApp notification to customer about status change
- Saves webhook data with processing results

---

### 4. Store Updates Endpoint

**Endpoint:** `POST /store_update`  
**Purpose:** Receives store-wide status updates  
**Trigger:** When store-wide status changes occur (structure not fully documented)

#### Webhook Format
```json
{
  // Structure not fully documented by Wansoft
  // Currently processed generically
}
```

#### Processing
- Processes data generically since structure is undocumented
- Logs all received data for analysis
- Saves webhook data for audit trail
- Ready for future implementation when structure is clarified

---

## Webhook Processing Flow

### 1. Reception
- All webhooks are received at their respective endpoints
- Data is logged to console for debugging
- Timestamp is recorded in Mexico timezone

### 2. Business ID Mapping
- `store_id` from webhook is mapped to internal `business_id`
- Uses business configuration to find matching credentials
- Falls back to "unknown" if mapping not found

### 3. AWS Integration
- Order status updates → Updates order in AWS backend
- Menu item status → Updates item availability in AWS
- Menu updates → Updates complete menu in AWS
- Store updates → Currently no AWS integration (pending structure)

### 4. WhatsApp Notifications
- Order status changes trigger WhatsApp notifications to customers
- Uses customer phone number retrieved from AWS response
- Sends status updates in Spanish (handled by WhatsApp backend)

### 5. Data Persistence
- All webhooks are saved to local files for audit trail
- Includes original data, processing results, and timestamps
- Enables debugging and historical analysis

## Error Handling

### Missing Business Mapping
- If `store_id` cannot be mapped to `business_id`, processing continues with "unknown"
- Warning is logged for manual review
- Available business IDs are listed in logs

### AWS Integration Failures
- Errors are logged but don't stop webhook processing
- WhatsApp notifications may be skipped if customer phone unavailable
- Webhook data is still saved for manual review

### WhatsApp Notification Failures
- Connection errors are logged
- HTTP errors include response details
- Processing continues even if notifications fail

## Development Mode

When `DEV_MODE_WHATSAPP=true`:
- WhatsApp notifications are simulated (not sent)
- Returns success response with dev mode indicator
- Useful for testing without sending actual messages

## Monitoring and Debugging

### Log Patterns
- `📦 PROCESSING ORDER STATUS UPDATE` - Order status webhook
- `🍽️ PROCESSING MENU ITEM STATUS UPDATE` - Menu item status webhook  
- `📋 PROCESSING FULL MENU UPDATE` - Menu update webhook
- `🏪 PROCESSING STORE UPDATE` - Store update webhook
- `❌ Error processing` - Processing errors
- `⚠️ Warning` - Non-critical issues

### Webhook Storage
- All webhooks stored in local files with unique IDs
- Includes processing results and timestamps
- Accessible via `/webhooks` API endpoints

### Health Monitoring
- `/health` endpoint shows webhook processing status
- `/dev-status` shows current development mode settings
- `/status` provides overall system health

## Security Considerations

### Authentication
- Webhooks include `client_id` and `client_secret` for validation
- Store ID mapping provides additional security layer
- All webhook data is logged for audit purposes

### Data Validation
- Required fields are validated before processing
- Malformed data is logged but doesn't crash the system
- Business ID mapping prevents unauthorized store access

## Integration Notes

### Wansoft Configuration
- Webhook URLs must be configured in Wansoft portal
- Each endpoint serves a specific purpose
- Root endpoint (`/`) handles menu item status changes
- Dedicated endpoints for other webhook types

### AWS Backend Integration
- Order updates require customer phone retrieval
- Menu updates are comprehensive and large
- Item status updates are lightweight and frequent

### WhatsApp Integration
- Status updates sent in English (translated by WhatsApp backend)
- Customer phone numbers must be in E.164 format
- Notifications include restaurant name and order details

---

*Last updated: September 2025*
*API Version: 1.0.5*
