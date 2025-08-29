# Wansoft Integration API - TodoEmpanadas

A comprehensive FastAPI service that integrates with Wansoft POS system for TodoEmpanadas restaurant. This service handles bidirectional communication: sending orders to Wansoft and receiving webhooks for menu updates, order status changes, and item availability.

## Architecture Overview

This service acts as a **middleware/translator** between multiple systems:

```
AGENTS/CLIENTS → OUR SERVICE → WANSOFT POS
                      ↓
                  AWS BACKEND
```

### 🔄 **Data Flow Patterns**

#### **1. Agent-Initiated Orders (Outbound Chain)**
```
Agent → POST /crear-orden-wansoft/ → [Translate] → POST to Wansoft → POST to AWS
Agent → POST /cancelar-orden-wansoft/ → [Translate] → POST to Wansoft → POST to AWS
```

#### **2. Wansoft-Initiated Webhooks (Inbound Chain)**
```
Wansoft → POST /order_update → [Process + Map store_id] → POST to AWS
Wansoft → POST /menu_updates → [Process + Map store_id] → POST to AWS  
Wansoft → POST / (menu items) → [Process + Map store_id] → POST to AWS
Wansoft → POST /store_update → [Process + Map store_id] → (Store in webhooks.json)
```

### 🎯 **Core Responsibilities**

1. **Translation**: Agent format ↔ Wansoft format
2. **Business Mapping**: store_id (`6561`) ↔ business_id (`7a993b817eab405c9233eeb86047a077`)
3. **State Synchronization**: Keep AWS backend in sync with all Wansoft changes
4. **Error Handling**: Graceful failures that don't break workflows

## Configuration

### Environment Variables
- `DEV_MODE`: Set to `"true"` to prevent actual API calls to Wansoft (for testing)
- `AWS_BASE_URL`: Base URL for AWS backend API (default: "https://your-aws-backend.com")

### Wansoft Credentials
- Store ID: `6561`
- Branch Code: `RIKOMX AGENTE`
- API URL: `https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook`

## Local Development

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Run the server:**
```bash
python -m app.main
```

Or with uvicorn directly:
```bash
uvicorn app.main:app --reload
```

3. **Access the API:**
- API: http://localhost:8000
- Interactive Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

## Deployment

### Fly.io Deployment
1. Install flyctl
2. Login: `fly auth login`
3. Deploy: `fly deploy`

**Production URL**: https://todoempanadas-wansoft.fly.dev

## API Endpoints

### Health & Status
- `GET /` - Root health check
- `GET /health` - Detailed health status for monitoring
- `GET /status` - Service status including dev mode, order/webhook counts

## 📋 **Detailed Endpoint Flow Documentation**

### 🚀 **Agent-Initiated Endpoints (Outbound Chains)**

#### **Create Order Flow**
- **Endpoint**: `POST /crear-orden-wansoft/`
- **Trigger**: Agent wants to create a new order
- **Process**:
  1. **RECEIVE**: Agent request with business_id + order data
  2. **VALIDATE**: business_id exists, order structure is valid
  3. **TRANSLATE**: Agent format → Wansoft format
  4. **SEND TO WANSOFT**: `POST https://integra.wansoft.app/.../ThirdPartyWebhook`
  5. **SEND TO AWS**: `POST {AWS_BASE_URL}/send-order`
  6. **RESPOND**: Combined results from both systems

```json
// REQUEST (from Agent)
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "agent_order": { /* order data */ }
}

// OUTBOUND TO WANSOFT
{
  "Integration_StoreId": "6561",
  "Integration_Password": "7vK40384F4",
  "order": { /* translated order */ }
}

// OUTBOUND TO AWS  
{
  "order_id": "RIKOMX-abc123",
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "order": { /* full wansoft payload */ },
  "customer_phone": "1234567890"
}
```

#### **Cancel Order Flow**
- **Endpoint**: `POST /cancelar-orden-wansoft/`
- **Trigger**: Agent wants to cancel an existing order
- **Process**:
  1. **RECEIVE**: Agent request with business_id + order_id
  2. **VALIDATE**: business_id exists, order_id provided
  3. **SEND TO WANSOFT**: `POST https://integra.wansoft.app/.../ThirdPartyWebhook`
  4. **SEND TO AWS**: `POST {AWS_BASE_URL}/cancel-order`
  5. **RESPOND**: Combined results from both systems

```json
// REQUEST (from Agent)
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "order_id": "RIKOMX-abc123"
}

// OUTBOUND TO WANSOFT
{
  "Integration_StoreId": "6561", 
  "Integration_Password": "7vK40384F4",
  "order": { "order_id": "RIKOMX-abc123", "event": "OrderCancel" }
}

// OUTBOUND TO AWS
{
  "order_id": "RIKOMX-abc123",
  "business_id": "7a993b817eab405c9233eeb86047a077"
}
```

### 📥 **Wansoft-Initiated Endpoints (Inbound Chains)**

#### **Order Status Update Flow**
- **Endpoint**: `POST /order_update`
- **Trigger**: Wansoft accepts/rejects/updates an order
- **Process**:
  1. **RECEIVE**: Wansoft webhook with store_id + order status
  2. **MAP**: store_id `"6561"` → business_id `"7a993b817eab405c9233eeb86047a077"`
  3. **PROCESS**: Extract order_id, status, reason
  4. **SEND TO AWS**: `POST {AWS_BASE_URL}/update-order-status`
  5. **SAVE**: Store webhook in webhooks.json
  6. **RESPOND**: Processing confirmation

```json
// INBOUND (from Wansoft)
{
  "client_id": "YOUR_CLIENT_ID",
  "store_id": "6561",
  "orden": "RIKOMX-abc123",
  "estatus": "Accept", // Accept/Deny/Ready/Sent/Delivered
  "reason": "Rejection reason if denied"
}

// OUTBOUND TO AWS
{
  "order_id": "RIKOMX-abc123",
  "status": "accept",
  "business_id": "7a993b817eab405c9233eeb86047a077"
}
```

#### **Menu Update Flow**
- **Endpoint**: `POST /menu_updates`
- **Trigger**: Wansoft menu is updated (5 min after changes)
- **Process**:
  1. **RECEIVE**: Wansoft webhook with store_id + full menu
  2. **MAP**: store_id `"6561"` → business_id `"7a993b817eab405c9233eeb86047a077"`
  3. **PROCESS**: Extract menu structure, count items/categories
  4. **SEND TO AWS**: `POST {AWS_BASE_URL}/update-wansoft-menu`
  5. **SAVE**: Store webhook in webhooks.json
  6. **RESPOND**: Processing confirmation

```json
// INBOUND (from Wansoft)
{
  "client_id": "YOUR_CLIENT_ID",
  "store_id": "6561",
  "menu": {
    "categories": [...],
    "items": [...]
  },
  "payment_forms": [...],
  "schedule": [...]
}

// OUTBOUND TO AWS
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "menu": { /* full menu structure */ }
}
```

#### **Menu Item Status Flow**
- **Endpoint**: `POST /` (root)
- **Trigger**: Wansoft enables/disables individual menu item
- **Process**:
  1. **RECEIVE**: Wansoft webhook with integrationStoreId + item status
  2. **MAP**: store_id `"6561"` → business_id `"7a993b817eab405c9233eeb86047a077"`
  3. **PROCESS**: Extract item_id, availability status
  4. **SEND TO AWS**: `POST {AWS_BASE_URL}/update-menu-item-status`
  5. **SAVE**: Store webhook in webhooks.json  
  6. **RESPOND**: Processing confirmation

```json
// INBOUND (from Wansoft)
{
  "app_item_id": "PRODUCT_SKU",
  "status": 1, // 1 = activated, 2 = deactivated
  "integrationStoreId": "6561"
}

// OUTBOUND TO AWS
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "item_id": "PRODUCT_SKU",
  "status": 1,
  "is_available": true
}
```

#### **Store Status Flow**
- **Endpoint**: `POST /store_update`
- **Trigger**: Wansoft store-wide status changes
- **Process**:
  1. **RECEIVE**: Wansoft webhook (structure undocumented)
  2. **PROCESS**: Generic processing since structure unknown
  3. **SAVE**: Store webhook in webhooks.json
  4. **RESPOND**: Processing confirmation
  
*Note: No AWS integration yet due to undocumented structure*

### 📊 **Data Management Endpoints**

#### Orders
- `GET /orders` - Get all stored orders (most recent first)
- `GET /orders/{order_id}` - Get specific order by ID

#### Webhooks  
- `GET /webhooks` - Get all received webhooks (most recent first)
- `GET /webhooks/{webhook_id}` - Get specific webhook by ID
- `GET /webhooks/filter/{source_type}` - Filter webhooks by source

#### Business Management
- `GET /businesses` - Get list of all configured business IDs
- `GET /businesses/{business_id}` - Get business configuration details (excluding credentials)

## 📋 **Complete Endpoint Reference Table**

| Endpoint | Method | Initiated By | Purpose | Outbound Calls | AWS Sync |
|----------|--------|--------------|---------|----------------|----------|
| `/crear-orden-wansoft/` | POST | **Agent** | Create order | → Wansoft `/ThirdPartyWebhook` | → `/send-order` |
| `/cancelar-orden-wansoft/` | POST | **Agent** | Cancel order | → Wansoft `/ThirdPartyWebhook` | → `/cancel-order` |
| `/order_update` | POST | **Wansoft** | Order status change | None | → `/update-order-status` |
| `/menu_updates` | POST | **Wansoft** | Full menu update | None | → `/update-wansoft-menu` |
| `/` (root) | POST | **Wansoft** | Menu item status | None | → `/update-menu-item-status` |
| `/store_update` | POST | **Wansoft** | Store status change | None | *Not yet implemented* |
| `/orders` | GET | **Client** | View orders | None | None |
| `/webhooks` | GET | **Client** | View webhooks | None | None |
| `/businesses` | GET | **Client** | List businesses | None | None |
| `/health` | GET | **Monitor** | Health check | None | None |

### 🔄 **Data Flow Summary**

```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌─────────────┐
│   AGENTS    │───▶│ OUR SERVICE  │───▶│  WANSOFT    │    │             │
│             │    │              │    │    POS      │    │             │
└─────────────┘    │              │    └─────────────┘    │             │
                   │              │                       │             │
┌─────────────┐    │              │    ┌─────────────┐    │             │
│  WANSOFT    │───▶│   (MAPPER)   │───▶│ AWS BACKEND │◀───┤             │
│ WEBHOOKS    │    │              │    │             │    │             │
└─────────────┘    └──────────────┘    └─────────────┘    └─────────────┘
```

**Key Mappings:**
- `store_id: "6561"` ↔ `business_id: "7a993b817eab405c9233eeb86047a077"`
- Agent format ↔ Wansoft format  
- All successful operations sync to AWS

## 🔗 **Complete Request/Response Flow Table**

| Endpoint | Incoming Request | Processing Steps | Outbound Request 1 | Outbound Request 2 | Final Response |
|----------|------------------|------------------|-------------------|-------------------|----------------|
| **POST** `/crear-orden-wansoft/` | Agent: `{business_id, agent_order}` | 1. Validate business_id<br/>2. Translate format<br/>3. Generate order_id | **Wansoft**: Order creation<br/>`POST /ThirdPartyWebhook` | **AWS**: Order sync<br/>`POST /send-order` | Combined results + order_id |
| **POST** `/cancelar-orden-wansoft/` | Agent: `{business_id, order_id}` | 1. Validate business_id<br/>2. Build cancellation payload | **Wansoft**: Order cancellation<br/>`POST /ThirdPartyWebhook` | **AWS**: Cancel sync<br/>`POST /cancel-order` | Combined results |
| **POST** `/order_update` | Wansoft: `{store_id, orden, estatus}` | 1. Map store_id → business_id<br/>2. Extract order details<br/>3. Process status | None | **AWS**: Status update<br/>`POST /update-order-status` | Processing confirmation |
| **POST** `/menu_updates` | Wansoft: `{store_id, menu}` | 1. Map store_id → business_id<br/>2. Count categories/items<br/>3. Extract structure | None | **AWS**: Menu sync<br/>`POST /update-wansoft-menu` | Processing confirmation |
| **POST** `/` (root) | Wansoft: `{integrationStoreId, app_item_id, status}` | 1. Map store_id → business_id<br/>2. Parse availability status | None | **AWS**: Item status<br/>`POST /update-menu-item-status` | Processing confirmation |
| **POST** `/store_update` | Wansoft: `{unknown structure}` | 1. Generic processing<br/>2. Store raw data | None | *None (pending structure)* | Processing confirmation |

## Business Configuration

The service supports multiple businesses, each with their own Wansoft credentials. Currently configured businesses:

### Current Business: `7a993b817eab405c9233eeb86047a077`
- **Name**: Todo Empanadas Magma Towers
- **Store ID**: `6561`
- **Branch Code**: `RIKOMX AGENTE`
- **API URL**: Wansoft integration endpoint

> **Note**: The business_id is a UUID format used by AWS for identification. All agents must send this exact ID in requests.

### Adding New Businesses
To add a new business, update `app/business_config.py`:

```python
BUSINESS_CREDENTIALS = {
    "7a993b817eab405c9233eeb86047a077": {
        "name": "Todo Empanadas Magma Towers",
        "store_id": "6561",
        "password": "7vK40384F4",
        "branch_code": "RIKOMX AGENTE",
        "api_url": "https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook"
    },
    "another_uuid_business_id": {
        "name": "Another Restaurant Branch",
        "store_id": "7001",
        "password": "new_password",
        "branch_code": "NEW BRANCH",
        "api_url": "https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook"
    }
}
```

## 🔧 **Integration Notes**

### AWS Integration Behavior
- **Dual-Write Pattern**: Every successful Wansoft operation triggers corresponding AWS call
- **Independent Error Handling**: AWS failures don't prevent Wansoft operations from completing  
- **Dev Mode Support**: AWS calls respect `DEV_MODE` setting for testing
- **Response Inclusion**: All endpoints return AWS operation results alongside Wansoft results
- **Comprehensive Logging**: Full traceability of all mapping and API calls

### AWS API Endpoints
- **Base URL**: `http://admin-view-2080478908.us-east-1.elb.amazonaws.com/api/v1`
- **Create Order**: `POST /orders` - Sends order data with business_id, customer_phone, external_id, and content
- **Update Order**: `PUT /orders/<external_id>` - Updates order status and optional content
- **Status Values**: Supports "deny", "accept", "ready", "sent", "delivered" (normalized to lowercase)

## Agent Order Format

When sending orders to `/crear-orden-wansoft/`, use this structure:

```json
{
  "business_id": "7a993b817eab405c9233eeb86047a077",
  "agent_order": {
    "order_type": "2", // 0=restaurant, 1=takeaway, 2=pickup, 3=delivery, 4=catering, 5=delivery_alt
    "notes": "Special instructions",
    "shipping_charge": 25.00, // Required for delivery orders
    "items": [
      {
        "item_id": "empanada_carne",
        "quantity": 2,
        "price": 50.00,
        "combo_components": [ // For combo items only
          {
            "type": "empanada",
            "empanada_id": "carne",
            "name": "Empanada de Carne"
          }
        ]
      }
    ],
    "summary": {
      "subtotal": 50.00,
      "total": 50.00
    },
    "customer": {
      "name": "Customer Name",
      "phone": "1234567890",
      "email": "customer@email.com", // Optional
      // Required for delivery orders:
      "street": "Main Street",
      "exterior_number": "123",
      "interior_number": "Apt 4B", // Optional
      "suburb": "Downtown", 
      "municipality": "City",
      "zipcode": "12345",
      "sketch": "Building description" // Optional
    }
  }
}
```

## Order Types
- `0` - Restaurant (dine-in)
- `1` - Takeaway
- `2` - Pickup (default)
- `3` - Delivery
- `4` - Catering
- `5` - Alternative Delivery

## Product Mapping

The service includes comprehensive product ID mapping from TodoEmpanadas format to Wansoft format:
- Individual empanadas (carne, pollo, queso, etc.)
- Combo products (combo_con_todo, combo_goleador, etc.)
- Modifiers and complements
- Promotional items

See `app/mappers.py` for complete mapping definitions.

## Data Storage

### Local Files
- `orders.json` - All outbound orders sent to Wansoft
- `webhooks.json` - All inbound webhooks received from Wansoft

### Logging
- Console logging for all webhook processing
- Detailed request/response logging for debugging
- Mexico timezone timestamps for all operations

## Development Mode

Set `DEV_MODE=true` environment variable to:
- Prevent actual API calls to Wansoft
- Still perform order translation and validation
- Save orders locally for testing
- Simulate successful responses

## Error Handling

- Comprehensive validation for required fields
- Delivery order address validation
- Product mapping error reporting
- HTTP error handling with detailed messages
- Graceful fallbacks for webhook processing failures

## Monitoring

- Health check endpoint for uptime monitoring
- Webhook success/failure tracking
- Order processing status tracking
- Dev mode indicators in status responses

## Security Notes

- Wansoft credentials are stored as constants (production should use environment variables)
- Webhook authentication via client_id/client_secret validation
- Input validation on all endpoints
- Error message sanitization