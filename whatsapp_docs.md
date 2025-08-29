# LiveKit → WhatsApp Messaging API

Public base URL: [https://livekit-whatsapp-backend.fly.dev/](https://livekit-whatsapp-backend.fly.dev/)

- Health: `GET /health` → `{ "status": "ok", "whatsapp_send_enabled": bool }`
- Order status change: `POST /send-order-status-change`
- Generic sender: `POST /send-message` (text/template/image/document/interactive)
- Manual order confirmation (no catalog): `POST /send-confirmed-order-manual`

Note: Phone numbers must be E.164 (e.g. `+15551234567`). Outside the 24‑hour session window, use a pre‑approved template instead of free‑form text.

---

## Send Order Status Change
Endpoint: `POST /send-order-status-change`

Sends a notification when an order status changes (e.g., confirmed, preparing, ready, delivered). If the backend has valid WhatsApp Cloud API credentials, it sends a real message and returns a `wamid`. Otherwise, it simulates.

### Request Body
```json
{
  "to_phone_number": "+15551234567",
  "restaurant_name": "Todo Empanadas",
  "order_id": "ORD-2025-000123",
  "new_status": "Preparando"
}
```

### Field Descriptions
- **`to_phone_number`** (required): Customer's phone number in E.164 format (e.g., `+15551234567`)
- **`restaurant_name`** (required): Name of your restaurant/business
- **`order_id`** (required): Unique order identifier (e.g., `ORD-2025-000123`, `#12345`, `EMP-001`)
- **`new_status`** (required): New status of the order

### Recommended Status Values
Use clear, customer-friendly status descriptions in Spanish:

**Order Processing:**
- `"Confirmado"` - Order confirmed and received
- `"Preparando"` - Order is being prepared
- `"En Cocina"` - Order is cooking
- `"Empacando"` - Order is being packaged

**Ready for Customer:**
- `"Listo para Recoger"` - Order ready for pickup
- `"En Camino"` - Order out for delivery
- `"Entregado"` - Order delivered successfully

**Special Cases:**
- `"Retrasado"` - Order delayed
- `"Cancelado"` - Order cancelled
- `"Completado"` - Order completed

### Usage Examples

**1. Order Confirmed:**
```bash
curl -X POST https://livekit-whatsapp-backend.fly.dev/send-order-status-change \
  -H "Content-Type: application/json" \
  -d '{
    "to_phone_number": "+15551234567",
    "restaurant_name": "Todo Empanadas",
    "order_id": "ORD-2025-000123",
    "new_status": "Confirmado"
  }'
```

**2. Order Ready for Pickup:**
```bash
curl -X POST https://livekit-whatsapp-backend.fly.dev/send-order-status-change \
  -H "Content-Type: application/json" \
  -d '{
    "to_phone_number": "+15551234567",
    "restaurant_name": "Todo Empanadas",
    "order_id": "EMP-001",
    "new_status": "Listo para Recoger"
  }'
```

**3. Order Delivered:**
```bash
curl -X POST https://livekit-whatsapp-backend.fly.dev/send-order-status-change \
  -H "Content-Type: application/json" \
  -d '{
    "to_phone_number": "+15551234567",
    "restaurant_name": "Todo Empanadas",
    "order_id": "DEL-456",
    "new_status": "Entregado"
  }'
```

### Response Format
**Success:**
```json
{ 
  "message_id": "wamid.HBgL...", 
  "status": "queued" 
}
```

**Error (400 Bad Request):**
```json
{
  "detail": "to_phone_number must be E.164 format (e.g., +15551234567)"
}
```

### Best Practices

1. **Phone Number Format**: Always use E.164 format (`+[country code][number]`)
2. **Status Consistency**: Use the same status terms across your application
3. **Order ID Format**: Use a consistent format (e.g., `ORD-YYYY-NNNNNN`)
4. **Timing**: Send status updates at logical points in the order lifecycle
5. **Error Handling**: Check the response status and handle errors appropriately

### Integration Examples

**Python with requests:**
```python
import requests

def send_order_status_update(phone, restaurant, order_id, status):
    url = "https://livekit-whatsapp-backend.fly.dev/send-order-status-change"
    payload = {
        "to_phone_number": phone,
        "restaurant_name": restaurant,
        "order_id": order_id,
        "new_status": status
    }
    
    response = requests.post(url, json=payload)
    if response.status_code == 200:
        data = response.json()
        print(f"Status update sent! Message ID: {data['message_id']}")
        return data
    else:
        print(f"Error: {response.status_code} - {response.text}")
        return None

# Usage
send_order_status_update(
    "+15551234567",
    "Todo Empanadas", 
    "ORD-2025-000123",
    "Preparando"
)
```

**JavaScript/Node.js:**
```javascript
async function sendOrderStatusUpdate(phone, restaurant, orderId, status) {
    const url = "https://livekit-whatsapp-backend.fly.dev/send-order-status-change";
    const payload = {
        to_phone_number: phone,
        restaurant_name: restaurant,
        order_id: orderId,
        new_status: status
    };
    
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        
        if (response.ok) {
            const data = await response.json();
            console.log(`Status update sent! Message ID: ${data.message_id}`);
            return data;
        } else {
            console.error(`Error: ${response.status} - ${await response.text()}`);
            return null;
        }
    } catch (error) {
        console.error('Network error:', error);
        return null;
    }
}

// Usage
sendOrderStatusUpdate(
    "+15551234567",
    "Todo Empanadas",
    "ORD-2025-000123", 
    "Preparando"
);
```

### Template vs Free-form
- **With Template**: If `WHATSAPP_ORDER_STATUS_TEMPLATE_NAME` is configured, sends a pre-approved WhatsApp template (recommended for new users/outside 24h window)
- **Without Template**: Falls back to styled free-form text with emojis and formatting (works within 24h of user's last message)

### Template Parameters (in order):
1. Restaurant name
2. Order ID
3. New status

---

## Send Confirmed Order (Manual fields)
Endpoint: `POST /send-confirmed-order-manual`

Use this when you want to bypass any menu/catalog lookup and provide the exact strings to send (restaurant name, items text, and total).

Body:
```json
{
  "to_phone_number": "+15551234567",
  "restaurant_name": "Todo Empanadas",
  "order_id": "ORD-2025-000123",
  "items_text": "2× Carne Picante\n1× Combo Goleador — Refresco: Coca Cola; Carne Picante, Jamón con Queso",
  "total": 190.0,
  "order_type": "pickup"
}
```

Notes:
- If a template is configured (recommended for new users/outside 24h), the backend fills placeholders with the provided fields.
- Otherwise it sends a styled free‑form text.

---

## Generic Sender (Optional)
Endpoint: `POST /send-message`

Schema (subset):
```json
{
  "to_phone_number": "+15551234567",
  "message_type": "text|template|image|document|interactive",
  "content": "Hola!",                     
  "template_name": "order_confirmation_v1", 
  "language": "es",                        
  "components": {...},                      
  "media_url": "https://...",              
  "caption": "opc",                         
  "header": "opc",                          
  "buttons": [...],                          
  "sections": [...]                          
}
```

Examples
- Text
```bash
curl -X POST https://livekit-whatsapp-backend.fly.dev/send-message \
  -H "Content-Type: application/json" \
  -d '{"to_phone_number":"+15551234567","message_type":"text","content":"Hola!"}'
```

- Template (for conversations outside 24h window)
```bash
curl -X POST https://livekit-whatsapp-backend.fly.dev/send-message \
  -H "Content-Type: application/json" \
  -d '{
    "to_phone_number": "+15551234567",
    "message_type": "template",
    "template_name": "order_status_update",
    "language": "es",
    "components": {
      "body": {
        "parameters": [
          {"type": "text", "text": "Todo Empanadas"},
          {"type": "text", "text": "ORD-123"},
          {"type": "text", "text": "Preparando"}
        ]
      }
    }
  }'
```

- Image
```bash
curl -X POST https://livekit-whatsapp-backend.fly.dev/send-message \
  -H "Content-Type: application/json" \
  -d '{
    "to_phone_number": "+15551234567",
    "message_type": "image",
    "media_url": "https://example.com/image.jpg",
    "caption": "Menu del día"
  }'
```

---

## Environment Variables

Required for production:
- `WHATSAPP_ACCESS_TOKEN`: Your Meta WhatsApp Cloud API access token
- `WHATSAPP_PHONE_NUMBER_ID`: Your WhatsApp phone number ID

Optional:
- `WHATSAPP_API_VERSION`: API version (default: v23.0)
- `WHATSAPP_ORDER_TEMPLATE_NAME`: Template name for order confirmations
- `WHATSAPP_ORDER_STATUS_TEMPLATE_NAME`: Template name for order status changes
- `WHATSAPP_TEMPLATE_LANGUAGE`: Template language (default: es)
- `WHATSAPP_TIMEOUT_SECONDS`: Request timeout (default: 20)
- `WHATSAPP_MAX_RETRIES`: Max retries on failure (default: 3)

---

## WhatsApp Templates

For conversations outside the 24‑hour session window, you must use pre‑approved templates. Create these in your Meta Developer Console:

### Order Status Template
Template name: `order_status_update` (or your preferred name)
Language: Spanish (es)
Body text: `📋 *Nuevo Estado de Pedido*

🏪 Restaurante: {{1}}
🧾 ID de Pedido: #{{2}}
🔄 *Nuevo Estado: {{3}}*

🤖 Este es un mensaje automático; 🔐 por favor, no compartas datos sensibles.`

Where:
- {{1}} = Restaurant name
- {{2}} = Order ID  
- {{3}} = New status

### Order Confirmation Template
Template name: `order_confirmation` (or your preferred name)
Language: Spanish (es)
Body text: `¡Gracias por tu pedido en {{1}}! Confirmación: #{{2}} - {{3}}\n\nResumen:\n{{4}}\n\nTotal: {{5}}`

Where:
- {{1}} = Restaurant name
- {{2}} = Order ID
- {{3}} = Order type
- {{4}} = Items summary
- {{5}} = Total amount

---

## Resources

- WhatsApp Cloud API: https://developers.facebook.com/docs/whatsapp/cloud-api
- Message templates (Meta): https://developers.facebook.com/docs/whatsapp/message-templates/
- 24‑hour rule explainers: https://www.enchant.com/whatsapp-business-platform-24-hour-rule and https://support.infobip.com/docs/whatsapp/message-types-and-templates/message-types

## Notes
- Container listens on port 8080 for Fly.io.
- Uses Gunicorn with Uvicorn workers in production.
