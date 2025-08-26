# 📊 Wansoft Integration - Endpoint Summary Table

## 🔄 Complete Request Flow Overview

| **Endpoint** | **Triggered By** | **Input** | **Action 1** | **Action 2** | **Output** |
|-------------|------------------|-----------|--------------|--------------|------------|
| `POST /crear-orden-wansoft/` | **Agent** | `{business_id, agent_order}` | → **Wansoft** (create order) | → **AWS** (/send-order) | Order ID + status |
| `POST /cancelar-orden-wansoft/` | **Agent** | `{business_id, order_id}` | → **Wansoft** (cancel order) | → **AWS** (/cancel-order) | Cancel status |
| `POST /order_update` | **Wansoft** | `{store_id, orden, estatus}` | Map store_id → business_id | → **AWS** (/update-order-status) | Process confirmation |
| `POST /menu_updates` | **Wansoft** | `{store_id, menu}` | Map store_id → business_id | → **AWS** (/update-wansoft-menu) | Process confirmation |
| `POST /` (menu items) | **Wansoft** | `{integrationStoreId, app_item_id, status}` | Map store_id → business_id | → **AWS** (/update-menu-item-status) | Process confirmation |
| `POST /store_update` | **Wansoft** | `{unknown}` | Generic processing | Store in webhooks.json | Process confirmation |

## 📡 API Communication Matrix

### **Inbound Requests (TO our service)**
- **From Agents**: Order creation/cancellation requests
- **From Wansoft**: Webhook notifications for order status, menu changes, item availability

### **Outbound Requests (FROM our service)**
- **To Wansoft**: Order creation/cancellation API calls
- **To AWS**: State synchronization for all operations

## 🔑 Key Mappings
- **Business Mapping**: `store_id: "6561"` ↔ `business_id: "7a993b817eab405c9233eeb86047a077"`
- **Format Translation**: Agent JSON ↔ Wansoft JSON
- **Status Mapping**: Wansoft statuses → AWS statuses

## 🎯 Integration Pattern
```
Agent Request → Validate → Translate → Send to Wansoft → Send to AWS → Respond
Wansoft Webhook → Map Business → Process → Send to AWS → Store → Respond
```

---
*Generated for TodoEmpanadas Magma Towers integration*
