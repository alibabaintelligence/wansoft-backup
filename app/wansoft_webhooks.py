# wansoft_webhooks.py
"""
Wansoft webhook processing module

Handles:
- Order status update webhooks
- Menu item status update webhooks
- Full menu update webhooks
- Store update webhooks
- Generic webhook processing
"""

import json
from typing import Dict, Any

from .file_operations import get_mexico_time, save_webhook_to_file
from .aws_client import update_order_status_in_aws, update_wansoft_menu_in_aws, update_menu_item_status_in_aws
from .business_config import get_all_business_ids, get_business_credentials
from .whatsapp_backend import send_order_status_update_whatsapp


def extract_business_id_from_store_id(store_id: str) -> str:
    """
    Extract business_id from Wansoft store_id by looking up in business configuration
    
    Args:
        store_id: Wansoft store ID from webhook
        
    Returns:
        business_id: Matching business ID, or "unknown" if not found
    """
    print(f"🔍 Mapping store_id '{store_id}' to business_id...")
    
    for business_id in get_all_business_ids():
        try:
            credentials = get_business_credentials(business_id)
            if credentials["store_id"] == store_id:
                print(f"✅ Found mapping: store_id '{store_id}' → business_id '{business_id}' ({credentials.get('name', 'Unknown')})")
                return business_id
        except Exception as e:
            print(f"⚠️ Error checking business_id '{business_id}': {str(e)}")
            continue
    
    print(f"❌ WARNING: Could not find business_id for store_id: '{store_id}'")
    print(f"📋 Available businesses: {get_all_business_ids()}")
    return "unknown"


def process_webhook(data: Dict[str, Any], source: str, endpoint: str) -> Dict[str, Any]:
    """Generic webhook processing function"""
    try:
        # Log the webhook to console
        print(f"--- WEBHOOK RECEIVED at {endpoint} ---")
        print(f"Timestamp: {get_mexico_time().isoformat()}")
        print(f"Source: {source}")
        print(f"Data: {json.dumps(data, indent=2)}")
        
        # Save webhook to file
        save_webhook_to_file({
            "webhook_data": data,
            "source": source,
            "endpoint": endpoint
        })
        
        return {
            "received": data,
            "status": f"Webhook received and saved successfully from {endpoint}",
            "timestamp": get_mexico_time().isoformat(),
            "source": source
        }
    except Exception as e:
        print(f"Error processing webhook: {str(e)}")
        # Still return the data even if saving fails
        return {
            "received": data,
            "error": f"Failed to save webhook: {str(e)}",
            "timestamp": get_mexico_time().isoformat(),
            "source": source
        }


async def process_order_status_webhook(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process order status update webhooks from Wansoft
    
    Expected structure (as per wansoft.md):
    {
        "client_id": "YOUR_CLIENT_ID_FROM_WANSOFT_PORTAL",
        "client_secret": "YOUR_CLIENT_SECRET_FROM_WANSOFT_PORTAL",
        "store_id": "YOUR_STORE_ID",
        "orden": "THE_ORDER_ID_BEING_UPDATED", 
        "estatus": "Accept"/"Deny"/"Ready"/"Sent"/"Delivered",
        "reason": "" // Contains reason for rejection if estatus is "Deny"
    }
    """
    try:
        print(f"📦 PROCESSING ORDER STATUS UPDATE")
        
        # Extract key information
        order_id = data.get("orden", "UNKNOWN")
        status = data.get("estatus", "UNKNOWN")
        reason = data.get("reason", "")
        store_id = data.get("store_id", "")
        
        print(f"📦 Order ID: {order_id}")
        print(f"📦 Status: {status}")
        print(f"📦 Reason: {reason}")
        print(f"📦 Store ID: {store_id}")
        
        # Extract business_id from store_id for AWS update
        business_id = extract_business_id_from_store_id(store_id)
        
        # Process the order status
        processed_data = {
            "order_id": order_id,
            "status": status.lower() if status != "UNKNOWN" else "unknown",
            "reason": reason,
            "processed_at": get_mexico_time().isoformat(),
            "wansoft_store_id": store_id,
            "business_id": business_id
        }
        
        # Update order status in AWS backend
        aws_result = await update_order_status_in_aws(order_id, status.lower() if status != "UNKNOWN" else "unknown", business_id)
        
        # Extract customer phone from AWS response for WhatsApp notification
        customer_phone = None
        if aws_result.get("status", "").startswith("Order status updated in AWS successfully"):
            # AWS returns order data including customer_full_phone_number
            aws_response = aws_result.get("aws_response", {})
            if isinstance(aws_response, dict) and "data" in aws_response:
                order_data = aws_response.get("data", {}).get("order", {})
                customer_phone = order_data.get("customer_full_phone_number")
                print(f"📱 Retrieved customer phone from AWS: {customer_phone}")
            else:
                print(f"⚠️ AWS response structure unexpected: {aws_response}")
        else:
            print(f"⚠️ AWS update failed, cannot retrieve customer phone: {aws_result.get('status')}")
        
        # Send WhatsApp notification if we have the customer phone
        if customer_phone:
            print(f"📱 Sending WhatsApp status update notification to: {customer_phone}")
            whatsapp_result = await send_order_status_update_whatsapp(
                customer_phone, order_id, status.lower() if status != "UNKNOWN" else "unknown", business_id
            )
        else:
            whatsapp_result = {
                "status": "WhatsApp notification skipped - customer phone not available",
                "order_id": order_id,
                "note": "Customer phone could not be retrieved from AWS response"
            }
        
        # Save with enhanced processing info including AWS result and WhatsApp result
        save_webhook_to_file({
            "webhook_data": data,
            "processed_data": processed_data,
            "aws_result": aws_result,
            "whatsapp_result": whatsapp_result,
            "source": "order_status_update",
            "endpoint": "/order_update",
            "processing_status": "success"
        })
        
        return {
            "received": data,
            "processed": processed_data,
            "aws_result": aws_result,
            "whatsapp_result": whatsapp_result,
            "status": "Order status webhook processed successfully",
            "timestamp": get_mexico_time().isoformat()
        }
        
    except Exception as e:
        print(f"❌ Error processing order status webhook: {str(e)}")
        return {
            "received": data,
            "error": f"Failed to process order status webhook: {str(e)}",
            "timestamp": get_mexico_time().isoformat()
        }


async def process_menu_item_status_webhook(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process menu item status webhooks from Wansoft (sent to root endpoint)
    
    Expected structure (as per wansoft.md):
    {
        "app_item_id": "PRODUCT_SKU_OR_ID",
        "status": 2, // 1 = activated (encendido), 2 = deactivated (apagado)
        "integrationStoreId": "YOUR_STORE_ID"
    }
    """
    try:
        print(f"🍽️ PROCESSING MENU ITEM STATUS UPDATE")
        
        # Extract key information
        item_id = data.get("app_item_id", "UNKNOWN")
        status = data.get("status", 0)
        store_id = data.get("integrationStoreId", "")
        
        # Convert status to readable format
        status_text = "activated" if status == 1 else "deactivated" if status == 2 else "unknown"
        
        print(f"🍽️ Item ID: {item_id}")
        print(f"🍽️ Status: {status} ({status_text})")
        print(f"🍽️ Store ID: {store_id}")
        
        # Extract business_id from store_id for AWS update
        business_id = extract_business_id_from_store_id(store_id)
        
        # Process the menu item status
        processed_data = {
            "item_id": item_id,
            "status": status,
            "status_text": status_text,
            "is_available": status == 1,
            "processed_at": get_mexico_time().isoformat(),
            "wansoft_store_id": store_id,
            "business_id": business_id
        }
        
        # Update menu item status in AWS backend
        aws_result = await update_menu_item_status_in_aws(business_id, item_id, status, status == 1)
        
        # Save with enhanced processing info including AWS result
        save_webhook_to_file({
            "webhook_data": data,
            "processed_data": processed_data,
            "aws_result": aws_result,
            "source": "menu_item_status",
            "endpoint": "/",
            "processing_status": "success"
        })
        
        return {
            "received": data,
            "processed": processed_data,
            "aws_result": aws_result,
            "status": "Menu item status webhook processed successfully",
            "timestamp": get_mexico_time().isoformat()
        }
        
    except Exception as e:
        print(f"❌ Error processing menu item status webhook: {str(e)}")
        return {
            "received": data,
            "error": f"Failed to process menu item status webhook: {str(e)}",
            "timestamp": get_mexico_time().isoformat()
        }


async def process_menu_update_webhook(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process full menu update webhooks from Wansoft
    
    Expected structure (as per wansoft.md):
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
        // Also includes payment_forms and schedule at the top level
    }
    """
    try:
        print(f"📋 PROCESSING FULL MENU UPDATE")
        
        # Extract key information
        store_id = data.get("store_id", "")
        menu = data.get("menu", {})
        categories = menu.get("categories", [])
        items = menu.get("items", [])
        
        print(f"📋 Store ID: {store_id}")
        print(f"📋 Categories count: {len(categories)}")
        print(f"📋 Items count: {len(items)}")
        
        # Extract business_id from store_id for AWS update
        business_id = extract_business_id_from_store_id(store_id)
        
        # Process the menu update
        processed_data = {
            "store_id": store_id,
            "business_id": business_id,
            "categories_count": len(categories),
            "items_count": len(items),
            "processed_at": get_mexico_time().isoformat(),
            "has_payment_forms": "payment_forms" in data,
            "has_schedule": "schedule" in data,
            "categories": [{"id": cat.get("category_id"), "name": cat.get("category_name")} for cat in categories[:5]],  # First 5 for summary
            "sample_items": [{"id": item.get("item_id"), "name": item.get("item_name"), "category": item.get("category_id")} for item in items[:5]]  # First 5 for summary
        }
        
        # Update Wansoft menu in AWS backend
        aws_result = await update_wansoft_menu_in_aws(business_id, menu)
        
        # Save with enhanced processing info including AWS result
        save_webhook_to_file({
            "webhook_data": data,
            "processed_data": processed_data,
            "aws_result": aws_result,
            "source": "menu_updates",
            "endpoint": "/menu_updates",
            "processing_status": "success"
        })
        
        return {
            "received": data,
            "processed": processed_data,
            "aws_result": aws_result,
            "status": "Menu update webhook processed successfully",
            "timestamp": get_mexico_time().isoformat()
        }
        
    except Exception as e:
        print(f"❌ Error processing menu update webhook: {str(e)}")
        return {
            "received": data,
            "error": f"Failed to process menu update webhook: {str(e)}",
            "timestamp": get_mexico_time().isoformat()
        }


def process_store_update_webhook(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process store status update webhooks from Wansoft
    
    Expected structure (UNDOCUMENTED - requested by Wansoft team):
    Structure unknown - processing generically until documentation is available
    """
    try:
        print(f"🏪 PROCESSING STORE UPDATE")
        print(f"🏪 Data keys: {list(data.keys())}")
        print(f"🏪 Data: {json.dumps(data, indent=2)}")
        
        # Since structure is not documented, process generically
        processed_data = {
            "store_data": data,
            "processed_at": get_mexico_time().isoformat(),
            "data_keys": list(data.keys())
        }
        
        # TODO: Send processed_data to your external service here
        # Example: await send_to_your_service("store_update", processed_data)
        
        # Save with enhanced processing info
        save_webhook_to_file({
            "webhook_data": data,
            "processed_data": processed_data,
            "source": "store_update",
            "endpoint": "/store_update",
            "processing_status": "success"
        })
        
        return {
            "received": data,
            "processed": processed_data,
            "status": "Store update webhook processed successfully",
            "timestamp": get_mexico_time().isoformat()
        }
        
    except Exception as e:
        print(f"❌ Error processing store update webhook: {str(e)}")
        return {
            "received": data,
            "error": f"Failed to process store update webhook: {str(e)}",
            "timestamp": get_mexico_time().isoformat()
        }
