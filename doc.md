Complete POS Integration Documentation

  Based on Latest menu_data.json + agent.py Implementation

  1. Order Output Structure

  Every confirmed order outputs this exact JSON format:

  {
    "order_id": "CALL_ORDERTAKER-YYYYMMDDHHMMSS",
    "timestamp": "2025-01-21T14:30:52.123456",
    "customer": {
      "name": "Customer Name",
      "phone": "5551234567"
    },
    "items": [/* item array */],
    "summary": {
      "subtotal": 347.0,
      "total": 347.0,
      "items_count": 3
    },
    "status": "pending",
    "order_type": "pickup",
    "notes": ""
  }

  2. Individual Item Formats

  A. Simple Items (Empanadas, Salads, etc.)

  {
    "item_id": "carne_con_queso",
    "quantity": 2,
    "modifiers": [],
    "price": 108.0
  }

  B. Combo Items (Complete with empanadas + soda)

  {
    "item_id": "combo_con_todo",
    "quantity": 1,
    "modifiers": ["soda:coca_cola"],
    "price": 139.0,
    "combo_components": [
      {
        "name": "Carne con Queso",
        "empanada_id": "carne_con_queso",
        "type": "empanada"
      },
      {
        "name": "Atún con Queso",
        "empanada_id": "atun_con_queso",
        "type": "empanada"
      },
      {
        "name": "Coca Cola",
        "modifier_type": "soda",
        "modifier_option": "coca_cola",
        "type": "modifier"
      }
    ]
  }

  3. All Available Item IDs from menu_data.json

  | Category             | Item ID                     | Name
                                          | Price |
  |----------------------|-----------------------------|------------------
  ----------------------------------------|-------|
  | Salads               | ensalada_gaucha_chica       | Ensalada Gaucha
  Chica                                    | 69    |
  |                      | ensalada_gaucha_mediana     | Ensalada Gaucha
  Mediana                                  | 139   |
  |                      | ensalada_gaucha_grande      | Ensalada Gaucha
  Grande                                   | 215   |
  | Sides                | papas_gauchas               | Papas Gauchas
                                          | 60    |
  | Combos               | combo_con_todo              | Combo Con Todo (2
   empanadas + papas + refresco)          | 139   |
  |                      | combo_goleador              | Combo Goleador (2
   empanadas + ensalada chica + refresco) | 173   |
  | Individual Empanadas | acelga_con_queso            | Acelga con Queso
                                          | 54    |
  |                      | atun_con_queso              | Atún con Queso
                                          | 54    |
  |                      | carne_con_queso             | Carne con Queso
                                          | 54    |
  |                      | carne_dulce                 | Carne Dulce
                                          | 54    |
  |                      | carne_picante               | Carne Picante
                                          | 54    |
  |                      | carne_tradicional           | Carne Tradicional
                                          | 54    |
  |                      | champiñones_con_queso       | Champiñones con
  Queso                                    | 54    |
  |                      | chistorra_con_queso         | Chistorra con
  Queso                                      | 54    |
  |                      | chorizo_argentino_con_queso | Chorizo Argentino
   con Queso                              | 54    |
  |                      | empanada_gobernador         | Empanada
  Gobernador                                      | 54    |
  |                      | empanada_quesolovers        | Empanada
  Quesolovers                                     | 54    |
  |                      | empapizza                   | Empapizza
                                          | 54    |
  |                      | humita                      | Humita
                                          | 54    |
  |                      | jamon_con_queso             | Jamón con Queso
                                          | 54    |
  |                      | pepperonni_con_queso        | Pepperonni con
  Queso                                     | 54    |
  |                      | rajas_con_queso             | Rajas con Queso
                                          | 54    |
  | Desserts             | alfajores                   | Alfajores
                                          | 35    |
  |                      | cheesecake_de_membrillo     | Cheesecake de
  Membrillo                                  | 45    |
  |                      | tiramisu                    | Tiramisú
                                          | 59    |
  |                      | empanada_eugenio            | Empanada Eugenio
                                          | 30    |
  | Others               | lasana                      | Lasaña
                                          | 145   |
  |                      | empanada_keto               | Empanada Keto
                                          | 85    |
  |                      | promocion_media_docena      | Promoción Media Docena
   (6 empanadas)                          | 291   |
  |                      | promocion_12x10             | 12x10 Empanadas
   (12 empanadas)                         | 540   |
  | Aderezos             | aderezo_yogurt              | Aderezo de Yogurth
                                          | 20    |
  |                      | aderezo_aguacate            | Aderezos de Aguacate 2 oz
                                          | 10    |
  |                      | bolsa_chimi_picante         | Bolsa Chimi Picante
                                          | 10    |
  |                      | bolsa_chimichurri           | Bolsa Chimichurri
                                          | 10    |
  |                      | bolsa_chipotle              | Bolsa de Chipotle
                                          | 10    |

  4. Modifier System

  Modifier Format: "modifier_type:option_id"

  | Modifier Type | Option ID            | Display Name         |
  |---------------|----------------------|----------------------|
  | soda          | coca_cola            | Coca Cola            |
  | soda          | coca_cola_sin_azucar | Coca Cola Sin Azúcar |
  | soda          | sprite               | Sprite               |
  | soda          | fanta_naranja        | Fanta Naranja        |
  | soda          | manzana              | Manzana              |
  | soda          | agua_mineral         | Agua Mineral         |
  | soda          | agua_natural         | Agua Natural         |

  Only combos (combo_con_todo, combo_goleador) can have modifiers 
  currently. Promoción combos (promocion_media_docena, promocion_12x10) 
  don't have modifiers.

  5. Complete Order Examples

  Example 1: Mixed Order

  {
    "order_id": "CALL_ORDERTAKER-20250121143052",
    "timestamp": "2025-01-21T14:30:52.123456",
    "customer": {
      "name": "María González",
      "phone": "5559876543"
    },
    "items": [
      {
        "item_id": "combo_con_todo",
        "quantity": 1,
        "modifiers": ["soda:sprite"],
        "price": 139.0,
        "combo_components": [
          {
            "name": "Carne Picante",
            "empanada_id": "carne_picante",
            "type": "empanada"
          },
          {
            "name": "Jamón con Queso",
            "empanada_id": "jamon_con_queso",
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
        "item_id": "carne_con_queso",
        "quantity": 3,
        "modifiers": [],
        "price": 162.0
      },
      {
        "item_id": "alfajores",
        "quantity": 2,
        "modifiers": [],
        "price": 70.0
      }
    ],
    "summary": {
      "subtotal": 371.0,
      "total": 371.0,
      "items_count": 6
    },
    "status": "pending",
    "order_type": "pickup",
    "notes": ""
  }

  Example 2: Promoción Media Docena

  {
    "order_id": "CALL_ORDERTAKER-20250121144523",
    "timestamp": "2025-01-21T14:45:23.789012",
    "customer": {
      "name": "Ana López",
      "phone": "5551122334"
    },
    "items": [
      {
        "item_id": "promocion_media_docena",
        "quantity": 1,
        "modifiers": [],
        "price": 291.0,
        "combo_components": [
          {
            "name": "Carne con Queso",
            "empanada_id": "carne_con_queso",
            "type": "empanada"
          },
          {
            "name": "Carne Picante",
            "empanada_id": "carne_picante",
            "type": "empanada"
          },
          {
            "name": "Jamón con Queso",
            "empanada_id": "jamon_con_queso",
            "type": "empanada"
          },
          {
            "name": "Empapizza",
            "empanada_id": "empapizza",
            "type": "empanada"
          },
          {
            "name": "Humita",
            "empanada_id": "humita",
            "type": "empanada"
          },
          {
            "name": "Rajas con Queso",
            "empanada_id": "rajas_con_queso",
            "type": "empanada"
          }
        ]
      }
    ],
    "summary": {
      "subtotal": 291.0,
      "total": 291.0,
      "items_count": 1
    },
    "status": "pending",
    "order_type": "pickup",
    "notes": ""
  }

  Example 3: Double Combo Order

  {
    "order_id": "CALL_ORDERTAKER-20250121145623",
    "timestamp": "2025-01-21T14:56:23.789012",
    "customer": {
      "name": "Carlos Ruiz",
      "phone": "5551122334"
    },
    "items": [
      {
        "item_id": "combo_con_todo",
        "quantity": 1,
        "modifiers": ["soda:coca_cola"],
        "price": 139.0,
        "combo_components": [
          {
            "name": "Empapizza",
            "empanada_id": "empapizza",
            "type": "empanada"
          },
          {
            "name": "Carne Dulce",
            "empanada_id": "carne_dulce",
            "type": "empanada"
          },
          {
            "name": "Coca Cola",
            "modifier_type": "soda",
            "modifier_option": "coca_cola",
            "type": "modifier"
          }
        ]
      },
      {
        "item_id": "combo_goleador",
        "quantity": 1,
        "modifiers": ["soda:agua_natural"],
        "price": 173.0,
        "combo_components": [
          {
            "name": "Atún con Queso",
            "empanada_id": "atun_con_queso",
            "type": "empanada"
          },
          {
            "name": "Chorizo Argentino con Queso",
            "empanada_id": "chorizo_argentino_con_queso",
            "type": "empanada"
          },
          {
            "name": "Agua Natural",
            "modifier_type": "soda",
            "modifier_option": "agua_natural",
            "type": "modifier"
          }
        ]
      }
    ],
    "summary": {
      "subtotal": 312.0,
      "total": 312.0,
      "items_count": 2
    },
    "status": "pending",
    "order_type": "pickup",
    "notes": ""
  }

  6. POS Integration Points

  A. Key Processing Rules

  1. Order ID: Always starts with CALL_ORDERTAKER-
  2. Status: Always "pending" initially
  3. Order Type: Always "pickup" (no delivery)
  4. Phone: Cleaned (no spaces)
  5. Pricing: Pre-calculated totals
  6. Combo Logic:
    - Combo price used directly (not sum of components)
    - combo_components shows exactly what's included
    - NO automatic validation of empanada quantities vs required_components
    - Promoción media docena expects 6 empanadas, promoción 12x10 expects 12
    - Regular combos expect 2 empanadas + 1 soda selection

  B. Error Conditions

  Orders will NEVER be sent if:
  - Missing customer name or phone
  - Invalid modifier selections
  - Product mapping fails

  C. Important: Combo Component Validation

  The system does NOT validate that combos have the correct number of 
  empanadas specified. If a media docena (6 empanadas expected) is sent 
  with only 4 empanadas in combo_components, the order WILL be sent to 
  Wansoft with 4 complementaries instead of 6. This is by design to allow 
  flexibility, but agents should ensure correct quantities are specified.

  7. Important Notes for POS Integration

  1. Combo Handling: Use combo_components for kitchen preparation details,
   but charge the base combo price
  2. Modifier Processing: Modifiers in "type:option" format need to be
  parsed
  3. Inventory: Track individual empanada usage from
  combo_components.empanada_id
  4. Display: Use name fields for receipts/displays, *_id fields for
  system processing