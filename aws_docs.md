# AWS Order Management API Documentation

This document provides instructions on how to use the Order Management API to create and update orders.

**Base URL:** `http://admin-view-2080478908.us-east-1.elb.amazonaws.com`

### Authentication

All API requests are authenticated via a key provided in the request body. You must include your `key` in the JSON body of every request.

---

## 1. Create a New Order

This endpoint allows you to create a new order in the system. You must provide business and customer identifiers, along with the order's content and a unique external ID.

**Endpoint:**
`POST /api/v1/orders`

### Request Body

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `key` | string | **Yes** | Your unique API key for authentication. |
| `business_uid` | string | **Yes** | The unique identifier for the business associated with this order. |
| `customer_phone` | integer | **Yes** | The customer's phone number. |
| `external_id` | string | **Yes** | A unique identifier for the order from your system. This ID will be used to reference the order for future updates. |
| `content` | string | **Yes** | A string containing the details of the order. This can be a stringified JSON object or any other text format. |

### Example Request

```json
{
    "key": "5ueiwfhleushguiewohgui2egfbudgudishgushguhsdhghudfsgdhbdhfgdsh",
    "business_uid": "3336df30e9b84f99ab3bc0f40ab5c595",
    "customer_phone": 527354725467,
    "external_id": "1234567890",
    "content": "{\"test\":\"ahorita\"}"
}
```

### Success Response

Upon successful creation, the API returns a simple confirmation message.

**Status Code:** `200 OK`

```json
{
    "msg": "Listo!",
    "data": null
}
```

---

## 2. Update an Existing Order

This endpoint is used to update the status or content of an existing order. The order is identified by its `external_id` provided in the URL path.

**Endpoint:**
`PUT /api/v1/orders/<external_id>`

### URL Parameters

| Parameter | Type | Description |
| :--- | :--- | :--- |
| `external_id` | string | The unique `external_id` of the order you wish to update. |

### Request Body

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `key` | string | **Yes** | Your unique API key for authentication. |
| `status` | string | No | The new status for the order (e.g., 'CONFIRMED', 'SHIPPED', 'CANCELLED'). |
| `content` | string | No | The new content for the order. Can be updated independently of the status. |

### Example Request

This example updates the status of the order with `external_id` = `1234567890`.

**URL:** `http://admin-view-2080478908.us-east-1.elb.amazonaws.com/api/v1/orders/1234567890`

```json
{
    "key": "5ueiwfhleushguiewohgui2egfbudgudishgushguhsdhghudfsgdhbdhfgdsh",
    "status": "TEEEEEST"
}
```

### Success Response

If the update is successful, the API returns the complete, updated order object.

**IMPORTANT:** The response object contains the `customer_full_phone_number`, which can be retrieved and used for follow-up actions like sending notifications.

**Status Code:** `200 OK`

```json
{
    "msg": "Listo!",
    "data": {
        "order": {
            "cat": "2025-08-27T22:45:08.359195+00:00",
            "uid": "6361801169ce492181c40130ea2c2c45",
            "external_id": "1234567890",
            "content": {
                "test": "super nuevo ahorita"
            },
            "status": "TEEEEEST",
            "customer_full_phone_number": "527354725467"
        }
    }
}
```