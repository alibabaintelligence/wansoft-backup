# business_config.py
"""
Business Configuration Module

Manages business-specific configurations including:
- Wansoft API credentials per business
- Business-specific settings
- Credential validation and retrieval
"""

from typing import Dict, Any, Optional
from fastapi import HTTPException


# Business to Wansoft credentials mapping
BUSINESS_CREDENTIALS = {
    "7a993b817eab405c9233eeb86047a077": {
        "name": "Todo Empanadas Magma Towers",
        "store_id": "6561",
        "password": "7vK40384F4",
        "branch_code": "RIKOMX AGENTE",
        "api_url": "https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook"
    },
    # Add more businesses here as needed
    # "another_uuid_business_id": {
    #     "name": "Another Restaurant Branch",
    #     "store_id": "6562", 
    #     "password": "different_password",
    #     "branch_code": "RIKOMX BRANCH2",
    #     "api_url": "https://integra.wansoft.app/IntegrationsWebApi/API/ThirdPartyWebhook"
    # }
}


def get_business_credentials(business_id: str) -> Dict[str, str]:
    """
    Get Wansoft credentials for a specific business
    
    Args:
        business_id: The business identifier
        
    Returns:
        Dict containing store_id, password, branch_code, and api_url
        
    Raises:
        HTTPException: If business_id is not found or invalid
    """
    if not business_id:
        raise HTTPException(
            status_code=400,
            detail="business_id is required"
        )
    
    if business_id not in BUSINESS_CREDENTIALS:
        available_businesses = list(BUSINESS_CREDENTIALS.keys())
        raise HTTPException(
            status_code=404,
            detail=f"Business '{business_id}' not found. Available businesses: {available_businesses}"
        )
    
    return BUSINESS_CREDENTIALS[business_id]


def validate_business_id(business_id: str) -> bool:
    """
    Validate if a business_id exists in our configuration
    
    Args:
        business_id: The business identifier to validate
        
    Returns:
        bool: True if business_id exists, False otherwise
    """
    return business_id in BUSINESS_CREDENTIALS


def get_all_business_ids() -> list[str]:
    """
    Get list of all configured business IDs
    
    Returns:
        List of all available business IDs
    """
    return list(BUSINESS_CREDENTIALS.keys())


def get_business_info(business_id: str) -> Dict[str, Any]:
    """
    Get business information without sensitive credentials
    
    Args:
        business_id: The business identifier
        
    Returns:
        Dict containing non-sensitive business info
    """
    if not validate_business_id(business_id):
        raise HTTPException(
            status_code=404,
            detail=f"Business '{business_id}' not found"
        )
    
    credentials = BUSINESS_CREDENTIALS[business_id]
    return {
        "business_id": business_id,
        "name": credentials["name"],
        "store_id": credentials["store_id"],
        "branch_code": credentials["branch_code"],
        "api_url": credentials["api_url"]
        # Intentionally excluding password for security
    }


# Default business for backward compatibility (temporary)
DEFAULT_BUSINESS_ID = "7a993b817eab405c9233eeb86047a077"


def get_default_business_credentials() -> Dict[str, str]:
    """
    Get default business credentials for backward compatibility
    
    Returns:
        Dict containing default business credentials
    """
    return get_business_credentials(DEFAULT_BUSINESS_ID)
